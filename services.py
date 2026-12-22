"""业务服务层：图书、读者、借还（事务）、统计。

错误统一抛 LibraryError 子类，每个子类有稳定的 code，便于前端提示与测试断言。
借还逻辑全部在 write_tx()（BEGIN IMMEDIATE）里完成：
    "先判断、再修改" 之间不会被并发穿透，任何一步失败整笔回滚。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sqlite3

import db

LOAN_DAYS = 30          # 借阅期限
MAX_RENEW = 2           # 最多续借次数
FINE_PER_DAY = 0.2      # 逾期罚金（元/天）


# ---------------------------------------------------------------- 异常
class LibraryError(Exception):
    code = "LIBRARY_ERROR"
    http_status = 400

    def __init__(self, message: str, **ctx):
        super().__init__(message)
        self.message = message
        self.ctx = ctx


class ValidationError(LibraryError):
    code = "VALIDATION"


class NotFound(LibraryError):
    code = "NOT_FOUND"
    http_status = 404


class OutOfStock(LibraryError):
    code = "OUT_OF_STOCK"


class DuplicateBorrow(LibraryError):
    code = "DUPLICATE_BORROW"


class LimitExceeded(LibraryError):
    code = "LIMIT_EXCEEDED"


class ReaderFrozen(LibraryError):
    code = "READER_FROZEN"


class ReaderHasOverdue(LibraryError):
    code = "READER_HAS_OVERDUE"


class AlreadyReturned(LibraryError):
    code = "ALREADY_RETURNED"


class NotOwner(LibraryError):
    code = "NOT_OWNER"
    http_status = 403


class RenewLimit(LibraryError):
    code = "RENEW_LIMIT"


class RenewOverdue(LibraryError):
    code = "RENEW_OVERDUE"


class AuthError(LibraryError):
    code = "AUTH_FAILED"
    http_status = 401


# ---------------------------------------------------------------- 工具
def today() -> dt.date:
    return dt.date.today()


def _d(s: str | None) -> dt.date | None:
    return dt.date.fromisoformat(s) if s else None


def hash_password(raw: str, salt: str | None = None) -> str:
    salt = salt or hashlib.sha256(raw.encode()).hexdigest()[:16]
    digest = hashlib.pbkdf2_hmac("sha256", raw.encode(), salt.encode(), 120_000)
    return f"pbkdf2${salt}${digest.hex()}"


def verify_password(raw: str, stored: str) -> bool:
    try:
        algo, salt, _ = stored.split("$", 2)
    except ValueError:
        return False
    if algo != "pbkdf2":
        return False
    return hash_password(raw, salt) == stored


def overdue_days(due: str | dt.date, ref: dt.date | None = None) -> int:
    due_d = _d(due) if isinstance(due, str) else due
    ref = ref or today()
    return max(0, (ref - due_d).days)


# ---------------------------------------------------------------- 读者 / 登录
def authenticate(card_no: str, password: str) -> dict:
    with db.read_conn() as conn:
        row = conn.execute("SELECT * FROM reader WHERE card_no = ?", (card_no,)).fetchone()
    if not row or not verify_password(password, row["pwd_hash"]):
        raise AuthError("账号或密码错误")
    if row["status"] != "active":
        raise ReaderFrozen("该账号已被冻结，请联系管理员")
    return dict(row)


def get_reader(reader_id: int) -> dict:
    with db.read_conn() as conn:
        row = conn.execute("SELECT * FROM reader WHERE id = ?", (reader_id,)).fetchone()
    if not row:
        raise NotFound("读者不存在")
    return dict(row)


def create_reader(card_no: str, name: str, password: str, role: str = "reader",
                  type_: str = "student", max_borrow: int = 5) -> int:
    if not card_no or not name:
        raise ValidationError("学号与姓名不能为空")
    if role not in ("reader", "admin"):
        raise ValidationError("角色只能是 reader 或 admin")
    try:
        with db.write_tx() as conn:
            cur = conn.execute(
                """INSERT INTO reader(card_no, name, role, type, max_borrow, pwd_hash)
                   VALUES (?,?,?,?,?,?)""",
                (card_no, name, role, type_, max_borrow, hash_password(password)),
            )
            db.log(conn, card_no, "reader.create", f"{name}/{role}")
            return cur.lastrowid
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"学号 {card_no} 已存在") from exc


def set_reader_status(reader_id: int, status: str, actor: str = "system") -> None:
    if status not in ("active", "frozen"):
        raise ValidationError("状态只能是 active 或 frozen")
    with db.write_tx() as conn:
        cur = conn.execute("UPDATE reader SET status = ? WHERE id = ?", (status, reader_id))
        if cur.rowcount == 0:
            raise NotFound("读者不存在")
        db.log(conn, actor, "reader.status", f"reader={reader_id} -> {status}")


def list_readers(keyword: str = "") -> list[dict]:
    sql = """SELECT r.*, 
                    (SELECT COUNT(*) FROM borrow b WHERE b.reader_id = r.id AND b.status='borrowed')
                    AS active_count
             FROM reader r"""
    params: list = []
    if keyword:
        sql += " WHERE r.card_no LIKE ? OR r.name LIKE ?"
        params += [f"%{keyword}%", f"%{keyword}%"]
    sql += " ORDER BY r.id"
    with db.read_conn() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


# ---------------------------------------------------------------- 图书
_BOOK_SELECT = """
    SELECT b.*, c.name AS category,
           (SELECT group_concat(a.name, ' / ') FROM book_author ba
              JOIN author a ON a.id = ba.author_id
             WHERE ba.book_id = b.id ORDER BY ba.seq) AS authors
    FROM book b JOIN category c ON c.id = b.category_id
