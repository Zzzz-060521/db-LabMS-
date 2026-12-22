# 数据库数智系统实验 · 智能图书馆管理系统

> 仓库：`db-LabMS`　｜　题目一：基于 SeekDB 的智能图书馆管理系统
>
> | 阶段 | 内容 | 产出 |
> |---|---|---|
> | 阶段一 | 实验 0：环境配置与向量入门 | `labs/lab0_seekdb_basics.py` · `docs/实验0_*.docx` |
> | 阶段二 | 实验 3：中文语义查询（三选一） | `labs/lab3_semantic_query.py` · `docs/实验3_*.docx` |
> | 阶段三 | 综合应用：图书馆借阅系统 + 语义找书 | `app.py` 等 · `docs/数智系统综合应用实验报告.docx` |

数据库课程「数智系统综合应用」实验 · 题目一。

一个**以数据库为核心**的完整业务系统：图书 / 作者 / 类别 / 读者 / 借阅五类关系建模，
借还书走事务并处理 6 类业务异常；在此基础上用 SeekDB 的向量能力做
**馆藏语义检索 + 相似图书推荐**，检索结果回表结合库存状态展示是否可借。

> 题目红线：智能功能必须长在业务上，不能是独立聊天窗口。
> 本系统的入口是书籍列表页的搜索框和图书详情页的「相似图书」，都在业务流程里。

---

## 快速开始（Windows，零依赖服务）

**最省事：双击 `run.bat`** —— 会自动用项目自带的 `.venv` 启动并打开浏览器。

命令行方式：

```powershell
cd work\library-seekdb
.\.venv\Scripts\python.exe app.py      # 依赖已装好，直接跑
# 或： python app.py                   # 若系统 Python 已装 flask
```

数据已经初始化过（26 本图书 + 向量索引），打开 <http://127.0.0.1:5000> 就能用。
需要重置演示数据时：

```powershell
.\run.bat reset                        # 或 python init_data.py --reset
```

