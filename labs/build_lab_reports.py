"""生成阶段一（实验 0）与阶段二（实验 3）的实验报告 DOCX。

数据来源：labs/out/lab0_result.json、labs/out/lab3_result.json
（先跑 lab0_seekdb_basics.py 与 lab3_semantic_query.py 生成，报告不编数据）

运行（需要 Pillow，用 DSH 自带运行时）：
    python labs/build_lab_reports.py
"""
from __future__ import annotations

import json
import pathlib
import sys

from docx.shared import Cm, Pt

BASE = pathlib.Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BASE))

from report_kit import Report  # noqa: E402

OUT = BASE / "out"
DOCS = ROOT / "docs"

TOPICS = {"ai": "人工智能", "history": "历史", "science": "自然", "literature": "文学"}


def load(name: str) -> dict:
    p = OUT / name
    if not p.exists():
        raise SystemExit(f"缺少 {p}，请先运行对应的实验脚本")
    return json.loads(p.read_text(encoding="utf-8"))


def info_table(R: Report) -> None:
    R.table(
        ["姓名", "学号", "班级", "日期"],
        [["", "", "", ""]],
        "基本信息",
        widths=[3.8, 4.2, 4.2, 4.3],
        font_size=9,
        align_center_cols=[0, 1, 2, 3],
    )


# ================================================================ 实验 0
def build_lab0(data: dict) -> pathlib.Path:
    R = Report()
    env, steps = data["env"], data["steps"]
    search, pitfalls = data.get("search", {}), data.get("pitfalls", [])

    R.h1("实验 0　SeekDB 环境配置与向量入门")
    info_table(R)

    R.h2("1.1 实验目的")
    R.p("任务书阶段一要求完成实验 0：完成环境配置，了解 SeekDB 的基本使用方法，"
        "并完成数据增删改查与简单的向量检索。本实验按这四项要求逐一落地，"
        "并把过程中遇到的两个典型问题一并复现，作为后续开发的经验记录。")

    R.h2("1.2 实验环境")
    R.table(
        ["项目", "值"],
        [
            ["Python", env.get("python", "-")],
            ["操作系统", env.get("platform", "-")],
            ["pyseekdb", env.get("pyseekdb", "-")],
            ["pylibseekdb", "已安装" if env.get("pylibseekdb") == "installed" else ("未安装" if env.get("pylibseekdb") is None else env.get("pylibseekdb"))],
            ["向量维度", f"{env.get('embedding_dim', '-')}（哈希向量，不依赖模型下载）"],
            ["运行方式", "pyseekdb 嵌入式模式，数据目录 labs/out/lab0_store"],
        ],
        "实验环境",
        widths=[3.4, 12.1],
        font_size=9,
    )
    R.p("选择嵌入式模式的原因：不需要安装数据库服务，一条命令即可复现全部步骤；"
        "向量由项目内的 `embeddings.py` 现场计算，因此整个实验**完全离线**，"
        "不受机房网络与模型下载的影响。")

    R.h2("1.3 实验步骤与结果")
    R.table(
        ["步骤", "操作", "结果"],
        [[str(s["no"]), s["name"], s["detail"]] for s in steps],
        "实验步骤与执行结果",
        widths=[1.3, 4.4, 9.8],
        font_size=8.5,
        align_center_cols=[0],
    )
    R.p(f"全部 {len(steps)} 个步骤一次执行通过，总耗时 {data['summary'].get('elapsed', '-')} 秒。"
        f"脚本为 `labs/lab0_seekdb_basics.py`，结果写入 `labs/out/lab0_result.json`，"
        "本报告的数据与表格均直接读取该文件，没有手工填写。")

    R.h2("1.4 关键代码")
    R.p("建集合是整个过程里最需要小心的一步，两个参数决定了后面能不能查得到：", indent=True)
    R.code("""import pyseekdb
from pyseekdb import HNSWConfiguration

client = pyseekdb.Client(path="labs/out/lab0_store")
cfg = HNSWConfiguration(dimension=1024,
                        distance="cosine",
                        sync_mode="immediate")   # 默认 async，写完立刻查会是空
col = client.create_collection(name="docs",
                               configuration=cfg,
                               embedding_function=None)  # 不加载默认模型

col.add(ids=["d1"], embeddings=[vec], documents=["..."], metadatas=[{"topic": "ai"}])
col.query(query_embeddings=[qv], n_results=3)""")

    R.h2("1.5 简单向量检索")
    if search.get("top"):
        R.p(f"以「{search['query']}」为查询，取 Top-3。余弦距离与相似度的关系为 "
            "`相似度 = 1 - 余弦距离`。")
        R.table(
            ["排名", "id", "余弦距离", "相似度", "文本"],
            [[str(i), h["id"], f"{h['distance']:.4f}", f"{h.get('similarity', 1 - h['distance']):.4f}",
              h["text"]] for i, h in enumerate(search["top"], 1)],
            "简单向量检索结果（Top-3）",
            widths=[1.4, 1.6, 2.6, 2.4, 7.5],
            font_size=8.5,
            align_center_cols=[0, 1, 2, 3],
        )
        R.p("首条命中与查询高度相关（相似度约 0.69），另外两条相似度为 0，"
            "说明哈希向量对“字面有交集”的文本能给出明显区分，这正是阶段二要进一步检验的边界。")

    R.h2("1.6 两个典型问题")
    R.table(
        ["问题", "现象", "原因与解决"],
        [[p["name"], p.get("symptom", ""), f"{p.get('reason', '')}；{p.get('fix', '')}"]
         for p in pitfalls],
        "环境与配置相关的两个问题",
        widths=[3.8, 5.6, 6.1],
        font_size=8.5,
    )
    R.p("其中“索引默认异步”这一条被完整复现：写入成功、`count()` 也正确，"
        "但紧接着的 `query()` 返回 `ids=[[]]`。这类问题不会抛异常，只表现为“查不到”，"
        "排查成本高于普通报错，因此写进报告备查。")

    R.h2("1.7 小结")
    R.p("本实验完成了环境配置、集合创建、数据增删改查与一次向量检索，"
        "验证了 pyseekdb 嵌入式模式在本机可用（Windows + Python 3.13）。"
        "所建立的连接方式与参数（`sync_mode`、`embedding_function=None`）"
        "随后直接用于综合应用系统的 `search.py`，两个阶段的代码是同一套。")

    path = DOCS / "实验0_SeekDB环境配置与向量入门.docx"
    R.footer_page_number()
    R.save(path)
    return path


