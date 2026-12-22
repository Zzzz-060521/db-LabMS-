"""智能图书馆管理系统 · Flask 应用入口。

运行：
    python init_data.py          # 建库 + 灌演示数据 + 建向量索引
    python app.py                # http://127.0.0.1:5000
    （或 python app.py --reset   重置数据后启动）
"""
from __future__ import annotations

import os
import secrets
import sys
from functools import wraps

from flask import (Flask, flash, jsonify, redirect, render_template, request,
                   session, url_for)

import db
import search
import services as svc
from services import LibraryError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _secret_key() -> str:
    key = os.environ.get("LIB_SECRET")
    if key:
        return key
    path = os.path.join(BASE_DIR, ".secret")
    if os.path.exists(path):
        return open(path, encoding="utf-8").read().strip()
    key = secrets.token_hex(32)
    with open(path, "w", encoding="utf-8") as f:
        f.write(key)
    return key


app = Flask(__name__)
app.secret_key = _secret_key()
app.jinja_env.globals["LOAN_DAYS"] = svc.LOAN_DAYS
app.jinja_env.globals["MAX_RENEW"] = svc.MAX_RENEW
app.jinja_env.globals["FINE_PER_DAY"] = svc.FINE_PER_DAY


# ---------------------------------------------------------------- 鉴权
def current_user() -> dict | None:
    rid = session.get("reader_id")
    if not rid:
        return None
    try:
        return svc.get_reader(rid)
    except LibraryError:
        session.clear()
        return None


def login_required(view):
    @wraps(view)
    def wrapper(*a, **kw):
        user = current_user()
        if not user:
            flash("请先登录", "warn")
            return redirect(url_for("login", next=request.path))
        return view(*a, **kw)

    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*a, **kw):
        user = current_user()
        if not user:
            return redirect(url_for("login", next=request.path))
        if user["role"] != "admin":
            flash("需要管理员权限", "error")
            return redirect(url_for("books"))
        return view(*a, **kw)

    return wrapper


@app.context_processor
def inject_user():
    return {"user": current_user()}


# ---------------------------------------------------------------- 登录
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            user = svc.authenticate(request.form.get("card_no", "").strip(),
                                    request.form.get("password", ""))
        except LibraryError as exc:
            flash(exc.message, "error")
            return render_template("login.html", card_no=request.form.get("card_no", ""))
        session["reader_id"] = user["id"]
        flash(f"欢迎，{user['name']}", "ok")
        nxt = request.args.get("next") or request.form.get("next")
        return redirect(nxt if nxt and nxt.startswith("/") else url_for("books"))
    return render_template("login.html", card_no="")


@app.post("/logout")
def logout():
    session.clear()
    flash("已退出登录", "ok")
    return redirect(url_for("login"))


# ---------------------------------------------------------------- 图书
@app.get("/")
def index():
    return redirect(url_for("books"))


@app.get("/books")
@login_required
def books():
    q = request.args.get("q", "").strip()
    cat = request.args.get("category", type=int)
    only_avail = request.args.get("avail") == "1"
    sort = request.args.get("sort", "title")
    rows = svc.list_books(keyword=q, category_id=cat, only_available=only_avail, sort=sort)
    return render_template("books.html", books=rows, categories=svc.list_categories(),
                           q=q, cat=cat, only_avail=only_avail, sort=sort)


@app.get("/books/<int:book_id>")
@login_required
def book_detail(book_id: int):
    try:
        book = svc.get_book(book_id)
    except LibraryError as exc:
        flash(exc.message, "error")
        return redirect(url_for("books"))
    # 相似图书推荐：同一套向量能力，换个入口使用
    probe = f"{book['title']} {book['category']} {book.get('intro') or ''}"
    similar = [b for b in search.get_index().search(probe, top_k=5) if b["id"] != book_id][:4]
    mine = [b for b in svc.list_borrows(reader_id=session["reader_id"])
            if b["book_id"] == book_id and b["status"] == "borrowed"]
    return render_template("book_detail.html", book=book, similar=similar,
                           my_borrow=mine[0] if mine else None)


@app.get("/search")
@login_required
def semantic_search():
    q = request.args.get("q", "").strip()
    only_avail = request.args.get("avail") == "1"
    cat = request.args.get("category", type=int)
    results, backend = [], search.get_index().backend
    if q:
        results = search.get_index().search(q, top_k=12, category_id=cat,
                                            only_available=only_avail)
    return render_template("search.html", q=q, results=results, backend=backend,
                           categories=svc.list_categories(), cat=cat,
                           only_avail=only_avail)


@app.get("/api/search")
@login_required
def api_search():
    q = request.args.get("q", "")
    cat = request.args.get("category", type=int)
    avail = request.args.get("avail") == "1"
    idx = search.get_index()
    return jsonify({"query": q, "backend": idx.backend,
                    "results": idx.search(q, top_k=10, category_id=cat, only_available=avail)})


# ---------------------------------------------------------------- 借还
@app.post("/borrow/<int:book_id>")
@login_required
def do_borrow(book_id: int):
    user = current_user()
    try:
        svc.borrow_book(user["id"], book_id, actor=user["card_no"])
        flash("借阅成功，请按期归还", "ok")
    except LibraryError as exc:
        flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(request.referrer or url_for("books"))


@app.post("/borrow/<int:borrow_id>/return")
@login_required
def do_return(borrow_id: int):
    user = current_user()
    try:
        r = svc.return_book(borrow_id, actor=user["card_no"], reader_id=user["id"])
        msg = f"《{r['title']}》已归还"
        if r["fine"]:
            msg += f"，逾期 {r['overdue_days']} 天，罚金 {r['fine']} 元"
        flash(msg, "ok")
    except LibraryError as exc:
        flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(request.referrer or url_for("my_borrows"))


