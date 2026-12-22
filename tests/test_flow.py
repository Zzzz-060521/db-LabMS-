"""业务自测：不依赖 pytest，直接 python tests/test_flow.py。

覆盖：借还事务、6 类业务异常、权限控制、语义检索、统计。
每个用例独立断言，失败即退出码 1。
"""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["LIB_DB"] = str(ROOT / "test_lib.db")
os.environ["LIB_USE_SEEKDB"] = "0"          # 单测不启 SeekDB，走确定性路径
os.environ.setdefault("LIB_SECRET", "test-secret")

import datetime as dt  # noqa: E402

import db  # noqa: E402
import init_data  # noqa: E402
import services as svc  # noqa: E402

init_data.main(reset=True)

PASS, FAIL = 0, 0


def check(name, fn):
    global PASS, FAIL
    try:
        fn()
        print(f"  PASS  {name}")
        PASS += 1
    except Exception as exc:  # noqa: BLE001
        print(f"  FAIL  {name}: {type(exc).__name__}: {exc}")
        FAIL += 1


def expect_raises(exc_type, fn, *a, **kw):
    try:
        fn(*a, **kw)
    except exc_type:
        return
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"期望 {exc_type.__name__}，实际 {type(exc).__name__}: {exc}")
    raise AssertionError(f"期望 {exc_type.__name__}，但没有抛出异常")


def book_id(title):
    with db.read_conn() as conn:
        row = conn.execute("SELECT id FROM book WHERE title=?", (title,)).fetchone()
    assert row, title
    return row["id"]


def avail(bid):
    with db.read_conn() as conn:
        return conn.execute("SELECT avail_copies FROM book WHERE id=?", (bid,)).fetchone()[0]


def reader_id(card):
    with db.read_conn() as conn:
        return conn.execute("SELECT id FROM reader WHERE card_no=?", (card,)).fetchone()["id"]


def fresh_reader(card, max_borrow=5):
    """每个用例用干净的读者，避免互相污染（比如上一个用例留下的逾期记录）。"""
    try:
        return svc.create_reader(card, f"测试读者{card}", "123456", "reader", "student", max_borrow)
    except svc.ValidationError:
        return reader_id(card)


# ---------------------------------------------------------------- 用例
def t_login_ok():
    u = svc.authenticate("2023000001", "123456")
    assert u["name"] == "读者甲" and u["role"] == "reader"


def t_login_bad():
    expect_raises(svc.AuthError, svc.authenticate, "2023000001", "wrong")


def t_borrow_ok():
    rid, bid = reader_id("2023000001"), book_id("银翼边缘")
    before = avail(bid)
    svc.borrow_book(rid, bid, actor="test")
    assert avail(bid) == before - 1, "库存应减 1"
    with db.read_conn() as conn:
        row = conn.execute(
            "SELECT * FROM borrow WHERE reader_id=? AND book_id=? AND status='borrowed'",
            (rid, bid)).fetchone()
    assert row and row["due_date"] == (dt.date.today() + dt.timedelta(days=svc.LOAN_DAYS)).isoformat()


def t_borrow_duplicate():
    rid, bid = reader_id("2023000001"), book_id("银翼边缘")
    expect_raises(svc.DuplicateBorrow, svc.borrow_book, rid, bid)


def t_borrow_out_of_stock():
    bid = book_id("边城")                        # 藏书 2 本
    a, b, c = (fresh_reader(f"T810{i}", 5) for i in range(1, 4))
    while avail(bid) > 0:
        svc.borrow_book(a if avail(bid) == 2 else b, bid, actor="test")
    before = avail(bid)
    expect_raises(svc.OutOfStock, svc.borrow_book, c, bid)
    assert avail(bid) == before == 0, "失败后库存不能被扣减"
    with db.read_conn() as conn:
        n = conn.execute(
            "SELECT COUNT(*) FROM borrow WHERE reader_id=? AND book_id=?", (c, bid)).fetchone()[0]
    assert n == 0, "失败后不应留下借阅记录"


def t_borrow_limit():
    rid = fresh_reader("T8201", max_borrow=2)
    picked = [b["id"] for b in svc.list_books(only_available=True)][:2]
    for bid in picked:
        svc.borrow_book(rid, bid, actor="test")
    target = [b["id"] for b in svc.list_books(only_available=True) if b["id"] not in picked][0]
    expect_raises(svc.LimitExceeded, svc.borrow_book, rid, target)


