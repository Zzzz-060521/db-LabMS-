-- =============================================================
-- 智能图书馆管理系统 · 数据库模式（DDL）
-- 目标数据库：SQLite 3（开发/演示，无需安装服务）
--             MySQL 8 迁移说明见 README.md「换用 MySQL」一节
-- 设计要点：外键约束、CHECK 约束、部分唯一索引、向量缓存表
-- =============================================================

PRAGMA foreign_keys = ON;

-- ---------- 1. 类别 ----------
CREATE TABLE IF NOT EXISTS category (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    code        TEXT    UNIQUE
);

-- ---------- 2. 作者 ----------
CREATE TABLE IF NOT EXISTS author (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    country     TEXT,
    bio         TEXT
);

-- ---------- 3. 图书 ----------
CREATE TABLE IF NOT EXISTS book (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn         TEXT    UNIQUE,
    title        TEXT    NOT NULL,
    category_id  INTEGER NOT NULL REFERENCES category(id) ON DELETE RESTRICT,
    publisher    TEXT,
    pub_year     INTEGER CHECK (pub_year IS NULL OR pub_year BETWEEN 1000 AND 2100),
    price        REAL    NOT NULL DEFAULT 0 CHECK (price >= 0),
    location     TEXT,
    intro        TEXT,
    total_copies INTEGER NOT NULL DEFAULT 1 CHECK (total_copies >= 0),
    avail_copies INTEGER NOT NULL DEFAULT 1 CHECK (avail_copies >= 0),
    created_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    -- 可借数量不能超过总藏书量
    CHECK (avail_copies <= total_copies)
);

CREATE INDEX IF NOT EXISTS idx_book_category ON book(category_id);
CREATE INDEX IF NOT EXISTS idx_book_title    ON book(title);
CREATE INDEX IF NOT EXISTS idx_book_avail    ON book(avail_copies);

-- ---------- 4. 图书-作者（多对多，支持多作者与署名顺序） ----------
CREATE TABLE IF NOT EXISTS book_author (
    book_id   INTEGER NOT NULL REFERENCES book(id)   ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES author(id) ON DELETE RESTRICT,
    seq       INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (book_id, author_id)
);

-- ---------- 5. 读者 ----------
CREATE TABLE IF NOT EXISTS reader (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    card_no    TEXT    NOT NULL UNIQUE,          -- 学号/工号，登录名
    name       TEXT    NOT NULL,
    role       TEXT    NOT NULL DEFAULT 'reader'
               CHECK (role IN ('reader', 'admin')),
    type       TEXT    NOT NULL DEFAULT 'student'
               CHECK (type IN ('student', 'teacher')),
    status     TEXT    NOT NULL DEFAULT 'active'
               CHECK (status IN ('active', 'frozen')),
    max_borrow INTEGER NOT NULL DEFAULT 5 CHECK (max_borrow > 0),
    pwd_hash   TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ---------- 6. 借阅记录 ----------
CREATE TABLE IF NOT EXISTS borrow (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    reader_id   INTEGER NOT NULL REFERENCES reader(id) ON DELETE RESTRICT,
    book_id     INTEGER NOT NULL REFERENCES book(id)   ON DELETE RESTRICT,
    borrow_date TEXT    NOT NULL,
    due_date    TEXT    NOT NULL,
    return_date TEXT,
    renew_count INTEGER NOT NULL DEFAULT 0 CHECK (renew_count >= 0),
    status      TEXT    NOT NULL DEFAULT 'borrowed'
                CHECK (status IN ('borrowed', 'returned', 'lost')),
    fine        REAL    NOT NULL DEFAULT 0 CHECK (fine >= 0),
    note        TEXT,
    CHECK (due_date >= borrow_date),
    CHECK (return_date IS NULL OR return_date >= borrow_date)
);

-- 同一读者对同一本书不能存在两条「未归还」记录（防重复借阅）
-- SQLite / PostgreSQL 支持部分索引；MySQL 8 无此语法，见 README 替代方案
CREATE UNIQUE INDEX IF NOT EXISTS uq_borrow_active
    ON borrow(reader_id, book_id) WHERE status = 'borrowed';

CREATE INDEX IF NOT EXISTS idx_borrow_reader ON borrow(reader_id, status);
CREATE INDEX IF NOT EXISTS idx_borrow_book   ON borrow(book_id, status);
CREATE INDEX IF NOT EXISTS idx_borrow_due    ON borrow(due_date) WHERE status = 'borrowed';

-- ---------- 7. 向量缓存（业务数据在关系表，向量另存，检索后回表） ----------
CREATE TABLE IF NOT EXISTS book_vec (
    book_id    INTEGER PRIMARY KEY REFERENCES book(id) ON DELETE CASCADE,
    dim        INTEGER NOT NULL,
    vec        BLOB    NOT NULL,
    text_src   TEXT    NOT NULL,
    updated_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ---------- 8. 操作日志（异常处理与审计） ----------
CREATE TABLE IF NOT EXISTS operation_log (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ts     TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    actor  TEXT,
    action TEXT NOT NULL,
    detail TEXT
);

CREATE INDEX IF NOT EXISTS idx_log_ts ON operation_log(ts);