"""


def get_book(book_id: int) -> dict:
    with db.read_conn() as conn:
        row = conn.execute(_BOOK_SELECT + " WHERE b.id = ?", (book_id,)).fetchone()
    if not row:
        raise NotFound("图书不存在")
    return dict(row)


def list_books(keyword: str = "", category_id: int | None = None,
               only_available: bool = False, sort: str = "title") -> list[dict]:
    sql = _BOOK_SELECT
    cond, params = [], []
    if keyword:
        cond.append("(b.title LIKE ? OR b.intro LIKE ? OR b.isbn LIKE ?)")
        params += [f"%{keyword}%"] * 3
    if category_id:
        cond.append("b.category_id = ?")
        params.append(category_id)
    if only_available:
        cond.append("b.avail_copies > 0")
    if cond:
        sql += " WHERE " + " AND ".join(cond)
    sql += {
        "title": " ORDER BY b.title",
        "new": " ORDER BY b.id DESC",
        "avail": " ORDER BY b.avail_copies DESC, b.title",
    }.get(sort, " ORDER BY b.title")
    with db.read_conn() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def list_categories() -> list[dict]:
    with db.read_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM category ORDER BY name").fetchall()]


def create_book(data: dict, actor: str = "system", authors: list[str] | None = None) -> int:
    title = (data.get("title") or "").strip()
    if not title:
        raise ValidationError("书名不能为空")
    category = (data.get("category") or "").strip()
    if not category:
        raise ValidationError("类别不能为空")
    total = int(data.get("total_copies") or 1)
    if total < 0:
        raise ValidationError("藏书量不能为负")

    with db.write_tx() as conn:
        cat = conn.execute("SELECT id FROM category WHERE name = ?", (category,)).fetchone()
        if cat:
            category_id = cat["id"]
        else:
            category_id = conn.execute(
                "INSERT INTO category(name, code) VALUES (?,?)", (category, None)
            ).lastrowid
        cur = conn.execute(
            """INSERT INTO book(isbn, title, category_id, publisher, pub_year, price,
                                location, intro, total_copies, avail_copies)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                (data.get("isbn") or None),
                title,
                category_id,
                data.get("publisher") or None,
                int(data["pub_year"]) if data.get("pub_year") else None,
                float(data.get("price") or 0),
                data.get("location") or None,
                data.get("intro") or None,
                total,
                total,
            ),
        )
        book_id = cur.lastrowid
        _bind_authors(conn, book_id, authors or [])
        db.log(conn, actor, "book.create", f"#{book_id} {title}")

    import search

    search.get_index().upsert_book(book_id, title, data.get("intro"), category)
    return book_id