@app.post("/borrow/<int:borrow_id>/renew")
@login_required
def do_renew(borrow_id: int):
    user = current_user()
    try:
        due = svc.renew_book(borrow_id, actor=user["card_no"], reader_id=user["id"])
        flash(f"续借成功，新到期日 {due}", "ok")
    except LibraryError as exc:
        flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(request.referrer or url_for("my_borrows"))


@app.post("/borrow/<int:borrow_id>/lost")
@login_required
def do_lost(borrow_id: int):
    user = current_user()
    try:
        r = svc.report_lost(borrow_id, actor=user["card_no"])
        flash(f"《{r['title']}》已登记丢失，需赔偿 {r['fine']} 元", "warn")
    except LibraryError as exc:
        flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(request.referrer or url_for("my_borrows"))


@app.get("/my/borrows")
@login_required
def my_borrows():
    user = current_user()
    rows = svc.list_borrows(reader_id=user["id"])
    return render_template("borrows.html", borrows=rows, scope="mine")


# ---------------------------------------------------------------- 管理端
@app.get("/admin/books")
@admin_required
def admin_books():
    return render_template("books.html", books=svc.list_books(), categories=svc.list_categories(),
                           q="", cat=None, only_avail=False, sort="title", admin_view=True)


@app.route("/admin/books/new", methods=["GET", "POST"])
@admin_required
def admin_book_new():
    if request.method == "POST":
        user = current_user()
        form = request.form
        try:
            bid = svc.create_book(
                {k: form.get(k) for k in ("isbn", "title", "category", "publisher",
                                          "pub_year", "price", "location", "intro",
                                          "total_copies")},
                actor=user["card_no"],
                authors=[a for a in (form.get("authors") or "").replace("，", ",").split(",")],
            )
            flash(f"已新增图书 #{bid}", "ok")
            return redirect(url_for("book_detail", book_id=bid))
        except (LibraryError, ValueError) as exc:
            flash(getattr(exc, "message", str(exc)), "error")
    return render_template("book_form.html", book=None)


@app.route("/admin/books/<int:book_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_book_edit(book_id: int):
    try:
        book = svc.get_book(book_id)
    except LibraryError as exc:
        flash(exc.message, "error")
        return redirect(url_for("admin_books"))
    if request.method == "POST":
        user = current_user()
        form = request.form
        try:
            svc.update_book(
                book_id,
                {k: form.get(k) for k in ("isbn", "title", "category", "publisher",
                                          "pub_year", "price", "location", "intro",
                                          "total_copies")},
                actor=user["card_no"],
                authors=[a for a in (form.get("authors") or "").replace("，", ",").split(",")],
            )
            flash("已保存", "ok")
            return redirect(url_for("book_detail", book_id=book_id))
        except (LibraryError, ValueError) as exc:
            flash(getattr(exc, "message", str(exc)), "error")
    return render_template("book_form.html", book=book)


@app.post("/admin/books/<int:book_id>/delete")
@admin_required
def admin_book_delete(book_id: int):
    user = current_user()
    try:
        svc.delete_book(book_id, actor=user["card_no"])
        flash("已删除", "ok")
    except LibraryError as exc:
        flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(url_for("admin_books"))


@app.get("/admin/readers")
@admin_required
def admin_readers():
    return render_template("readers.html", readers=svc.list_readers(request.args.get("q", "")))


@app.post("/admin/readers/new")
@admin_required
def admin_reader_new():
    user = current_user()
    f = request.form
    try:
        svc.create_reader(f.get("card_no", "").strip(), f.get("name", "").strip(),
                          f.get("password") or "123456", f.get("role", "reader"),
                          f.get("type", "student"), int(f.get("max_borrow") or 5))
        flash("读者已创建", "ok")
    except LibraryError as exc:
        flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(url_for("admin_readers"))


@app.post("/admin/readers/<int:reader_id>/status")
@admin_required
def admin_reader_status(reader_id: int):
    user = current_user()
    try:
        svc.set_reader_status(reader_id, request.form.get("status", "active"), actor=user["card_no"])
        flash("状态已更新", "ok")
    except LibraryError as exc:
        flash(exc.message, "error")
    return redirect(url_for("admin_readers"))


@app.get("/admin/borrows")
@admin_required
def admin_borrows():
    return render_template("borrows.html", borrows=svc.list_borrows(), scope="all")


@app.get("/admin/stats")
@admin_required
def admin_stats():
    return render_template("stats.html", s=svc.stats())


@app.get("/health")
def health():
    return jsonify({"ok": True, "search_backend": search.get_index().backend})


# ---------------------------------------------------------------- 错误处理
@app.errorhandler(LibraryError)
def on_library_error(exc: LibraryError):
    if request.path.startswith("/api/"):
        return jsonify({"code": exc.code, "message": exc.message}), exc.http_status
    flash(f"[{exc.code}] {exc.message}", "error")
    return redirect(url_for("books"))


def main() -> None:
    if not os.path.exists(db.DB_PATH):
        print("未找到数据库，正在初始化…")
        os.system(f'"{sys.executable}" init_data.py')
    port = int(os.environ.get("PORT", "5000"))
    print(f"启动：http://127.0.0.1:{port}   数据库：{db.DB_PATH}")
    app.run(host="127.0.0.1", port=port, debug=bool(os.environ.get("LIB_DEBUG")))


if __name__ == "__main__":
    if "--reset" in sys.argv:
        import init_data

        init_data.main(reset=True)
    main()