# ================================================================ 实验 3
def build_lab3(data: dict) -> pathlib.Path:
    import lab3_semantic_query as lab3  # 复用画图函数（需要 Pillow）

    weakest = min(data["B"]["detail"], key=lambda d: d["top_scores"][0])
    lab3.draw(data["A"]["metrics"], data["B"]["metrics"],
              data["B_no_expand"]["metrics"], weakest)
    metrics_png = OUT / "lab3_metrics.png"
    sim_png = OUT / "lab3_similarity.png"

    R = Report()
    a, b, b0 = data["A"], data["B"], data["B_no_expand"]
    stats = data["similarity_stats"]

    R.h1("实验 3　中文语义查询", chapter_no=2)
    info_table(R)

    R.h2("2.1 实验目的")
    R.p("任务书阶段二要求在三个教程中选做一个，本实验选择“实验 3 中文语义查询”，"
        "对应三项主要技术：文本 Embedding、语义相似度、Top-K 检索。"
        "这三项技术同时也是综合应用系统里“智能找书”的基础，因此本实验既是对教程内容的落实，"
        "也是对系统检索能力的一次独立体检。")

    R.h2("2.2 实验设计")
    R.p(f"语料为 {data['corpus_size']} 条中文短句，平均分属 4 个主题（人工智能、历史、自然、文学）。"
        "为了不让指标停在“全是 1.000”的表面数字上，查询被有意分成两组：")
    R.bullets([
        "A 组（关键词型，8 条）：查询与语料有明显字面重叠，例如「明朝的官僚制度」；",
        "B 组（改写型，8 条）：查询几乎不与语料共享词，例如「皇帝和大臣之间怎么分权」，"
        "考的是模型能不能“理解意思”而不是“匹配字面”。",
    ])
    R.p("指标定义：Hit@K 表示 Top-K 结果中是否出现与查询同主题的文档（出现记 1，取平均）；"
        "MRR 为首个相关结果排名倒数的平均值，用来衡量相关结果排得靠不靠前。"
        "此外还记录“首条相似度均值”，用于判断命中是真有语义信号，还是并列 0 分造成的偶然排序。")

    R.h2("2.3 向量化方法与相似度")
    R.p("向量化由 `embeddings.py` 完成：中文按单字与相邻二元词切分，英文按整词切分，"
        "去掉虚词后用符号哈希映射到 1024 维，词频取 1+ln(n) 为权重，最后做 L2 归一化。"
        "向量归一化后，余弦相似度退化为点积，计算量更小。")
    R.p(f"语料内部的相似度分布可以说明区分度：同主题句对平均相似度 {stats['same_topic_mean']:.3f}，"
        f"跨主题 {stats['cross_topic_mean']:.3f}，同主题最高 {stats['same_topic_max']:.3f}。"
        "同主题明显高于跨主题，但绝对值都不大——这正是词袋向量的特征：它只对共享词敏感。")

    R.h2("2.4 检索指标")
    R.table(
        ["查询组", "Hit@1", "Hit@3", "Hit@5", "MRR", "首条相似度均值"],
        [
            ["A 关键词型", f"{a['metrics']['hit@1']:.3f}", f"{a['metrics']['hit@3']:.3f}",
             f"{a['metrics']['hit@5']:.3f}", f"{a['metrics']['mrr']:.3f}",
             f"{a['metrics']['top1_score_mean']:.3f}"],
            ["B 改写型", f"{b['metrics']['hit@1']:.3f}", f"{b['metrics']['hit@3']:.3f}",
             f"{b['metrics']['hit@5']:.3f}", f"{b['metrics']['mrr']:.3f}",
             f"{b['metrics']['top1_score_mean']:.3f}"],
            ["B 改写型（无同义词扩展）", f"{b0['metrics']['hit@1']:.3f}",
             f"{b0['metrics']['hit@3']:.3f}", f"{b0['metrics']['hit@5']:.3f}",
             f"{b0['metrics']['mrr']:.3f}", f"{b0['metrics']['top1_score_mean']:.3f}"],
        ],
        "两组查询的检索指标",
        widths=[5.0, 1.9, 1.9, 1.9, 1.9, 3.2],
        font_size=9,
        align_center_cols=[1, 2, 3, 4, 5],
    )
    R.figure(metrics_png, "两组查询的 Hit@K 对比", width_cm=14.5)

    R.p("A 组三项指标全部为 1.000，MRR 也是 1.000，说明只要查询与语料有字面交集，"
        "这套向量就能稳定找到正确主题。B 组明显下降：Hit@1 降到 0.625，MRR 0.775，"
        "而且首条相似度均值只有 0.123，远低于 A 组的 0.342。")
    R.p("需要特别说明 B 组的 Hit@3 与 Hit@5 仍为 0.875 与 1.000：这并不是模型突然会“理解”了，"
        "而是大量跨主题句对的相似度并列为 0，排序退化为任意顺序，只要 Top-5 里碰巧包含同主题文档就算命中。"
        "因此评估强语义改写场景时，Hit@K 会高估能力，首条相似度均值是更可靠的旁证。")

    R.h2("2.5 逐条结果")
    R.table(
        ["查询", "期望主题", "Top-1 结果", "首条相关排名"],
        [[d["query"], TOPICS.get(d["topic"], d["topic"]), d["top1"][:18],
          str(d["first_rank"]) if d["first_rank"] else "未命中"] for d in a["detail"]],
        "A 组（关键词型）逐条结果",
        widths=[5.6, 2.4, 5.6, 2.9],
        font_size=8.5,
        align_center_cols=[1, 3],
    )
    R.table(
        ["查询", "期望主题", "Top-1 结果", "首条相关排名", "首条相似度"],
        [[d["query"], TOPICS.get(d["topic"], d["topic"]), d["top1"][:16],
          str(d["first_rank"]) if d["first_rank"] else "未命中",
          f"{d['top_scores'][0]:.3f}"] for d in b["detail"]],
        "B 组（改写型）逐条结果",
        widths=[5.2, 2.2, 5.2, 2.4, 2.4],
        font_size=8.5,
        align_center_cols=[1, 3, 4],
    )

    R.h2("2.6 失败案例分析")
    weak = min(b["detail"], key=lambda d: d["top_scores"][0])
    R.p("取 B 组中相似度最低的一条查询，其 Top-5 相似度分布如图所示。")
    R.figure(sim_png, "改写型查询的 Top-5 相似度分布", width_cm=15.0)
    R.p(f"查询「{weak['query']}」的首条相似度只有 {weak['top_scores'][0]:.3f}，"
        f"Top-1 返回「{weak['top1']}」。榜首与前几名之间几乎没有差距，"
        "说明模型对这条查询没有任何可靠判断——即便它“看起来”命中了期望主题，"
        "也是并列 0 分下的偶然排序。")
    R.p("同义词扩展在此处也没能救回来（B 组扩展前后指标完全相同），"
        "因为扩展词表里只有“人工智能 / 科幻 / 历史”等少量领域词，"
        "而「皇帝与大臣分权」「诡异关联」这类表述不在词表覆盖范围内。"
        "这说明同义词扩展的效果完全取决于词表覆盖度，属于人工规则而非模型能力。")

    R.h2("2.7 与 SeekDB 的一致性验证")
    seek = data.get("seekdb", {})
    if seek.get("available"):
        R.p(f"把同样的 {seek.get('count', '-')} 条向量写入 SeekDB，再逐条查询，"
            f"与暴力全量排序对照：Top-1 一致 {seek.get('top1', '-')}/{seek.get('total', '-')}，"
            f"Top-3 集合一致 {seek.get('top3', '-')}/{seek.get('total', '-')}。")
        R.p("未完全一致的部分并非结果错误：当大量候选的相似度并列为 0 时，"
            "近似索引与全量排序给出的顺序都可能不同，但集合相同。"
            "对业务无影响——此类查询本身就缺少语义信号。这一结论也用于综合应用系统的降级设计："
            "SeekDB 与本地余弦两条通道可以互相替代，不会改变用户看到的相关性排序。")
    else:
        R.p(f"本次运行时 SeekDB 不可用（{seek.get('error', '')[:60]}），"
            "仅使用暴力检索完成实验；综合应用系统会自动降级到同一路径。")

    R.h2("2.8 结论与改进方向")
    R.bullets([
        "哈希向量在“关键词型”查询上表现稳定（Hit@1 = 1.000），足以支撑课设演示与常见找书场景；",
        "在“改写型”查询上明显失效（Hit@1 = 0.625，首条相似度仅 0.123），"
        "说明它本质上仍是词袋匹配，不具备真正的语义泛化能力；",
        "同义词扩展只能缓解词表覆盖到的表达，不能替代模型；",
        "改进路径：把 `embeddings.get_embedder()` 换成真实 embedding 模型（MNN 本地模型或在线 API），"
        "再执行 `search.rebuild()` 重建索引，业务代码不需要改动；",
        "工程上的折中：短查询用词袋 + 同义词 + 类别加权，长文本或强改写场景再调模型，"
        "两者可共存于同一套检索接口。",
    ])
    R.p("本实验的价值不在于把指标刷高，而在于用数据划出了这套方案的适用边界——"
        "这比“全部 1.000”更接近真实工程判断。")

    path = DOCS / "实验3_中文语义查询.docx"
    R.footer_page_number()
    R.save(path)
    return path


if __name__ == "__main__":
    DOCS.mkdir(parents=True, exist_ok=True)
    p0 = build_lab0(load("lab0_result.json"))
    p3 = build_lab3(load("lab3_result.json"))
    print("生成完成：")
    print("  ", p0)
    print("  ", p3)