def _bind_authors(conn: sqlite3.Connection, book_id: int, authors: list[str]) -> None:
    conn.execute("DELETE FROM book_author WHERE book_id = ?", (book_id,))
    for i, name in enumerate([a.strip() for a in authors if a and a.strip()], start=1):
        name = name.strip()
        row = conn.execute("SELECT id FROM author WHERE name = ?", (name,)).fetchone()
        author_id = row["id"] if row else conn.execute(
            "INSERT INTO author(name) VALUES (?)", (name,)
        ).lastrowid
        conn.execute(
            "INSERT OR IGNORE INTO book_author(book_id, author_id, seq) VALUES (?,?,?)",
            (book_id, author_id, i),
        )


def update_book(book_id: int, data: dict, actor: str = "system",
                authors: list[str] | None = None) -> None:
    book = get_book(book_id)
    title = (data.get("title") or book["title"]).strip()
    total = int(data.get("total_copies") or book["total_copies"])
    borrowed = book["total_copies"] - book["avail_copies"]
    if total < borrowed:
        raise ValidationError(f"现有 {borrowed} 本在借，藏书量不能小于 {borrowed}")

    with db.write_tx() as conn:
        category = (data.get("category") or book["category"]).strip()
        cat = conn.execute("SELECT id FROM category WHERE name = ?", (category,)).fetchone()
        category_id = cat["id"] if cat else conn.execute(
            "INSERT INTO category(name) VALUES (?)", (category,)
        ).lastrowid
        conn.execute(
            """UPDATE book SET isbn=?, title=?, category_id=?, publisher=?, pub_year=?,
                               price=?, location=?, intro=?, total_copies=?, avail_copies=?
               WHERE id=?""",
            (
                data.get("isbn") or book["isbn"],
                title,
                category_id,
                data.get("publisher") or book["publisher"],
                int(data["pub_year"]) if data.get("pub_year") else book["pub_year"],
                float(data.get("price") or book["price"]),
                data.get("location") or book["location"],
                data.get("intro") or book["intro"],
                total,
                total - borrowed,
                book_id,
            ),
        )
        if authors is not None:
            _bind_authors(conn, book_id, authors)
        db.log(conn, actor, "book.update", f"#{book_id} {title}")

    import search

    search.get_index().upsert_book(book_id, title, data.get("intro") or book["intro"], category)


def delete_book(book_id: int, actor: str = "system") -> None:
    book = get_book(book_id)
    with db.write_tx() as conn:
        active = conn.execute(
            "SELECT COUNT(*) c FROM borrow WHERE book_id = ? AND status = 'borrowed'", (book_id,)
        ).fetchone()["c"]
        if active:
            raise ValidationError(f"该书还有 {active} 本未归还，不能删除")
        conn.execute("DELETE FROM book WHERE id = ?", (book_id,))
        db.log(conn, actor, "book.delete", f"#{book_id} {book['title']}")

    import search

    search.get_index().remove_book(book_id)