def t_reader_frozen():
    rid = reader_id("2023000003")
    svc.set_reader_status(rid, "frozen", "test")
    expect_raises(svc.ReaderFrozen, svc.borrow_book, rid, book_id("边城"))
    svc.set_reader_status(rid, "active", "test")


def t_reader_has_overdue():
    rid = reader_id("2023000003")            # 初始化数据里有一本逾期
    with db.read_conn() as conn:
        over = conn.execute(
            """SELECT COUNT(*) FROM borrow WHERE reader_id=? AND status='borrowed'
               AND due_date < ?""", (rid, dt.date.today().isoformat())).fetchone()[0]
    assert over > 0, "初始化数据应含逾期记录"
    expect_raises(svc.ReaderHasOverdue, svc.borrow_book, rid, book_id("边城"))


def t_return_with_fine():
    with db.read_conn() as conn:
        row = conn.execute(
            """SELECT b.id, b.book_id FROM borrow b JOIN reader r ON r.id=b.reader_id
               WHERE r.card_no='2023000003' AND b.status='borrowed' AND b.due_date < ?
               LIMIT 1""", (dt.date.today().isoformat(),)).fetchone()
    assert row, "应有逾期记录"
    before = avail(row["book_id"])
    res = svc.return_book(row["id"], actor="test")
    assert res["overdue_days"] > 0 and res["fine"] > 0, "逾期应产生罚金"
    assert avail(row["book_id"]) == before + 1, "归还应回补库存"
    expect_raises(svc.AlreadyReturned, svc.return_book, row["id"])


def t_not_owner():
    with db.read_conn() as conn:
        row = conn.execute("SELECT id, reader_id FROM borrow WHERE status='borrowed' LIMIT 1").fetchone()
    other = 999 if row["reader_id"] != 999 else 998
    expect_raises(svc.NotOwner, svc.return_book, row["id"], "test", other)


def t_renew():
    rid, bid = reader_id("2023000001"), book_id("Python编程从入门到实践")
    b_id = svc.borrow_book(rid, bid, actor="test")
    with db.read_conn() as conn:
        due0 = conn.execute("SELECT due_date FROM borrow WHERE id=?", (b_id,)).fetchone()[0]
    due1 = svc.renew_book(b_id, "test")
    assert due1 > due0, "续借应延长到期日"
    svc.renew_book(b_id, "test")
    expect_raises(svc.RenewLimit, svc.renew_book, b_id, "test")


def t_renew_overdue():
    """逾期不能续借。注意：不能在 write_tx 里再调 write_tx（会自锁），分两步走。"""
    rid = fresh_reader("T8301", 3)
    bid = [b["id"] for b in svc.list_books(only_available=True)][0]
    borrow_id = svc.borrow_book(rid, bid, actor="test")
    past = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    start = (dt.date.today() - dt.timedelta(days=40)).isoformat()
    with db.write_tx() as conn:  # 借出日要一起改，否则撞 due_date >= borrow_date 约束
        conn.execute("UPDATE borrow SET borrow_date=?, due_date=? WHERE id=?",
                     (start, past, borrow_id))
    expect_raises(svc.RenewOverdue, svc.renew_book, borrow_id, "test")


def t_lost():
    rid, bid = reader_id("2023000002"), book_id("围城")
    b_id = svc.borrow_book(rid, bid, actor="test")
    res = svc.report_lost(b_id, "test")
    assert res["fine"] > 0
    with db.read_conn() as conn:
        st = conn.execute("SELECT status FROM borrow WHERE id=?", (b_id,)).fetchone()[0]
    assert st == "lost"


def t_rollback_on_error():
    """事务一致性：借书过程中记账失败，库存必须回滚。"""
    rid, bid = reader_id("T2020011"), book_id("数学之美")
    before = avail(bid)
    original = db.log

    def boom(*a, **kw):
        raise RuntimeError("模拟记账失败")

    db.log = boom
    try:
        try:
            svc.borrow_book(rid, bid, actor="test")
        except RuntimeError:
            pass
        else:
            raise AssertionError("应抛出异常")
    finally:
        db.log = original
    assert avail(bid) == before, f"回滚失败：库存 {before} -> {avail(bid)}"
    with db.read_conn() as conn:
        n = conn.execute(
            "SELECT COUNT(*) FROM borrow WHERE reader_id=? AND book_id=?", (rid, bid)).fetchone()[0]
    assert n == 0, "回滚失败：不应留下借阅记录"


