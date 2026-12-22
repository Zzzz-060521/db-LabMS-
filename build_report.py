"""构建《数智系统综合应用实验报告》正文。

    python build_report.py
"""
from __future__ import annotations

import datetime as dt
import pathlib

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.shared import Cm, Pt, RGBColor

from report_kit import (BASE, FIG, HEAD_CN, HEAD_EN, OUTPUT, SHOT, Report, _set_run_fonts)

R = Report()
doc = R.doc


# ================================================================ 封面
def cover():
    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    r = p.add_run("数智系统综合应用实验报告")
    _set_run_fonts(r, HEAD_CN, HEAD_EN, 26, True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(16)
    r = p.add_run("题目一　基于 SeekDB 的智能图书馆管理系统")
    _set_run_fonts(r, HEAD_CN, HEAD_EN, 15, False)

    for _ in range(6):
        doc.add_paragraph()

    info = [
        ("课程名称", "数据库系统课程实践"),
        ("实验名称", "数智系统综合应用实验"),
        ("姓名", ""),
        ("学号", ""),
        ("班级", ""),
        ("指导教师", ""),
        ("提交日期", dt.date.today().strftime("%Y 年 %m 月 %d 日")),
    ]
    for key, val in info:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        r1 = p.add_run(f"{key}：")
        _set_run_fonts(r1, HEAD_CN, HEAD_EN, 12, True)
        r2 = p.add_run(val if val else "_" * 14)
        if not val:
            r2.underline = True
        _set_run_fonts(r2, "宋体", "Times New Roman", 12)

    R.page_break()


BODY_EN = "Times New Roman"


# ================================================================ 目录
def toc():
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("目　　录")
    _set_run_fonts(r, HEAD_CN, HEAD_EN, 18, True)

    items = [
        ("一、实验目的与任务", 0),
        ("二、需求分析", 0),
        ("　2.1 角色与权限", 1),
        ("　2.2 功能需求", 1),
        ("　2.3 业务规则", 1),
        ("三、数据库设计", 0),
        ("　3.1 概念结构设计", 1),
        ("　3.2 关系模式", 1),
        ("　3.3 完整性约束", 1),
        ("　3.4 索引设计", 1),
        ("　3.5 设计权衡", 1),
        ("四、系统实现", 0),
        ("　4.1 技术选型", 1),
        ("　4.2 模块划分", 1),
        ("　4.3 借还事务的实现", 1),
        ("　4.4 异常处理", 1),
        ("　4.5 权限与会话", 1),
        ("五、智能功能的实现", 0),
        ("　5.1 总体思路", 1),
        ("　5.2 向量化方案", 1),
        ("　5.3 检索与业务规则的结合", 1),
        ("　5.4 SeekDB 的接入", 1),
        ("　5.5 降级设计", 1),
        ("　5.6 检索效果", 1),
        ("六、系统测试", 0),
        ("七、遇到的问题与解决", 0),
        ("八、语言可移植性初探（C++ 原型）", 0),
        ("九、总结与展望", 0),
        ("附录 A　运行说明与演示账号", 0),
        ("附录 B　关键 SQL", 0),
        ("附录 C　项目结构", 0),
    ]
    for text, lv in items:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(16 + (0 if lv == 0 else 18))
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        r = p.add_run(text)
        _set_run_fonts(r, HEAD_CN if lv == 0 else "宋体", HEAD_EN, 10.5, lv == 0)

    R.page_break()


# ================================================================ 一、实验目的与任务
def chapter1():
    R.h1("一、实验目的与任务")

    R.h2("1.1 实验定位")
    R.p("本实验要求以数据库为核心构建一个具备完整业务流程的应用系统，并在其基础上使用 SeekDB "
        "增加一项与业务紧密结合的智能功能。核心原则是：数据库应用是主体，智能功能是增强，"
        "既不能给现成的 SeekDB 示例套一个网页界面，也不能用与业务数据无关的独立聊天窗口代替智能功能。")
    R.p("据此，本实验选择参考题目一“基于 SeekDB 的智能图书馆管理系统”，实现图书、作者、类别、"
        "读者、借阅五类业务对象的管理与借还流转，并把“自然语言找书”与“相似图书推荐”做成"
        "馆藏业务流程中的一环：检索结果直接回表带出库存状态，用户在看到推荐的同时就知道能不能借。")

    R.h2("1.2 任务要求与完成情况")
    R.p("对照实验任务书的基本业务功能、智能功能与数据库设计三部分要求，完成情况如下表。", indent=True)
    R.table(
        ["序号", "任务书要求", "完成情况"],
        [
            ["1", "图书管理：录入、修改、删除、查询图书信息，含编号、书名、作者、类别、简介、馆藏及可借数量",
             "已实现。`book`、`author`、`book_author` 三表建模，支持多作者与署名顺序；管理端提供增删改查页面"],
            ["2", "读者管理：维护读者信息、借阅资格和借阅记录",
             "已实现。读者状态（正常/冻结）与借阅上限构成本阅资格，借阅记录按读者维度可查"],
            ["3", "借阅与归还：支持借书、还书、续借，同步维护可借数量及借阅状态",
             "已实现。三者均在同一事务内完成，可借数量与借阅状态强一致"],
            ["4", "综合查询与统计：条件查询、热门图书、借阅数量、逾期情况",
             "已实现。列表页支持关键词/类别/可借/排序；统计页给出总量、热门 Top8、类别分布与逾期明细"],
            ["5", "用户权限：区分管理员与普通读者",
             "已实现。角色存于 `reader.role`，装饰器控制路由，读者仅可见公开信息与本人记录"],
            ["6", "异常管理：库存不足、重复借阅、超限、逾期、丢失损坏、重复归还，保证事务一致性",
             "已实现。9 个稳定错误码，借还全程事务，失败整笔回滚（含回滚失败兜底）"],
            ["7", "智能功能：对标题、简介、主题做语义检索，结合馆藏状态展示是否可借",
             "已实现。`/search` 语义检索与详情页相似推荐，结果回表带出可借数量"],
            ["8", "数据库设计：ER 图、关系模式、建表 SQL、约束、多表查询与借还事务",
             "已实现。8 张表、8 个索引，含 CHECK 约束与部分唯一索引"],
        ],
        "任务要求与完成情况对照",
        widths=[1.2, 7.0, 7.3],
        align_center_cols=[0],
        font_size=8.5,
    )

    R.h2("1.3 实验环境")
    R.table(
        ["项目", "配置"],
        [
            ["操作系统", "Windows（64 位）"],
            ["开发语言", "Python 3.13（应用层）、SQL"],
            ["Web 框架", "Flask 3.1"],
            ["数据库", "SQLite 3（关系数据与向量副本）"],
            ["向量引擎", "SeekDB 1.4.1 嵌入式（pyseekdb + pylibseekdb）"],
            ["辅助库", "NumPy 2.5（本地余弦检索）、Pillow（报告插图）"],
            ["开发方式", "单机开发，无外部数据库服务依赖，可离线运行"],
        ],
        "实验环境",
        widths=[3.6, 11.9],
        font_size=9,
    )


# ================================================================ 二、需求分析
def chapter2():
    R.h1("二、需求分析")

    R.h2("2.1 角色与权限")
    R.p("系统有两类使用者，权限边界由“能否修改数据”与“能看到谁的数据”两条线划分。")
    R.table(
        ["角色", "可用功能", "数据可见范围"],
        [
            ["普通读者", "检索图书、查看详情与相似推荐、借书、还书、续借、登记丢失、查看本人借阅",
             "全部公开图书信息；仅本人的借阅记录与罚金"],
            ["管理员", "图书增删改查、读者开户与冻结、查看全部借阅、查看统计与逾期明细",
             "全部数据"],
        ],
        "角色与权限",
        widths=[3.0, 8.0, 4.5],
        font_size=9,
    )

    R.h2("2.2 功能需求")
    R.table(
        ["编号", "功能模块", "说明"],
        [
            ["F1", "图书管理", "录入、修改、删除、查询；字段含 ISBN、书名、作者、类别、出版社、"
                             "出版年、定价、馆藏位置、简介、馆藏量与可借量"],
            ["F2", "读者管理", "维护读者信息、角色、类型、借阅上限与冻结状态"],
            ["F3", "借阅归还", "借书、还书、续借、登记丢失；同步维护可借数量与借阅状态"],
            ["F4", "查询统计", "按名称/作者/类别/可借条件筛选；统计热门图书、类别分布、逾期情况"],
            ["F5", "权限控制", "管理员与读者两级，路由级与数据级双重限制"],
            ["F6", "异常处理", "库存不足、重复借阅、超限、逾期、冻结、丢失、重复归还等"],
            ["F7", "语义检索", "自然语言找书与相似图书推荐，结果结合库存状态"],
        ],
        "功能需求清单",
        widths=[1.3, 3.0, 11.2],
        align_center_cols=[0],
        font_size=9,
    )

    R.h2("2.3 业务规则")
    R.p("业务规则决定了事务与约束的设计，本系统采用如下规则：")
    R.bullets([
        "借阅期限 30 天，到期前可续借，最多续借 2 次，每次延长 30 天；已逾期不可续借。",
        "逾期罚金按 0.2 元/天计，归还时结算；图书登记丢失按定价赔偿，且库存不回补。",
        "借阅上限按读者类型区分（学生 5 本、部分读者 3 本、教师 10 本），达到上限不能继续借。",
        "存在逾期未还记录时暂停借阅资格，须先归还并结清罚金。",
        "同一读者对同一本书不允许同时存在两条未归还记录。",
        "冻结状态的读者不能借书；管理员可随时冻结或解冻。",
    ])

    R.p("上述规则中，第 5 条与第 1 条的一部分被下沉到数据库约束（部分唯一索引、CHECK），"
        "其余在事务内的业务层判断。这样即使将来接入其他前端，规则也不会被绕过。")


# ================================================================ 三、数据库设计
def chapter3():
    R.h1("三、数据库设计")

    R.h2("3.1 概念结构设计")
    R.p("系统共 7 个实体：类别、图书、作者、读者、借阅记录，以及两个联系实体——"
        "图书-作者（多对多，带署名顺序）与图书向量（一对一，存放检索用向量）。"
        "实体联系如图 3-1。")
    R.figure(FIG / "er.png", "系统 ER 图", width_cm=15.6)

    R.p("两条联系值得说明：其一是图书与作者的多对多关系，用 `book_author` 联结并附加 `seq` "
        "字段表示署名顺序，因为真实书目中作者排序是有意义的；其二是图书与向量的 1:1 关系，"
        "单独建表而不是把向量塞进 `book`，原因见 3.5 节。")

    R.h2("3.2 关系模式")
    R.p("全部 8 张表的主键与关键约束如下。")
    R.table(
        ["表名", "中文名", "主键", "关键约束", "说明"],
        [
            ["category", "类别", "id", "name 唯一", "图书分类，删除受外键 RESTRICT 保护"],
            ["author", "作者", "id", "name 唯一", "作者信息"],
            ["book", "图书", "id", "isbn 唯一；avail ≤ total；avail ≥ 0；pub_year 区间",
             "馆藏主表，冗余可借数量"],
            ["book_author", "图书-作者", "(book_id, author_id)", "双外键；book 删除时级联",
             "多对多联结，含署名顺序 seq"],
            ["reader", "读者", "id", "card_no 唯一；role/type/status 枚举",
             "含借阅上限与密码哈希"],
            ["borrow", "借阅记录", "id", "due_date ≥ borrow_date；return_date ≥ borrow_date；"
             "fine ≥ 0；部分唯一索引", "业务主表，状态随生命周期流转"],
            ["book_vec", "图书向量", "book_id", "外键级联删除；dim 与向量长度一致",
             "语义检索的向量副本"],
            ["operation_log", "操作日志", "id", "—", "借还、增删、状态变更的审计流水"],
        ],
        "关系模式总览",
        widths=[2.6, 2.0, 2.6, 5.6, 4.7],
        font_size=8.5,
    )

    R.p("三张核心表的字段定义如下。")
    R.table(
        ["表.字段", "类型", "说明"],
        [
            ["book.title", "TEXT NOT NULL", "书名，参与语义检索"],
            ["book.category_id", "INTEGER FK", "指向 category，删除类别受限"],
            ["book.intro", "TEXT", "简介，语义检索的主要文本来源"],
            ["book.total_copies", "INTEGER ≥ 0", "馆藏总量"],
            ["book.avail_copies", "INTEGER ≥ 0 且 ≤ total", "可借数量，借还时在事务内增减"],
            ["borrow.reader_id / book_id", "INTEGER FK", "借阅双方，均 RESTRICT，防止误删"],
            ["borrow.borrow_date / due_date", "TEXT 日期", "借出日与应还日，CHECK 保证先后关系"],
            ["borrow.renew_count", "INTEGER ≥ 0", "续借次数，上限由业务层控制为 2"],
            ["borrow.status", "TEXT 枚举", "borrowed / returned / lost"],
            ["borrow.fine", "REAL ≥ 0", "罚金，归还时按逾期天数结算"],
            ["reader.card_no", "TEXT UNIQUE", "学号/工号，登录名"],
            ["reader.role / status", "TEXT 枚举", "reader/admin；active/frozen"],
            ["reader.max_borrow", "INTEGER > 0", "借阅上限，随读者类型不同"],
            ["reader.pwd_hash", "TEXT", "PBKDF2-SHA256 加盐哈希，不存明文"],
        ],
        "核心表字段说明",
        widths=[4.4, 3.6, 8.5],
        font_size=8.5,
    )

    R.h2("3.3 完整性约束")
    R.p("除常规主外键外，本设计把三条业务规则下沉到数据库，避免“应用层忘了判断”导致脏数据。")
    R.code("""-- 1) 库存不可能超过馆藏，也不可能为负
CHECK (avail_copies <= total_copies)
CHECK (avail_copies >= 0)

-- 2) 同一读者同一本书，未归还记录最多一条（部分唯一索引）
CREATE UNIQUE INDEX uq_borrow_active
    ON borrow(reader_id, book_id) WHERE status = 'borrowed';

-- 3) 日期先后关系
CHECK (due_date >= borrow_date)
CHECK (return_date IS NULL OR return_date >= borrow_date)""")
    R.p("第 2 条尤其关键：仅靠应用层“先查重再插入”，在并发下会被穿透；唯一索引是最后一道闸门，"
        "插入冲突时捕获 IntegrityError 转成友好提示。“同一本书未归还记录唯一”同时也是"
        "“一人一书不可重复借阅”这条业务规则的形式化表达。")

    R.h2("3.4 索引设计")
    R.table(
        ["索引", "定义", "服务的查询"],
        [
            ["idx_book_category", "book(category_id)", "按类别筛选馆藏"],
            ["idx_book_title", "book(title)", "按书名排序与前缀匹配"],
            ["idx_book_avail", "book(avail_copies)", "“只看可借”过滤"],
            ["uq_borrow_active", "borrow(reader_id, book_id) WHERE status='borrowed'", "防重复借阅（唯一）"],
            ["idx_borrow_reader", "borrow(reader_id, status)", "我的借阅、借阅上限计数"],
            ["idx_borrow_book", "borrow(book_id, status)", "某本书的在借情况、删除前校验"],
            ["idx_borrow_due", "borrow(due_date) WHERE status='borrowed'", "逾期扫描与统计"],
            ["idx_log_ts", "operation_log(ts)", "按时间检索审计流水"],
        ],
        "索引清单",
        widths=[3.4, 7.0, 6.1],
        font_size=8.5,
    )
    R.p("其中两个是部分索引（带 WHERE），只索引“未归还”的记录：借阅历史随时间膨胀，而在借记录"
        "数量恒定很小，部分索引既省空间又提高逾期扫描的命中率。")

    R.h2("3.5 设计权衡")
    R.p("本节记录三处有意为之的“不满足范式”或冗余，均以读写比例为依据。", indent=True)
    R.p("（1）`book.avail_copies` 是冗余字段。它本可由借阅记录聚合得出，但列表页每次都要显示"
        "“可借 4/6”，若每行都去聚合借阅表，26 本书尚可、上千本就会明显变慢。冗余一列换来读性能，"
        "代价是必须在借书、还书、登记丢失、修改藏书量四处同步，因此这四处全部放同一个事务中。")
    R.p("（2）向量单独存在 `book_vec`，不入 `book` 表。向量维度固定但模型可能更换，换模型需要整库"
        "重算向量；若向量在业务表中，重算就意味着重写业务数据。分开后可以只重建向量表。"
        "`text_src` 记录生成向量的原始文本，排查“某本书为什么搜不到”时直接比对即可。")
    R.p("（3）借阅记录不做物理删除。归还、丢失都是状态流转，历史全程可追溯，这也让“热门图书”"
        "这类统计有数据基础。")


# ================================================================ 四、系统实现
def chapter4():
    R.h1("四、系统实现")

    R.h2("4.1 技术选型")
    R.table(
        ["层次", "选型", "理由"],
        [
            ["Web 框架", "Flask 3.1", "轻量、路由与模板够用，便于把注意力放在数据库设计上"],
            ["数据库", "SQLite 3", "单文件、零安装，支持外键、CHECK、部分索引与事务，"
                                 "课程演示无需部署数据库服务"],
            ["向量引擎", "SeekDB 1.4.1（嵌入式）", "任务书推荐方案，pyseekdb 可直接在进程内使用"],
            ["向量计算", "自实现哈希向量 + NumPy 余弦", "离线可用，不依赖模型下载；同时作为 SeekDB 的降级通道"],
            ["模板与样式", "Jinja2 + 手写 CSS", "无前端构建链，便于答辩现场直接讲清页面结构"],
            ["测试", "纯 Python 断言脚本", "不引入 pytest 依赖，双击即可跑 20 条用例"],
        ],
        "技术选型",
        widths=[2.8, 4.6, 9.1],
        font_size=8.5,
    )

    R.h2("4.2 模块划分")
    R.table(
        ["文件", "职责"],
        [
            ["app.py", "路由与鉴权：登录、图书列表/详情、语义搜索、借还操作、管理端"],
            ["services.py", "业务层：图书与读者的增删改查、借还事务、统计、异常类定义"],
            ["search.py", "检索门面：SeekDB 索引维护、查询、近邻合并与回表过滤"],
            ["embeddings.py", "向量化：分词、虚词过滤、符号哈希、L2 归一化、同义词扩展"],
            ["db.py", "连接与事务：BEGIN IMMEDIATE 写事务、读连接、日志写入"],
            ["schema.sql", "建表 DDL：8 张表、约束与索引"],
            ["init_data.py", "初始化：建库、灌入 26 本演示图书与借阅记录、构建向量"],
            ["tests/test_flow.py", "自测：20 条用例，覆盖事务、异常、权限与检索"],
        ],
        "模块划分",
        widths=[3.6, 12.9],
        font_size=8.5,
    )
    R.p("分层遵循“路由薄、业务厚”：路由只做参数解析与跳转，所有业务规则集中在服务层，"
        "因此同一套规则既能被网页调用，也能被测试脚本直接调用，不会出现“页面能过、接口不过”的偏差。")

    R.h2("4.3 借还事务的实现")
    R.p("借书是本系统唯一需要严格并发的操作：同一本书可能被多人同时点击借阅。实现要点是先取写锁，"
        "再把“判断库存”和“扣减库存”合并成一条语句。")
    R.code("""BEGIN IMMEDIATE;                                  -- 立即取写锁，避免读后升级失败
  SELECT * FROM reader WHERE id = ?;                -- 冻结状态
  SELECT COUNT(*) FROM borrow WHERE reader_id = ? AND status = 'borrowed';   -- 上限
  SELECT COUNT(*) FROM borrow WHERE reader_id = ? AND status = 'borrowed'
                                AND due_date < ?;   -- 逾期拦截
  SELECT 1 FROM borrow WHERE reader_id = ? AND book_id = ?
                       AND status = 'borrowed';     -- 重复借阅
  UPDATE book SET avail_copies = avail_copies - 1
   WHERE id = ? AND avail_copies > 0;               -- 判断与扣减合一
  -- rowcount = 0 → 库存不足，抛异常整笔回滚
  INSERT INTO borrow(reader_id, book_id, borrow_date, due_date, status)
       VALUES (?, ?, ?, ?, 'borrowed');
  INSERT INTO operation_log(actor, action, detail) VALUES (?, 'borrow', ?);
COMMIT;""")
    R.p("为什么不用“先 SELECT 判断再 UPDATE”：两次请求之间有空窗，两个读者可能同时看到“还剩 1 本”。"
        "把条件写进 UPDATE 的 WHERE，让数据库的行锁来保证原子性，是“检查即执行”的标准写法。"
        "为什么用 BEGIN IMMEDIATE：SQLite 默认的延迟事务先拿读锁、写时再升级，并发升级会返回 "
        "SQLITE_BUSY；一开始就拿写锁，把并发点收敛为串行，逻辑简单且不会死锁。")

    R.p("还书的关键是罚金结算与库存回补，同样在一个事务内完成：")
    R.code("""UPDATE borrow SET status = 'returned', return_date = ?, fine = ? WHERE id = ?;
UPDATE book SET avail_copies = MIN(avail_copies + 1, total_copies) WHERE id = ?;""")
    R.p("`MIN(...)` 看似多余，实则是必要防御：登记丢失会把 `total_copies` 减 1，若同一本书先丢失、"
        "后又归还另一册，直接 `+1` 就可能超过总量并撞上 CHECK 约束。")

    R.p("回滚本身也可能失败（BEGIN 未成功、连接已断），因此事务封装遵循“只有 BEGIN 成功才 ROLLBACK，"
        "且 ROLLBACK 的异常要吞掉”的原则：否则回滚失败会抛出新的异常，把真正的业务错误盖住——"
        "这个问题在自测中真实出现过一次，详见第七章。")

    R.h2("4.4 异常处理")
    R.p("业务异常统一继承 `LibraryError`，每个子类带稳定错误码，页面直接展示、接口以 JSON 返回、"
        "测试直接断言，三处口径一致。")
    R.table(
        ["错误码", "触发条件", "系统行为"],
        [
            ["OUT_OF_STOCK", "可借数量为 0", "条件更新未命中，整笔回滚，提示已全部借出"],
            ["DUPLICATE_BORROW", "同一读者同一本书已有未还记录", "事务内查重 + 唯一索引双保险"],
            ["LIMIT_EXCEEDED", "在借数达到借阅上限", "事务内计数后拒绝"],
            ["READER_HAS_OVERDUE", "存在逾期未还记录", "拒绝新借，提示先归还"],
            ["READER_FROZEN", "读者状态为冻结", "拒绝借阅"],
            ["ALREADY_RETURNED", "重复归还或已登记丢失", "拒绝，库存不变"],
            ["RENEW_OVERDUE / RENEW_LIMIT", "逾期续借 / 超过 2 次", "拒绝并给出原因"],
            ["NOT_OWNER", "归还或续借他人的书", "403 拒绝"],
            ["VALIDATION", "参数或业务规则不合法（如藏书量小于在借数）", "拒绝并提示"],
        ],
        "业务异常与处理",
        widths=[4.2, 6.2, 6.1],
        font_size=8.5,
    )

    R.h2("4.5 权限与会话")
    R.p("会话中只保存 `reader_id`，每次请求通过 `current_user()` 回查读者记录。这是有意的设计："
        "若把角色写进会话，管理员冻结某读者后，该读者仍能以旧会话借书，直到重新登录；"
        "回查则让冻结、删除立即生效，代价是每个请求多一次主键查询。")
    R.p("鉴权由两个装饰器完成：`@login_required` 与 `@admin_required`；数据级隔离则在归还与续借时"
        "额外校验记录的归属（`NOT_OWNER`），防止读者通过改 URL 归还他人的书。")
    R.p("页面结构见图 4-1 与图 4-2。列表页是业务入口，顶部搜索框是语义检索的入口；"
        "详情页下方是相似图书推荐，与业务数据同屏。")
    R.figure(SHOT / "books.png", "馆藏图书列表页", width_cm=15.5)
    R.figure(SHOT / "detail.png", "图书详情页与相似图书推荐", width_cm=15.5)


# ================================================================ 五、智能功能
def chapter5():
    R.h1("五、智能功能的实现")

    R.h2("5.1 总体思路")
    R.p("题目要求“对图书标题、简介或主题进行语义检索，并结合馆藏状态展示是否可借”。"
        "本系统的做法是：向量只负责排序，可借性、类别、作者一律来自关系库的 JOIN。"
        "整体流程见图 5-1。")
    R.figure(FIG / "flow.png", "语义检索流程", width_cm=15.6)

    R.p("这样设计的好处是职责清晰：向量检索回答“哪些书相关”，关系库回答“这本书现在能不能借”；"
        "后者是会变的业务状态，绝不能烧进向量里。")

    R.h2("5.2 向量化方案")
    R.p("默认向量器是离线可用的哈希向量：中文按单字与相邻二元词切分，英文按整词切分，去掉虚词后，"
        "用 MD5 的前 4 字节决定落入 1024 维中的哪一维，第 5 字节的最低位决定正负号（符号哈希，"
        "可抵消部分碰撞），词频取 1+ln(n) 为权重，最后做 L2 归一化，于是“余弦相似度”退化为点积。")
    R.code("""tokens  = 单字 + 相邻二元词 + ASCII 整词，去掉虚词表
for tok, n in 词频统计:
    idx  = md5(tok)[0:4] 的小端整数 % 1024
    sign = +1 或 -1      # md5(tok)[4] 的最低位
    vec[idx] += sign * (1 + ln(n))
vec /= ||vec||""")
    R.p("为什么不用 pyseekdb 的默认向量函数：它依赖 MNN 推理库与模型文件，首次调用需要下载模型，"
        "机房网络不稳定时演示会直接失败。本方案不联网、不依赖 GPU，答辩现场不会卡住；"
        "同时保留了替换接口——实现 `dim / embed / embed_batch` 三个方法后即可换成真实语义模型，"
        "业务代码零改动。这一取舍在报告第七章“局限”中一并说明。")

    R.h2("5.3 检索与业务规则的结合")
    R.p("纯字面向量有两个明显问题，本系统各用一条规则修补：")
    R.p("（1）类别意图被稀释。查询“推荐有关人工智能与未来社会的科幻小说”时，《机器学习基础》"
        "因“人工智能”字面命中而排到《银翼边缘》前面。处理办法是识别查询中的类别名，"
        "给同类图书加 0.15 的分数（上限截断到 1.0）——用户的类别意图本身就是强信号。")
    R.p("（2）同义词无法召回。中文里“科幻”与“赛博”“星际”不会字面重合。处理办法是在查询侧做"
        "同义词扩展（文档侧不扩展），使召回更宽，再由余弦排序收敛。需要说明的是：这是"
        "同义词增强，不是模型能力，报告与答辩中不应夸大。")
    R.p("（3）虚词噪声。`的/了/想/了解` 这类词不携带语义，却会让向量被高频维度稀释。"
        "实测把虚词表补全后，查询“想了解明朝的政治制度”的第二名从《三体》变为《明朝那些事儿》，"
        "相关度排序明显更符合直觉。")

    R.h2("5.4 SeekDB 的接入")
    R.p("系统使用 pyseekdb 的嵌入式模式：进程内启动 seekdb 引擎，数据目录落在项目下的 "
        "`seekdb_store/`，集合名为 `book_index`，键为图书 id，元数据带 book_id。")
    R.code("""import pyseekdb
from pyseekdb import HNSWConfiguration

client = pyseekdb.Client(path=SEEKDB_PATH)
cfg = HNSWConfiguration(dimension=1024, distance="cosine",
                        sync_mode="immediate")     # 关键：默认 async
col = client.create_collection(name="book_index",
                               configuration=cfg,
                               embedding_function=None)   # 关键：不加载默认模型
col.upsert(ids=str(book_id), embeddings=[vec], documents=[text],
           metadatas=[{"book_id": book_id}])""")
    R.p("接入过程中遇到三个问题，均已在代码注释中标注：")
    R.bullets([
        "Windows 上 `pip install pyseekdb` 装不出嵌入式引擎：其依赖声明为 "
        "`pylibseekdb; sys_platform == \"linux\" or (sys_platform == \"darwin\" and arm64)`，"
        "把 Windows 排除在外，但 PyPI 上实际有 win_amd64 轮子，需再执行 `pip install pylibseekdb`。",
        "不传 `embedding_function` 时默认使用 `DefaultEmbeddingFunction`，它会去加载 MNN 推理库；"
        "本项目向量已自行计算，故显式传 `None` 并给出维度。",
        "HNSW 索引默认 `sync_mode=async`，写入后立即查询会返回空结果（ids 为 `[[]]`），"
        "看起来像索引没生效；改为 `immediate` 或查询前调用 `refresh_index()` 即可。",
    ])

    R.h2("5.5 降级设计")
    R.p("嵌入式引擎依赖原生库与平台支持，一旦不可用，功能不应整体失效。因此系统把向量副本存在"
        "关系库的 `book_vec` 表中，SeekDB 只作为加速索引：初始化失败则在启动日志中告警并切换为 "
        "NumPy 余弦扫描，页面顶部会显示当前后端。")
    R.p("这不是权宜之计而是有意的架构选择：书量不大时暴力扫描反而更快，而两种实现的距离度量一致，"
        "结果可以互验（见 6.3 节）。演示环境不确定性大，宁可降级也不要白屏。")

    R.h2("5.6 检索效果")
    R.p("在 26 本、7 个类别的演示数据上，四个典型查询的前三名如下表（相似度已含类别加权）。")
    R.table(
        ["查询", "第 1 名", "第 2 名", "第 3 名"],
        [
            ["推荐有关人工智能与未来社会的科幻小说", "银翼边缘（科幻）0.429", "神经漫游者（科幻）0.378",
             "未来简史（历史）0.364"],
            ["想了解明朝的政治制度", "万历十五年（历史）0.245", "明朝那些事儿（历史）0.158", "三体（科幻）0.073"],
            ["用 Python 学编程", "Python编程从入门到实践（计算机）0.147", "机器学习基础（计算机）0.137",
             "经济学原理（经济）0.097"],
            ["宇宙和时间的科普书", "时间简史（科普）0.572", "宇宙的琴弦（科普）0.394", "失控（科普）0.225"],
        ],
        "语义检索效果示例",
        widths=[4.6, 4.2, 4.2, 3.5],
        font_size=8.5,
    )
    R.p("“科幻小说”这个查询的首位是《银翼边缘》而非《未来简史》，正是类别加权起作用的体现；"
        "而《未来简史》仍保留在第三位，说明加权是“偏好”而非“硬过滤”，符合用户可能想看"
        "相关非虚构作品的预期。")
    R.figure(SHOT / "search.png", "语义检索页面（后端为 seekdb）", width_cm=15.5)


# ================================================================ 六、测试
def chapter6():
    R.h1("六、系统测试")

    R.h2("6.1 测试方法")
    R.p("测试采用脚本化断言而非人工点选：20 条用例覆盖借还事务、6 类业务异常、权限隔离、"
        "语义检索与端到端网页流程，命令为 `python tests/test_flow.py`，全部通过时退出码为 0。"
        "每个用例使用独立初始化的数据库，避免用例间互相污染。")

    R.h2("6.2 功能测试用例")
    R.table(
        ["编号", "用例", "预期结果", "结果"],
        [
            ["T01", "正确账号密码登录", "登录成功，返回读者信息", "通过"],
            ["T02", "错误密码登录", "抛出 AUTH_FAILED", "通过"],
            ["T03", "借书", "可借数减 1，生成借阅记录，应还日为 30 天后", "通过"],
            ["T04", "重复借同一本书", "抛出 DUPLICATE_BORROW", "通过"],
            ["T05", "借完全部库存后再借", "抛出 OUT_OF_STOCK，且库存不被扣减", "通过"],
            ["T06", "达到借阅上限再借", "抛出 LIMIT_EXCEEDED", "通过"],
            ["T07", "冻结读者借书", "抛出 READER_FROZEN", "通过"],
            ["T08", "有逾期记录时借书", "抛出 READER_HAS_OVERDUE", "通过"],
            ["T09", "逾期归还", "计算逾期天数与罚金，库存回补 1", "通过"],
            ["T10", "归还他人的书", "抛出 NOT_OWNER", "通过"],
            ["T11", "续借两次后第三次续借", "前两次成功，第三次抛出 RENEW_LIMIT", "通过"],
            ["T12", "逾期后续借", "抛出 RENEW_OVERDUE", "通过"],
            ["T13", "登记丢失", "状态置 lost，按定价计罚金，库存不回补", "通过"],
            ["T14", "事务中途失败", "库存不变、无借阅记录残留（回滚生效）", "通过"],
            ["T15", "删除有在借记录的图书", "抛出 VALIDATION，拒绝删除", "通过"],
            ["T16", "语义检索相关性", "Top-N 含《银翼边缘》等科幻书，分数降序且在 [0,1]", "通过"],
            ["T17", "检索 + 只看可借", "结果中不出现零库存图书", "通过"],
            ["T18", "统计查询", "总量、热门、类别分布、逾期口径一致", "通过"],
            ["T19", "端到端网页流程", "登录→列表→详情→搜索→借书→重复借书提示，全链路 200", "通过"],
            ["T20", "角色权限", "读者访问管理页被重定向；管理员可访问", "通过"],
        ],
        "功能测试用例",
        widths=[1.4, 4.6, 8.4, 1.6],
        align_center_cols=[0, 3],
        font_size=8.5,
    )

    R.h2("6.3 一致性测试")
    R.p("同一份数据分别用 SeekDB 与 NumPy 两条通道检索，结果必须一致，否则说明两处距离度量"
        "或排序逻辑不一致。实测四个查询的 Top-5 书名与顺序完全相同，分数差小于 0.001，"
        "说明 SeekDB 通道可以安全替换。")
    R.p("事务一致性则由 T14 专门验证：在借书事务内人为让“写日志”函数抛异常，断言可借数量未变、"
        "借阅记录未残留，确认 `ROLLBACK` 真正生效。这条用例在开发中抓到过一个真实缺陷——"
        "回滚语句本身失败时抛出的新异常会覆盖原始业务异常，导致错误码变成 "
        "`no transaction is active`（见第七章）。")

    R.p("统计页与借阅记录页见图 6-1、图 6-2。")
    R.figure(SHOT / "stats.png", "统计分析页（热门、类别分布、逾期明细）", width_cm=15.5)
    R.figure(SHOT / "borrows.png", "借阅记录页（含逾期与罚金）", width_cm=15.5)


# ================================================================ 七、问题
def chapter7():
    R.h1("七、遇到的问题与解决")
    R.p("开发过程中真正卡住过的问题如下，按“现象—原因—解决”记录，"
        "其中前三条是本次实验比较有价值的收获。")
    R.table(
        ["现象", "原因", "解决"],
        [
            ["查询“想了解明朝的政治制度”，《明朝那些事儿》排第 6，被无关书压住",
             "虚词表用 `set(\"…\".split())` 构造，而中文字串没有空格，`split()` 返回整串一个元素，"
             "等于完全没过滤",
             "改为“单字集合 + 词表”两段拼接；虚词表由 1 条变为 64 条，相关书升至第 2"],
            ["续借逾期书时抛出的异常变成 `no transaction is active`，掩盖了真正的业务错误",
             "写事务封装中无条件执行 `ROLLBACK`，当 `BEGIN` 本身失败（或已回滚）时回滚语句再抛异常",
             "记录事务是否真正开启，只在开启后回滚，且吞掉回滚异常，保证原始错误不被替换"],
            ["写入向量成功但查询返回空结果（ids 为 `[[]]`）",
             "SeekDB 的 HNSW 索引默认 `sync_mode=async`，索引尚未同步",
             "建集合时指定 `sync_mode=\"immediate\"`，或在查询前调用 `refresh_index()`"],
            ["`create_collection` 报 `ModuleNotFoundError: MNN`",
             "未显式传 `embedding_function` 时，pyseekdb 默认使用 `DefaultEmbeddingFunction`，"
             "其依赖 MNN 推理库",
             "显式传 `embedding_function=None` 并给出向量维度"],
            ["Windows 上 `pip install pyseekdb` 后仍提示“嵌入式不可用”",
             "pyseekdb 的依赖标记把 Windows 排除，`pylibseekdb` 不会被自动安装",
             "额外执行 `pip install pylibseekdb`（PyPI 提供 win_amd64 轮子）"],
            ["演示数据里可借数与借阅记录对不上",
             "初始化脚本直接插入借阅记录，忘了同步扣减可借数量",
             "初始化时对每条未归还记录同时执行库存扣减，并加 CHECK 约束兜底"],
            ["首页列表偶发显示“可借 -1”",
             "早期版本在归还时无条件 `+1`，与丢失登记的 `total-1` 叠加导致越界",
             "改为 `MIN(avail+1, total)`，并由 CHECK 约束保证不越界"],
        ],
        "问题与解决记录",
        widths=[4.6, 6.2, 5.7],
        font_size=8.5,
    )
    R.p("这些问题有一个共性：都不是“写错了语法”，而是对数据库语义或第三方库默认行为的误解。"
        "把它们记录下来比修好代码本身更有价值——第 2 条如果没被自测抓到，线上表现会是"
        "“借书失败但提示风马牛不相及”，极难排查。")


# ================================================================ 八、C++ 原型
def chapter8():
    R.h1("八、语言可移植性初探（C++ 原型）")
    R.p("为确认该方案是否受实现语言限制，另写了一个纯 C++ 原型：读取同一个 SQLite 库与同一张 "
        "`book_vec` 向量表，自行实现分词、哈希、余弦与类别加权，并用 Winsock 提供 HTTP 服务。"
        "结果与 Python 版逐位一致。")
    R.table(
        ["查询", "Python 前两名", "C++ 前两名"],
        [
            ["想了解明朝的政治制度", "万历十五年 0.245 / 明朝那些事儿 0.158",
             "万历十五年 0.245 / 明朝那些事儿 0.158"],
            ["推荐有关人工智能与未来社会的科幻小说", "银翼边缘 0.429 / 神经漫游者 0.378",
             "银翼边缘 0.429 / 神经漫游者 0.378"],
            ["用 Python 学编程", "Python编程从入门到实践 0.147 / 机器学习基础 0.137",
             "Python编程从入门到实践 0.147 / 机器学习基础 0.137"],
            ["宇宙和时间的科普书", "时间简史 0.572 / 宇宙的琴弦 0.394",
             "时间简史 0.572 / 宇宙的琴弦 0.394"],
        ],
        "Python 与 C++ 两种实现的一致性",
        widths=[4.4, 6.0, 6.1],
        font_size=8.5,
    )
    R.p("结论分两半：业务逻辑与向量检索可以纯 C++ 实现，不依赖 Python；但 SeekDB 目前只提供 "
        "Python SDK（`pylibseekdb` 包内仅 `.pyd` 与 `.dll`，无对外 `.h/.lib`），C++ 若要用 seekdb "
        "引擎，只能连接其服务端（MySQL 协议）或通过 Python 侧服务中转。此外该原型在 MinGW g++ 6.3 "
        "下无法编译 cpp-httplib（缺 `std::thread`），说明“换语言重写”的隐性成本主要在生态与工具链，"
        "而不在算法本身。这也是本实验最终选择 Python 实现的原因。")


# ================================================================ 九、总结
def chapter9():
    R.h1("九、总结与展望")

    R.h2("9.1 完成情况")
    R.p("本实验完成了一个以数据库为核心的图书馆业务系统：8 张表覆盖图书、作者、类别、读者、借阅"
        "与向量，借还书全程事务，异常有稳定的错误码与处理路径；在此基础上用 SeekDB 的向量能力"
        "实现了与业务同屏的语义找书与相似推荐。20 条自测用例全部通过，系统可离线单机运行。")
    R.p("就“数据库是主体、智能是增强”这一核心原则而言，本系统的智能功能没有独立成聊天窗口，"
        "而是嵌在列表页搜索与详情页推荐两处业务入口，检索结果一律回表取库存——这是本实验"
        "最想强调的设计取向。")

    R.h2("9.2 不足与改进方向")
    R.bullets([
        "单机 SQLite 无并发扩展能力；高并发场景应迁移到 MySQL/PostgreSQL，"
        "以 `SELECT … FOR UPDATE` 或版本号乐观锁替代 `BEGIN IMMEDIATE`。",
        "向量器是哈希词袋，语义能力有限；应替换为真实 embedding 模型（MNN 或在线 API），"
        "接口已预留，只需实现三个方法并重建索引。",
        "缺少预约（hold）队列与罚金收取流程，热门书归还后仍为先到先得。",
        "罚金标准、借期、续借次数目前是常量，应抽取为配置表以适配不同馆别规则。",
        "列表未做分页，演示数据量下可接受，上千册需补 limit/offset 与总数统计。",
        "可考虑把 `operation_log` 扩展为完整的审计与回溯能力（谁在何时改了什么）。",
    ])

    R.p("总的来说，这次实验最大的收获不是把功能跑通，而是理解了三条边界：业务规则应该尽量下沉到"
        "数据库约束、智能功能必须回到业务数据上才能产生价值、以及第三方库的默认行为（事务隔离、"
        "索引同步、模型加载）往往比语法更容易出错。")


# ================================================================ 附录
def appendix():
    R.h1("附录 A　运行说明与演示账号")
    R.p("项目位于 `work/library-seekdb`，依赖已装在自带的 `.venv` 中，可直接运行。", indent=True)
    R.code("""cd work\\library-seekdb
.\\run.bat                 # 双击或在命令行执行，自动打开 http://127.0.0.1:5000

# 等价的命令行方式
.venv\\Scripts\\python.exe app.py
# 重置演示数据
.\\run.bat reset""")
    R.table(
        ["角色", "账号", "密码", "用途"],
        [
            ["管理员", "admin", "admin123", "图书与读者管理、统计"],
            ["读者甲", "2023000001", "123456", "正常借还演示"],
            ["读者乙", "2023000002", "123456", "正常借还演示"],
            ["读者丙", "2023000003", "123456", "含逾期记录，演示借阅拦截"],
        ],
        "演示账号（均为示例数据，非真实人员）",
        widths=[3.0, 4.0, 3.5, 6.0],
        font_size=9,
    )

    R.h1("附录 B　关键 SQL")
    R.p("建表语句节选（完整见 `schema.sql`）：", indent=True)
    R.code("""CREATE TABLE book (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn         TEXT    UNIQUE,
    title        TEXT    NOT NULL,
    category_id  INTEGER NOT NULL REFERENCES category(id) ON DELETE RESTRICT,
    price        REAL    NOT NULL DEFAULT 0 CHECK (price >= 0),
    intro        TEXT,
    total_copies INTEGER NOT NULL DEFAULT 1 CHECK (total_copies >= 0),
    avail_copies INTEGER NOT NULL DEFAULT 1 CHECK (avail_copies >= 0),
    CHECK (avail_copies <= total_copies)
);

CREATE TABLE borrow (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    reader_id   INTEGER NOT NULL REFERENCES reader(id) ON DELETE RESTRICT,
    book_id     INTEGER NOT NULL REFERENCES book(id)   ON DELETE RESTRICT,
    borrow_date TEXT    NOT NULL,
    due_date    TEXT    NOT NULL,
    return_date TEXT,
    renew_count INTEGER NOT NULL DEFAULT 0 CHECK (renew_count >= 0),
    status      TEXT    NOT NULL DEFAULT 'borrowed'
                CHECK (status IN ('borrowed','returned','lost')),
    fine        REAL    NOT NULL DEFAULT 0 CHECK (fine >= 0),
    CHECK (due_date >= borrow_date)
);""")
    R.p("统计查询节选：", indent=True)
    R.code("""-- 热门图书 Top 8
SELECT bk.title, COUNT(*) AS times
FROM borrow br JOIN book bk ON bk.id = br.book_id
GROUP BY bk.id ORDER BY times DESC LIMIT 8;

-- 逾期明细（含逾期天数）
SELECT br.id, bk.title, r.name, br.due_date,
       julianday('now','localtime') - julianday(br.due_date) AS overdue_days
FROM borrow br
JOIN book bk ON bk.id = br.book_id
JOIN reader r ON r.id = br.reader_id
WHERE br.status = 'borrowed' AND br.due_date < date('now','localtime');""")

    R.h1("附录 C　项目结构")
    R.code("""library-seekdb/
├── app.py              # 路由与鉴权
├── services.py         # 业务层：图书/读者/借还事务/统计/异常
├── search.py           # 语义检索：SeekDB 索引 + SQLite 降级
├── embeddings.py       # 向量化：分词/虚词/哈希/归一化/同义词
├── db.py               # 连接与写事务（BEGIN IMMEDIATE）
├── schema.sql          # 建表 DDL
├── init_data.py        # 初始化与演示数据
├── check_seekdb.py     # SeekDB 环境自检脚本
├── make_figures.py     # 报告插图生成
├── report_kit.py       # 报告排版工具
├── build_report.py     # 本报告的生成脚本
├── templates/          # 8 个 Jinja 模板
├── static/style.css
├── tests/test_flow.py  # 20 条自测用例
└── docs/
    ├── 设计说明.md
    ├── figures/        # ER 图、检索流程图
    └── screenshots/    # 6 张界面截图""")


if __name__ == "__main__":
    cover()
    toc()
    chapter1()
    chapter2()
    chapter3()
    chapter4()
    chapter5()
    chapter6()
    chapter7()
    chapter8()
    chapter9()
    appendix()
    R.footer_page_number()
    R.save(OUTPUT)