# ---------------------------------------------------------------- 借还（核心事务）
def borrow_book(reader_id: int, book_id: int, actor: str = "system") -> int:
    """借书。事务内依次校验：账号状态 → 逾期 → 借阅上限 → 重复借阅 → 库存。"""
    with db.write_tx() as conn:
        reader = conn.execute("SELECT * FROM reader WHERE id = ?", (reader_id,)).fetchone()
        if not reader:
            raise NotFound("读者不存在")
        if reader["status"] != "active":
            raise ReaderFrozen("账号已冻结，无法借阅")

        book = conn.execute("SELECT * FROM book WHERE id = ?", (book_id,)).fetchone()
        if not book:
            raise NotFound("图书不存在")

        active = conn.execute(
            "SELECT COUNT(*) c FROM borrow WHERE reader_id = ? AND status='borrowed'", (reader_id,)
        ).fetchone()["c"]
        if active >= reader["max_borrow"]:
            raise LimitExceeded(
                f"已达借阅上限（{reader['max_borrow']} 本），请先归还再借", limit=reader["max_borrow"]
            )

        overdue = conn.execute(
            """SELECT COUNT(*) c FROM borrow
               WHERE reader_id = ? AND status='borrowed' AND due_date < ?""",
            (reader_id, today().isoformat()),
        ).fetchone()["c"]
        if overdue:
            raise ReaderHasOverdue(f"存在 {overdue} 本逾期未还，暂不能借阅", overdue=overdue)

        dup = conn.execute(
            "SELECT id FROM borrow WHERE reader_id=? AND book_id=? AND status='borrowed'",
            (reader_id, book_id),
        ).fetchone()
        if dup:
            raise DuplicateBorrow("该读者已借阅这本书且尚未归还")

        # 条件更新：一条语句同时完成"判库存 + 扣库存"，天然防超借
        cur = conn.execute(
            "UPDATE book SET avail_copies = avail_copies - 1 WHERE id = ? AND avail_copies > 0",
            (book_id,),
        )
        if cur.rowcount == 0:
            raise OutOfStock(f"《{book['title']}》已全部借出")

        borrow_date = today()
        due = borrow_date + dt.timedelta(days=LOAN_DAYS)
        try:
            borrow_id = conn.execute(
                """INSERT INTO borrow(reader_id, book_id, borrow_date, due_date, status)
                   VALUES (?,?,?,?, 'borrowed')""",
                (reader_id, book_id, borrow_date.isoformat(), due.isoformat()),
            ).lastrowid
        except sqlite3.IntegrityError as exc:  # 唯一索引兜底
            raise DuplicateBorrow("重复借阅（唯一索引拦截）") from exc

        db.log(conn, actor, "borrow", f"reader={reader_id} book={book_id} due={due}")
        return borrow_id


def return_book(borrow_id: int, actor: str = "system", reader_id: int | None = None) -> dict:
    """还书：计算逾期罚金、回补库存。"""
    with db.write_tx() as conn:
        row = conn.execute(
            """SELECT b.*, bk.title FROM borrow b JOIN book bk ON bk.id=b.book_id
               WHERE b.id = ?""",
            (borrow_id,),
        ).fetchone()
        if not row:
            raise NotFound("借阅记录不存在")
        if reader_id is not None and row["reader_id"] != reader_id:
            raise NotOwner("只能归还自己借的书")
        if row["status"] == "returned":
            raise AlreadyReturned("该记录已归还，不能重复归还")
        if row["status"] == "lost":
            raise AlreadyReturned("该书已登记为丢失，请走赔偿流程")

        back = today()
        days = overdue_days(row["due_date"], back)
        fine = round(days * FINE_PER_DAY, 2)
        conn.execute(
            "UPDATE borrow SET status='returned', return_date=?, fine=? WHERE id=?",
            (back.isoformat(), fine, borrow_id),
        )
        conn.execute(
            """UPDATE book SET avail_copies = MIN(avail_copies + 1, total_copies)
               WHERE id = ?""",
            (row["book_id"],),
        )
        db.log(conn, actor, "return", f"borrow={borrow_id} overdue={days}d fine={fine}")
        return {"overdue_days": days, "fine": fine, "title": row["title"]}


def renew_book(borrow_id: int, actor: str = "system", reader_id: int | None = None) -> str:
    """续借：逾期不可续，次数上限 2 次。"""
    with db.write_tx() as conn:
        row = conn.execute("SELECT * FROM borrow WHERE id = ?", (borrow_id,)).fetchone()
        if not row:
            raise NotFound("借阅记录不存在")
        if reader_id is not None and row["reader_id"] != reader_id:
            raise NotOwner("只能续借自己借的书")
        if row["status"] != "borrowed":
            raise AlreadyReturned("该记录不在借阅中，无法续借")
        if _d(row["due_date"]) < today():
            raise RenewOverdue("已逾期，不能续借，请先归还并缴纳罚金")
        if row["renew_count"] >= MAX_RENEW:
            raise RenewLimit(f"最多续借 {MAX_RENEW} 次")
        new_due = _d(row["due_date"]) + dt.timedelta(days=LOAN_DAYS)
        conn.execute(
            "UPDATE borrow SET due_date=?, renew_count=renew_count+1 WHERE id=?",
            (new_due.isoformat(), borrow_id),
        )
        db.log(conn, actor, "renew", f"borrow={borrow_id} -> {new_due}")
        return new_due.isoformat()