从零搭环境（换机器时用，等价于双击 `setup.bat`）：

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
.venv\Scripts\python.exe init_data.py
```

演示账号：

| 角色 | 账号 | 密码 | 说明 |
|---|---|---|---|
| 管理员 | `admin` | `admin123` | 管图书、管读者、看统计 |
| 学生 | `2023000001` | `123456` | 正常账号 |
| 学生 | `2023000003` | `123456` | **有一本逾期**，用来演示借阅拦截 |

> `.venv/` 是本机虚拟环境（约 247 MB，含 Flask、numpy、pyseekdb、pylibseekdb），已加入 `.gitignore`。
> **它不能直接拷到别的电脑**：venv 里写死了创建时的 Python 绝对路径（见 `.venv/pyvenv.cfg` 的 `home =`），
> 换机器或换目录就会失效。

## 换一台电脑怎么跑

```powershell
# 1) 把 library-seekdb-portable.zip（约 2.3 MB，只含源码与文档）拷过去
# 2) 解压，双击 setup.bat —— 自动建 venv、装依赖、初始化数据
# 3) 双击 run.bat 启动
```

目标机要求：**Windows 10/11 x64 + Python 3.11~3.13（64 位）**，装 Python 时勾选
"Add python.exe to PATH"。

- 装不上 `pyseekdb` / `pylibseekdb` 也能跑：`setup.bat` 会自动退到最小依赖（Flask + numpy），
  系统功能完整，只是检索降级为本地余弦（页面顶部会显示 `sqlite` 后端）。
- macOS / Linux 同样可跑（代码无平台依赖），但需要手动建 venv 并装 `pylibseekdb`
  对应的 manylinux / macOS 轮子；`setup.bat`、`run.bat` 是 Windows 专用脚本。

> 顺带说明：`lib.db` 与 `seekdb_store/` 都是可以再生成的数据，不需要拷。
> 新机器上 `setup.bat` 会重新初始化，得到同样的 26 本书与演示借阅记录。

## 界面预览

| 语义找书 | 图书详情 + 相似推荐 |
|---|---|
| ![语义搜索](docs/screenshots/search.png) | ![详情](docs/screenshots/detail.png) |

| 馆藏列表 | 借阅统计 |
|---|---|
| ![列表](docs/screenshots/books.png) | ![统计](docs/screenshots/stats.png) |

（截图在 `docs/screenshots/`，可直接放进报告。）

## 阶段一 / 阶段二的实验

任务书前两个阶段的实验单独放在 `labs/`，与综合应用共用同一套向量器：

```powershell
.venv\Scripts\python.exe labs\lab0_seekdb_basics.py    # 阶段一 实验0：环境 + 向量 CRUD + 简单检索
.venv\Scripts\python.exe labs\lab3_semantic_query.py   # 阶段二 实验3：中文语义查询（A/B 两组对照）
```

两个脚本都会把结果写成 JSON（`labs/out/*.json`），报告直接读这些文件，不手工填数。

| 实验 | 内容 | 报告 |
|---|---|---|
| 实验 0 | 环境自检、建集合、增删改查、Top-3 检索、两个典型坑复现 | `docs/实验0_SeekDB环境配置与向量入门.docx` |
| 实验 3 | 24 条语料、关键词型/改写型两组查询、Hit@K 与 MRR、失败案例分析、与 SeekDB 一致性 | `docs/实验3_中文语义查询.docx` |

实验 3 的结论是刻意做成"有话说"的：A 组 Hit@1 = 1.000，B 组（改写型）只有 0.625、
首条相似度均值 0.123——用数据说明哈希向量的能力边界，而不是堆一屏 1.000。

## 目录结构

```
library-seekdb/
├── app.py            # Flask 路由 + 登录鉴权（admin / reader 两级）
├── services.py       # 业务层：图书、读者、借还事务、统计、异常定义
├── search.py         # 语义检索：SeekDB 后端 + SQLite 兜底
├── embeddings.py     # 向量化（离线可用，可替换为真实模型）
├── db.py             # 连接池化与写事务 BEGIN IMMEDIATE
├── schema.sql        # 建表 DDL：外键、CHECK、部分唯一索引
├── init_data.py      # 初始化 + 演示数据 + 建索引
├── tests/test_flow.py# 20 条自测，覆盖事务与 6 类异常
├── check_seekdb.py   # 单独验证 SeekDB 嵌入式是否在本机可用
├── labs/             # 阶段一/二实验脚本、结果 JSON、报告生成器
├── templates/        # Jinja 模板
├── static/style.css
└── docs/             # 三份报告（docx + pdf）、设计说明、插图与截图
```

## 功能对照题目要求

| 题目要求 | 实现位置 |
|---|---|
| 1. 图书管理（录入/修改/删除/查询，含编号、书名、作者、类别、简介、馆藏及可借数量） | `services.create_book / update_book / delete_book / list_books`，`/admin/books/*` |
| 2. 读者管理（信息、借阅资格、借阅记录） | `reader` 表 + `/admin/readers`，资格 = `status` + `max_borrow` |
| 3. 借阅与归还（借书/还书/续借，同步可借数量与状态） | `services.borrow_book / return_book / renew_book`，全程事务 |
| 4. 综合查询与统计（条件查询、热门图书、借阅数量、逾期情况） | `/admin/stats`、`services.stats()`、`/books` 筛选条 |
| 5. 用户权限（管理员 / 普通读者） | `@admin_required` / `@login_required`，读者只见公开信息与自己的借阅 |
| 6. 异常管理（库存不足、重复借阅、超限、逾期、丢失损坏、重复归还 + 事务一致性） | 6 个 `LibraryError` 子类，详见下表 |
| 2. 智能功能（标题/简介/主题语义检索，结合馆藏状态） | `search.py` + `/search` + 详情页相似推荐 |
| 3. 数据库设计（建表 SQL、约束、多表查询、借还事务） | `schema.sql`、`docs/设计说明.md` |

## 异常与事务

每个异常都有稳定的 `code`，前端直接显示，测试直接断言：

| code | 触发条件 | 处理方式 |
|---|---|---|
| `OUT_OF_STOCK` | 可借数为 0 | 条件 UPDATE 未命中，整笔回滚 |
| `DUPLICATE_BORROW` | 同一读者同一本书已有未还记录 | 事务内查重 + 部分唯一索引双保险 |
| `LIMIT_EXCEEDED` | 在借数达到 `max_borrow` | 事务内计数后拒绝 |
| `READER_HAS_OVERDUE` | 有逾期未还 | 拒绝新借阅，提示先还书 |
| `READER_FROZEN` | 账号被冻结 | 拒绝 |
| `ALREADY_RETURNED` | 重复归还 / 已丢失再还 | 拒绝，不改库存 |
| `RENEW_OVERDUE` / `RENEW_LIMIT` | 逾期续借 / 超过 2 次 | 拒绝 |
| `NOT_OWNER` | 归还他人的书 | 403 拒绝 |

事务关键点（`services.borrow_book`）：

```sql
BEGIN IMMEDIATE;                                  -- 先拿写锁，拒绝并发穿透
UPDATE book SET avail_copies = avail_copies - 1
 WHERE id = ? AND avail_copies > 0;               -- 判库存与扣库存合成一条
-- rowcount = 0 → 库存不足 → ROLLBACK
INSERT INTO borrow(...) VALUES (...);
COMMIT;
```

`avail_copies` 的扣减不在应用层「先查再改」，而是靠 `AND avail_copies > 0` 让数据库来保证，
即使两个人同时点借阅也不会借成负数。

## 语义检索怎么做的

```
查询文本 ──embedding──> 向量 ──┐
                              ├─> SeekDB 近邻 top-N ──┐
                              └─> SQLite 余弦 top-N ──┤（二选一，自动降级）
                                                       ↓
                                    回表 JOIN book/category
                                                       ↓
                            结构化过滤（类别 / 只看可借）→ 截断 top-K
```

- **业务数据在关系库，向量单独存**（`book_vec`），SeekDB 只是加速索引。
  所以即使 SeekDB 没起来，系统功能也不残缺，只是退化为 NumPy 暴力余弦
  （书量小时反而更快）——这是刻意的降级设计，答辩可讲。
- 类别意图加权：查询里出现「科幻」这类词时给同类图书 +0.15，避免纯字面向量
  把《机器学习基础》排到科幻小说前面。
- 默认向量器是**离线哈希向量**（字 + 二元词 + 符号哈希），不下载模型、不联网、
  答辩现场不会卡。要换真语义模型，实现 `dim / embed / embed_batch` 三个方法后在
  `embeddings.get_embedder()` 里替换即可，其余代码零改动。

## SeekDB 说明（Windows 有个坑）

在 Windows 上直接 `pip install pyseekdb` **装不出嵌入式引擎**。pyseekdb 的依赖声明是：

```
pylibseekdb; sys_platform == "linux" or (sys_platform == "darwin" and platform_machine == "arm64")
```

平台上写死了不含 Windows，于是 `pyseekdb.Client(path=...)` 会直接报「嵌入式不可用」。
但 PyPI 上其实有 Windows 轮子，手动补一句就行：

```powershell
pip install pyseekdb
pip install pylibseekdb          # 关键：官方 marker 不会帮你装
python check_seekdb.py           # 验证嵌入式是否可用
```

`check_seekdb.py` 会依次做：导入 → 建集合 → 写 3 条向量 → 查询 → 打印后端。
跑通后把 `LIB_USE_SEEKDB` 设为 `1`（默认就是 1），页面顶部会显示后端为 `seekdb`。

### 另外两个坑（本机实测踩到的，写进报告很加分）

1. **默认 embedding_function 会拉起 MNN。** `create_collection(name=...)` 不传
   `embedding_function` 时，pyseekdb 会去用 `DefaultEmbeddingFunction`，那需要
   `MNN` 这个推理库。我们本来就算好了向量，只是想把向量存进去，不该被拖一个模型依赖，
   所以要显式传：

   ```python
   HNSWConfiguration(dimension=1024, distance="cosine", sync_mode="immediate")
   client.create_collection(name="book_index", configuration=cfg,
                            embedding_function=None)   # 关键
   ```

2. **`sync_mode` 默认是 `async`，写完立刻查会返回空结果。**
   `col.upsert(...)` 之后马上 `col.query(...)`，拿到的 `ids` 是 `[[]]`，
   看起来像"索引没生效"，实际只是索引还没同步。加 `sync_mode="immediate"`
   或查询前 `col.refresh_index()` 即可。

这两条不实际跑一遍是发现不了的，正文代码里都加了注释标记。

注意：嵌入式模式会拉起一个 `seekdb.exe` 引擎进程，首次初始化要 1–3 分钟，
数据目录约 300–400 MB，别以为卡死了。想清空重来直接删 `seekdb_store/`。

## 换用 MySQL

`schema.sql` 是 SQLite 语法，迁到 MySQL 8 只需三处改动：

1. `INTEGER PRIMARY KEY AUTOINCREMENT` → `INT PRIMARY KEY AUTO_INCREMENT`
2. `REAL` → `DECIMAL(10,2)`，`TEXT` 保留
3. 部分唯一索引 `CREATE UNIQUE INDEX ... WHERE status='borrowed'` 不支持，改用生成列：
   ```sql
   ALTER TABLE borrow ADD active_flag INT AS (IF(status='borrowed',1,NULL)) STORED;
   CREATE UNIQUE INDEX uq_borrow_active ON borrow(reader_id, book_id, active_flag);
   ```

`db.py` 换成 `pymysql` 连接即可，`services.py` 里的 SQL 基本通用
（`MIN()/MAX()`、`datetime('now')` 这类函数改成 MySQL 对应写法）。

## 自测

```powershell
python tests\test_flow.py
```

20 条用例，覆盖：登录、借书扣库存、重复借阅、库存不足、超限、冻结、逾期拦截、
归还罚金与回补、越权归还、续借上限、逾期不可续借、丢失赔偿、**事务异常回滚**、
在借不可删、语义检索相关性、可借过滤、统计口径、Web 全流程、角色权限。

`事务异常回滚` 那条值得讲：在借书事务里人为让记账函数抛异常，断言库存没被扣、
借阅记录没留下。

## 答辩时可以主动讲的三点

1. **为什么 `avail_copies` 要冗余**：借阅记录能算出可借数，但每次列表页都要聚合
   30 条记录太慢；冗余一列 + 事务保证一致，是典型的读多写少权衡。代价是必须
   在借、还、丢失、改藏书量四处同步，所以都放在同一个事务里。
2. **为什么还书要 `MIN(avail+1, total)`**：丢失登记会同时改 `total`，如果归还时
   直接 +1 可能超过总量，撞 CHECK 约束。这类「看似多余」的防御是异常处理的一部分。
3. **向量为什么单独存一张表**：换 embedding 模型时要整库重算向量，业务表不能跟着
   重写；`book_vec.text_src` 记录向量来源文本，方便排查「为什么这本书没被搜到」。