def t_delete_book_with_active_borrow():
    bid = book_id("银翼边缘")
    expect_raises(svc.ValidationError, svc.delete_book, bid)


def t_semantic_search():
    import search

    idx = search.get_index()
    res = idx.search("推荐有关人工智能与未来社会的科幻小说", top_k=6)
    assert res, "语义检索应有结果"
    titles = [r["title"] for r in res]
    assert any(t in titles for t in ("银翼边缘", "神经漫游者", "仿生人会梦见电子羊吗")), titles
    assert all(0.0 <= r["score"] <= 1.0 for r in res)
    assert res[0]["score"] >= res[-1]["score"], "结果应按相似度降序"


def t_search_filter_available():
    import search

    res = search.get_index().search("科幻小说 未来社会", top_k=10, only_available=True)
    assert res and all(r["avail_copies"] > 0 for r in res), "只看可借时不应出现零库存图书"


def t_stats():
    s = svc.stats()
    assert s["summary"]["books"] >= 20, s["summary"]
    assert set(s["summary"]) == {"books", "copies", "readers", "borrowed", "overdue"}
    assert isinstance(s["hot_books"], list)
    assert s["by_category"], "类别分布不应为空"
    # 逾期数量随用例执行顺序变化，这里只校验口径正确：与明细条数一致
    assert s["summary"]["overdue"] == len(s["overdue_list"])


def t_web_flow():
    """端到端：登录 → 列表 → 详情 → 语义搜索 → 借书 → 还书。"""
    import app as webapp

    webapp.app.config.update(TESTING=True)
    c = webapp.app.test_client()
    r = c.post("/login", data={"card_no": "2023000002", "password": "123456"},
               follow_redirects=True)
    assert r.status_code == 200 and "馆藏图书" in r.get_data(as_text=True)
    assert c.get("/books").status_code == 200
    bid = book_id("红楼梦")
    assert c.get(f"/books/{bid}").status_code == 200
    assert c.get("/search?q=想了解明朝的政治制度").status_code == 200
    assert "检索结果" in c.get("/search?q=想了解明朝的政治制度",
                               follow_redirects=True).get_data(as_text=True)
    r = c.post(f"/borrow/{bid}", follow_redirects=True)
    assert "借阅成功" in r.get_data(as_text=True)
    r = c.post(f"/borrow/{bid}", follow_redirects=True)
    assert "DUPLICATE_BORROW" in r.get_data(as_text=True)
    assert c.get("/api/search?q=人工智能").status_code == 200
    assert c.get("/health").status_code == 200


def t_permission():
    import app as webapp

    c = webapp.app.test_client()
    c.post("/login", data={"card_no": "2023000002", "password": "123456"})
    r = c.get("/admin/stats", follow_redirects=False)
    assert r.status_code == 302, "普通读者访问管理页应被拒绝"
    c2 = webapp.app.test_client()
    c2.post("/login", data={"card_no": "admin", "password": "admin123"})
    assert c2.get("/admin/stats").status_code == 200
    assert c2.get("/admin/readers").status_code == 200


print("业务逻辑自测")
for name, fn in [
    ("登录成功", t_login_ok),
    ("登录失败", t_login_bad),
    ("借书成功并扣减库存", t_borrow_ok),
    ("重复借阅被拦截", t_borrow_duplicate),
    ("库存不足被拦截", t_borrow_out_of_stock),
    ("超出借阅上限被拦截", t_borrow_limit),
    ("冻结账号不能借", t_reader_frozen),
    ("有逾期不能借", t_reader_has_overdue),
    ("归还计算罚金并回补库存", t_return_with_fine),
    ("不能归还他人的书", t_not_owner),
    ("续借与续借次数上限", t_renew),
    ("逾期不能续借", t_renew_overdue),
    ("登记丢失按定价赔偿", t_lost),
    ("事务异常自动回滚", t_rollback_on_error),
    ("在借图书不能删除", t_delete_book_with_active_borrow),
    ("语义检索相关性", t_semantic_search),
    ("语义检索 + 可借过滤", t_search_filter_available),
    ("统计查询", t_stats),
    ("web 全流程", t_web_flow),
    ("角色权限", t_permission),
]:
    check(name, fn)

print(f"\n通过 {PASS} / {PASS + FAIL}")
sys.exit(1 if FAIL else 0)