def report_lost(borrow_id: int, actor: str = "system") -> dict:
    """图书丢失：按定价赔偿，库存不回补。"""
    with db.write_tx() as conn:
        row = conn.execute(
            """SELECT b.*, bk.title, bk.price FROM borrow b JOIN book bk ON bk.id=b.book_id
               WHERE b.id = ?""",
            (borrow_id,),
        ).fetchone()
        if not row:
            raise NotFound("借阅记录不存在")
        if row["status"] != "borrowed":
            raise AlreadyReturned("该记录不在借阅中")
        fine = round(float(row["price"] or 0), 2)
        conn.execute(
            "UPDATE borrow SET status='lost', fine=?, note=? WHERE id=?",
            (fine, "登记丢失", borrow_id),
        )
        conn.execute("UPDATE book SET total_copies = MAX(total_copies - 1, 0) WHERE id = ?",
                     (row["book_id"],))
        db.log(conn, actor, "lost", f"borrow={borrow_id} fine={fine}")
        return {"fine": fine, "title": row["title"]}


def list_borrows(reader_id: int | None = None, status: str | None = None) -> list[dict]:
    sql = """SELECT br.*, bk.title, r.name AS reader_name, r.card_no
             FROM borrow br JOIN book bk ON bk.id = br.book_id
             JOIN reader r ON r.id = br.reader_id"""
    cond, params = [], []
    if reader_id:
        cond.append("br.reader_id = ?")
        params.append(reader_id)
    if status:
        cond.append("br.status = ?")
        params.append(status)
    if cond:
        sql += " WHERE " + " AND ".join(cond)
    sql += " ORDER BY br.status = 'borrowed' DESC, br.due_date, br.id DESC"
    with db.read_conn() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    for r in rows:
        r["overdue_days"] = overdue_days(r["due_date"]) if r["status"] == "borrowed" else 0
        r["estimated_fine"] = round(r["overdue_days"] * FINE_PER_DAY, 2)
    return rows


# ---------------------------------------------------------------- 统计
def stats() -> dict:
    with db.read_conn() as conn:
        q = lambda sql, p=(): conn.execute(sql, p).fetchone()[0]  # noqa: E731
        summary = {
            "books": q("SELECT COUNT(*) FROM book"),
            "copies": q("SELECT COALESCE(SUM(total_copies),0) FROM book"),
            "readers": q("SELECT COUNT(*) FROM reader"),
            "borrowed": q("SELECT COUNT(*) FROM borrow WHERE status='borrowed'"),
            "overdue": q(
                "SELECT COUNT(*) FROM borrow WHERE status='borrowed' AND due_date < ?",
                (today().isoformat(),),
            ),
        }
        hot = [dict(r) for r in conn.execute(
            """SELECT bk.id, bk.title, COUNT(*) AS times
               FROM borrow br JOIN book bk ON bk.id = br.book_id
               GROUP BY bk.id ORDER BY times DESC, bk.title LIMIT 8"""
        ).fetchall()]
        by_cat = [dict(r) for r in conn.execute(
            """SELECT c.name AS category, COUNT(b.id) AS books,
                      COALESCE(SUM(b.total_copies),0) AS copies
               FROM category c LEFT JOIN book b ON b.category_id = c.id
               GROUP BY c.id ORDER BY books DESC"""
        ).fetchall()]
        overdue_list = [dict(r) for r in conn.execute(
            """SELECT br.id, bk.title, r.name AS reader_name, br.due_date
               FROM borrow br JOIN book bk ON bk.id=br.book_id
               JOIN reader r ON r.id=br.reader_id
               WHERE br.status='borrowed' AND br.due_date < ?
               ORDER BY br.due_date""",
            (today().isoformat(),),
        ).fetchall()]
    for r in overdue_list:
        r["overdue_days"] = overdue_days(r["due_date"])
    return {"summary": summary, "hot_books": hot, "by_category": by_cat,
            "overdue_list": overdue_list}