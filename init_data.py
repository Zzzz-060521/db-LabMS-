"""初始化数据库 + 演示数据 + 向量索引。

    python init_data.py            # 首次建库
    python init_data.py --reset    # 清空重建（演示前重置）
"""
from __future__ import annotations

import datetime as dt
import os
import sys

import db
import services as svc

CATEGORIES = ["科幻", "计算机", "历史", "文学", "科普", "经济", "心理"]

# (书名, 类别, 作者, 出版社, 年份, 定价, 简介, 藏书量)
BOOKS = [
    ("银翼边缘", "科幻", "陈默", "星海出版社", 2022, 58.0,
     "近未来社会里，人工智能接管了城市治理，人类情感成为最后的变量。一部关于技术、记忆与自由意志的科幻长篇。", 4),
    ("三体", "科幻", "刘慈欣", "重庆出版社", 2008, 23.0,
     "地球文明与三体文明的星际博弈，宇宙社会学、黑暗森林法则，宏大叙事的硬科幻经典。", 6),
    ("神经漫游者", "科幻", "威廉·吉布森", "上海译文出版社", 2019, 49.0,
     "赛博朋克开山之作，黑客、义体、网络空间与巨型企业，描绘信息时代的未来社会图景。", 3),
    ("仿生人会梦见电子羊吗", "科幻", "菲利普·迪克", "译林出版社", 2017, 45.0,
     "核战后地球，仿生人与人类难分彼此，探讨何以为人的哲学科幻小说。", 3),
    ("未来简史", "历史", "尤瓦尔·赫拉利", "中信出版社", 2017, 68.0,
     "从智人到智神，数据主义与人工智能如何重塑社会、经济与人类自身的未来。", 4),
    ("人类简史", "历史", "尤瓦尔·赫拉利", "中信出版社", 2014, 68.0,
     "认知革命、农业革命到科学革命，重述人类十万年演化史。", 5),
    ("明朝那些事儿", "历史", "当年明月", "浙江人民出版社", 2011, 358.0,
     "以通俗笔法讲述明朝三百年兴衰，皇帝、文臣、武将的权谋与命运。", 5),
    ("万历十五年", "历史", "黄仁宇", "中华书局", 2007, 32.0,
     "从一个平淡年份切入，剖析明代政治制度与官僚体系的深层困境。", 3),
    ("机器学习基础", "计算机", "周文远", "机械工业出版社", 2021, 89.0,
     "监督学习、无监督学习、模型评估与调优，配套实验讲解经典算法与工程实践。", 6),
    ("深度学习", "计算机", "李航", "人民邮电出版社", 2020, 128.0,
     "神经网络、反向传播、卷积与循环网络、注意力机制的系统教材。", 4),
    ("数据库系统概念", "计算机", "西尔伯沙茨", "机械工业出版社", 2012, 99.0,
     "关系模型、SQL、事务与并发控制、索引与查询优化的数据库经典教材。", 5),
    ("Python编程从入门到实践", "计算机", "埃里克·马瑟斯", "人民邮电出版社", 2020, 89.0,
     "零基础学习 Python 语法、数据结构、函数与面向对象，附实战项目。", 6),
    ("算法导论", "计算机", "科尔曼", "机械工业出版社", 2013, 128.0,
     "算法设计与分析的权威教材，涵盖排序、图算法、动态规划与复杂度理论。", 4),
    ("活着", "文学", "余华", "作家出版社", 2012, 28.0,
     "福贵一生的苦难与坚韧，一个人与他命运之间的友情。", 5),
    ("围城", "文学", "钱钟书", "人民文学出版社", 1991, 36.0,
     "婚姻是一座围城，城外的人想进去，城里的人想出来。讽刺知识分子的世情小说。", 3),
    ("红楼梦", "文学", "曹雪芹", "人民文学出版社", 2008, 59.7,
     "贾府兴衰与宝黛爱情，中国古典小说的巅峰之作。", 4),
    ("边城", "文学", "沈从文", "北京十月文艺出版社", 2017, 29.0,
     "湘西小镇的渡船、翠翠与傩送，清淡笔墨写尽人情与乡愁。", 2),
    ("时间简史", "科普", "史蒂芬·霍金", "湖南科学技术出版社", 2010, 45.0,
     "宇宙起源、黑洞、时间箭头与量子引力，写给大众的物理启蒙。", 4),
    ("宇宙的琴弦", "科普", "布莱恩·格林", "湖南科学技术出版社", 2012, 58.0,
     "弦理论与多重维度，试图统一广义相对论与量子力学。", 3),
    ("深海探秘", "科普", "汪品先", "上海科技教育出版社", 2019, 68.0,
     "深海热液、极端生命与地球系统，海洋科学家带你潜入万米海底。", 3),
    ("经济学原理", "经济", "曼昆", "北京大学出版社", 2015, 88.0,
     "供求、市场效率、外部性与宏观政策，经济学入门经典。", 4),
    ("国富论", "经济", "亚当·斯密", "商务印书馆", 2015, 78.0,
     "分工、市场与看不见的手，现代经济学的奠基之作。", 2),
    ("思考，快与慢", "心理", "丹尼尔·卡尼曼", "中信出版社", 2012, 69.0,
     "系统一与系统二，直觉与理性如何影响判断与决策。", 4),
    ("被讨厌的勇气", "心理", "岸见一郎", "机械工业出版社", 2015, 39.8,
     "阿德勒心理学对话体，关于课题分离、自我接纳与幸福。", 3),
    ("数学之美", "科普", "吴军", "人民邮电出版社", 2014, 49.0,
     "从信息论、隐马尔可夫模型到搜索引擎，讲清技术背后的数学思想。", 3),
    ("失控", "科普", "凯文·凯利", "电子工业出版社", 2016, 88.0,
     "机器、社会与经济如何走向分布式与自组织，预言式观察人工智能与生态。", 2),
]

READERS = [
    ("admin", "系统管理员", "admin123", "admin", "teacher", 10),
    ("2023000001", "读者甲", "123456", "reader", "student", 5),
    ("2023000002", "读者乙", "123456", "reader", "student", 5),
    ("2023000003", "读者丙", "123456", "reader", "student", 3),
    ("T2020011", "王老师", "123456", "reader", "teacher", 10),
]


def _seed_borrows(conn) -> None:
    """造几条历史借阅：已还、在借、逾期各若干，让统计页有数据。"""
    today = dt.date.today()
    rows = [
        # (reader_card, book_title, 借出天数前, 是否已还)
        ("2023000002", "三体", 60, True),
        ("2023000001", "三体", 90, True),
        ("T2020011", "三体", 75, True),
        ("2023000002", "活着", 40, True),
        ("2023000001", "活着", 50, True),
        ("T2020011", "活着", 30, True),
        ("2023000002", "时间简史", 20, False),
        ("2023000001", "时间简史", 70, True),
        ("2023000001", "数据库系统概念", 12, False),
        ("2023000003", "数据库系统概念", 60, True),
        ("2023000001", "数学之美", 45, True),
        ("2023000003", "红楼梦", 50, False),   # 45 天前到期 → 逾期
        ("2023000001", "红楼梦", 80, True),
        ("T2020011", "深度学习", 8, False),
        ("2023000003", "围城", 70, True),
        ("2023000002", "围城", 35, True),
        ("T2020011", "围城", 25, True),
    ]
    for card, title, ago, returned in rows:
        reader = conn.execute("SELECT id FROM reader WHERE card_no=?", (card,)).fetchone()
        book = conn.execute("SELECT id, price FROM book WHERE title=?", (title,)).fetchone()
        if not reader or not book:
            continue
        bdate = today - dt.timedelta(days=ago)
        ddate = bdate + dt.timedelta(days=svc.LOAN_DAYS)
        if returned:
            rdate = bdate + dt.timedelta(days=max(3, svc.LOAN_DAYS - 5))
            over = max(0, (rdate - ddate).days)
            conn.execute(
                """INSERT INTO borrow(reader_id, book_id, borrow_date, due_date,
                                      return_date, status, fine)
                   VALUES (?,?,?,?,?, 'returned', ?)""",
                (reader["id"], book["id"], bdate.isoformat(), ddate.isoformat(),
                 rdate.isoformat(), round(over * svc.FINE_PER_DAY, 2)),
            )
        else:
            conn.execute(
                """INSERT INTO borrow(reader_id, book_id, borrow_date, due_date, status)
                   VALUES (?,?,?,?, 'borrowed')""",
                (reader["id"], book["id"], bdate.isoformat(), ddate.isoformat()),
            )
            conn.execute("UPDATE book SET avail_copies = avail_copies - 1 WHERE id = ?",
                         (book["id"],))


def main(reset: bool = False) -> None:
    if not reset and os.path.exists(db.DB_PATH):
        try:
            with db.read_conn() as conn:
                n = conn.execute("SELECT COUNT(*) FROM book").fetchone()[0]
        except Exception:
            n = 0
        if n:
            print(f"数据库已存在（{n} 本图书）：{db.DB_PATH}")
            print("如需清空重建，请执行：python init_data.py --reset")
            return
    print("建表：", db.DB_PATH)
    db.init_db(force=reset)

    with db.write_tx() as conn:
        for name in CATEGORIES:
            conn.execute("INSERT OR IGNORE INTO category(name) VALUES (?)", (name,))
        for title, cat, authors, pub, year, price, intro, total in BOOKS:
            cid = conn.execute("SELECT id FROM category WHERE name=?", (cat,)).fetchone()["id"]
            cur = conn.execute(
                """INSERT INTO book(title, category_id, publisher, pub_year, price, intro,
                                    total_copies, avail_copies, location)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (title, cid, pub, year, price, intro, total, total,
                 f"A区-{cid}排"),
            )
            bid = cur.lastrowid
            for i, name in enumerate([a.strip() for a in authors.split("/")], start=1):
                row = conn.execute("SELECT id FROM author WHERE name=?", (name,)).fetchone()
                aid = row["id"] if row else conn.execute(
                    "INSERT INTO author(name) VALUES (?)", (name,)).lastrowid
                conn.execute(
                    "INSERT OR IGNORE INTO book_author(book_id, author_id, seq) VALUES (?,?,?)",
                    (bid, aid, i),
                )
        for card, name, pwd, role, typ, mx in READERS:
            conn.execute(
                """INSERT INTO reader(card_no, name, role, type, max_borrow, pwd_hash)
                   VALUES (?,?,?,?,?,?)""",
                (card, name, role, typ, mx, svc.hash_password(pwd)),
            )
        _seed_borrows(conn)

    import search

    idx = search.get_index()
    n = idx.rebuild()
    print(f"已建向量：{n} 本    检索后端：{idx.backend}")
    print("\n演示账号：")
    print("  管理员  admin / admin123")
    print("  学生    2023000001 / 123456")
    print("  学生    2023000002 / 123456")
    print("  学生    2023000003 / 123456（有一本逾期）")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)