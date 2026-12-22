"""阶段二 · 实验 3：中文语义查询（文本 Embedding / 语义相似度 / Top-K 检索）

对照任务书"实验 3 中文语义查询"的三项主要技术：
    文本 Embedding  →  embeddings.py（中文单字 + 二元词 + 符号哈希 + L2 归一化）
    语义相似度      →  余弦相似度（向量已归一化，点积即余弦）
    Top-K 检索      →  暴力全量排序 + SeekDB 近似近邻，两路结果互验

实验设计（两组查询，故意做成难易对照）
    语料：24 条中文短句，4 个主题各 6 条（人工智能 / 历史 / 自然 / 文学）
    A 组（关键词型，8 条）：查询与语料有明显字面重叠，考"能不能找对"
    B 组（改写型，8 条）：查询几乎不与语料共享词，考"能不能理解意思"

    这样设计是为了暴露一个真实结论：词袋式哈希向量在 A 组几乎满分，
    在 B 组会明显失效——这正是"需要真正的语义模型"的量化证据，
    而不是把实验做成一堆 1.000 的漂亮数字。

指标
    Hit@K = Top-K 中是否出现与查询同主题的文档（1/0，取平均）
    MRR   = 首个相关结果排名倒数的平均值

运行：
    .venv\\Scripts\\python.exe labs\\lab3_semantic_query.py
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
import time

BASE = pathlib.Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(ROOT))

import embeddings as E  # noqa: E402

OUT = BASE / "out"
STORE = OUT / "lab3_store"
OUT.mkdir(parents=True, exist_ok=True)

CORPUS = [
    ("c01", "人工智能正在改变城市治理的方式", "ai"),
    ("c02", "深度学习需要大量标注数据和算力", "ai"),
    ("c03", "机器学习模型上线前要评估泛化能力", "ai"),
    ("c04", "大语言模型可以完成文本摘要与问答", "ai"),
    ("c05", "机器人视觉在工业分拣中的应用", "ai"),
    ("c06", "推荐系统通过用户行为预测偏好", "ai"),
    ("c07", "明朝万历年间的政治制度与官僚体系", "history"),
    ("c08", "清代科举考试的流程与录取名额", "history"),
    ("c09", "唐朝长安城的城市规划与商业区", "history"),
    ("c10", "宋代海上贸易与市舶司的设立", "history"),
    ("c11", "罗马帝国后期的军事与财政危机", "history"),
    ("c12", "均田制与租庸调对唐代财政的影响", "history"),
    ("c13", "深海热液附近存在极端环境下的生命", "science"),
    ("c14", "量子纠缠实验验证了贝尔不等式", "science"),
    ("c15", "板块运动如何塑造山脉与地震带", "science"),
    ("c16", "候鸟迁徙依赖地磁场与日照长度", "science"),
    ("c17", "细胞自噬机制与衰老的关系", "science"),
    ("c18", "大气环流决定全球降水格局", "science"),
    ("c19", "《红楼梦》中大观园的空间叙事", "literature"),
    ("c20", "鲁迅小说里的看客形象与批判意识", "literature"),
    ("c21", "唐诗中的边塞意象与家国情怀", "literature"),
    ("c22", "《围城》对知识分子处境的讽刺", "literature"),
    ("c23", "沈从文笔下湘西世界的人情与乡愁", "literature"),
    ("c24", "《活着》里个体命运与时代的关系", "literature"),
]

# A 组：关键词型（与语料有明显字面重叠）
QUERIES_A = [
    ("人工智能与机器学习的应用", "ai"),
    ("神经网络的训练需要什么", "ai"),
    ("明朝的官僚制度", "history"),
    ("古代科举怎么录取", "history"),
    ("深海生物如何生存", "science"),
    ("量子物理的实验验证", "science"),
    ("红楼梦讲了什么", "literature"),
    ("鲁迅笔下的人物形象", "literature"),
]

# B 组：改写型（几乎不与语料共享词，考语义理解）
QUERIES_B = [
    ("电脑能不能代替人做判断", "ai"),
    ("模型换到新数据上为什么失灵", "ai"),
    ("皇帝和大臣之间怎么分权", "history"),
    ("读书人怎样通过考试做官", "history"),
    ("海底没有阳光也能活着的生物", "science"),
    ("微观粒子之间那种诡异的关联", "science"),
    ("一个大家族由盛转衰的故事", "literature"),
    ("旧时代读书人的尴尬处境", "literature"),
]

K_LIST = (1, 3, 5)


def cosine(a, b) -> float:
    return sum(x * y for x, y in zip(a, b))  # 已归一化


def rank(qv, corpus_vecs, k: int = 5):
    scored = sorted(((cosine(qv, v), i) for i, v in enumerate(corpus_vecs)), reverse=True)
    return scored[:k]


def evaluate(queries, corpus_vecs, use_expand: bool):
    emb = E.get_embedder()
    detail = []
    for q, topic in queries:
        qv = emb.embed_query(q) if use_expand else E.embed(q)
        ranked = rank(qv, corpus_vecs)
        topics = [CORPUS[i][2] for _, i in ranked]
        first = next((n for n, t in enumerate(topics, 1) if t == topic), None)
        detail.append({
            "query": q,
            "topic": topic,
            "top1": CORPUS[ranked[0][1]][1],
            "top_ids": [CORPUS[i][0] for _, i in ranked],
            "top_scores": [round(s, 4) for s, _ in ranked],
            "first_rank": first,
            "hit": {f"hit@{k}": 1.0 if any(t == topic for t in topics[:k]) else 0.0
                    for k in K_LIST},
        })
    summary = {f"hit@{k}": round(sum(d["hit"][f"hit@{k}"] for d in detail) / len(detail), 3)
               for k in K_LIST}
    summary["mrr"] = round(
        sum(1 / d["first_rank"] for d in detail if d["first_rank"]) / len(detail), 3)
    # 首条相似度均值：用来判断"命中"是真有语义信号，还是并列 0 分的偶然排序
    summary["top1_score_mean"] = round(
        sum(d["top_scores"][0] for d in detail) / len(detail), 4)
    return detail, summary


def similarity_stats(corpus_vecs):
    same, diff = [], []
    n = len(corpus_vecs)
    for i in range(n):
        for j in range(i + 1, n):
            s = cosine(corpus_vecs[i], corpus_vecs[j])
            (same if CORPUS[i][2] == CORPUS[j][2] else diff).append(s)
    return {
        "same_topic_mean": round(sum(same) / len(same), 4),
        "cross_topic_mean": round(sum(diff) / len(diff), 4),
        "same_topic_max": round(max(same), 4),
        "cross_topic_max": round(max(diff), 4),
    }


def seekdb_check(corpus_vecs, groups):
    """用 SeekDB 重跑一遍，与暴力检索对照（Top-1 与 Top-3 集合）。"""
    try:
        import pyseekdb
        from pyseekdb import HNSWConfiguration

        shutil.rmtree(STORE, ignore_errors=True)
        client = pyseekdb.Client(path=str(STORE))
        cfg = HNSWConfiguration(dimension=E.DIM, distance="cosine", sync_mode="immediate")
        col = client.create_collection(name="docs", configuration=cfg, embedding_function=None)
        col.add(ids=[c[0] for c in CORPUS], embeddings=corpus_vecs,
                documents=[c[1] for c in CORPUS],
                metadatas=[{"topic": c[2]} for c in CORPUS])

        emb = E.get_embedder()
        info = {"available": True, "count": col.count(), "top1": 0, "top3": 0, "total": 0}
        for queries, detail in groups:
            for (q, _), d in zip(queries, detail):
                qv = emb.embed_query(q)
                ids = (col.query(query_embeddings=[qv], n_results=5).get("ids") or [[]])[0]
                info["total"] += 1
                if ids[:1] == d["top_ids"][:1]:
                    info["top1"] += 1
                if set(ids[:3]) == set(d["top_ids"][:3]):
                    info["top3"] += 1
        return info
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}


def main() -> None:
    t0 = time.time()
    print("=" * 72)
    print("实验 3：中文语义查询")
    print("=" * 72)

    corpus_vecs = [E.embed(t) for _, t, _ in CORPUS]
    print(f"\n[1/5] 语料 {len(CORPUS)} 条 / 查询 A 组 {len(QUERIES_A)} 条 + B 组 {len(QUERIES_B)} 条")
    print(f"      向量维度 {E.DIM}（哈希向量，无需模型），耗时 {time.time() - t0:.2f}s")

    stats = similarity_stats(corpus_vecs)
    print("\n[2/5] 语料内部相似度")
    print(f"      同主题均值 {stats['same_topic_mean']:.3f}  "
          f"跨主题均值 {stats['cross_topic_mean']:.3f}  "
          f"（同主题最大值 {stats['same_topic_max']:.3f}）")

    detail_a, sum_a = evaluate(QUERIES_A, corpus_vecs, use_expand=True)
    detail_b, sum_b = evaluate(QUERIES_B, corpus_vecs, use_expand=True)
    detail_b0, sum_b0 = evaluate(QUERIES_B, corpus_vecs, use_expand=False)

    print("\n[3/5] 检索指标")
    print(f"      {'组':<24}{'Hit@1':<8}{'Hit@3':<8}{'Hit@5':<8}{'MRR':<8}首条相似度均值")
    print(f"      {'A 关键词型':<22}{sum_a['hit@1']:<8.3f}{sum_a['hit@3']:<8.3f}"
          f"{sum_a['hit@5']:<8.3f}{sum_a['mrr']:<8.3f}{sum_a['top1_score_mean']:.3f}")
    print(f"      {'B 改写型':<22}{sum_b['hit@1']:<8.3f}{sum_b['hit@3']:<8.3f}"
          f"{sum_b['hit@5']:<8.3f}{sum_b['mrr']:<8.3f}{sum_b['top1_score_mean']:.3f}")
    print(f"      {'B 改写型（无扩展）':<20}{sum_b0['hit@1']:<8.3f}{sum_b0['hit@3']:<8.3f}"
          f"{sum_b0['hit@5']:<8.3f}{sum_b0['mrr']:<8.3f}{sum_b0['top1_score_mean']:.3f}")
    print("      注：B 组多种查询的首条相似度接近 0，Hit@K 的命中部分来自并列 0 分的偶然排序。")

    print("\n      A 组逐条：")
    for d in detail_a:
        print(f"        {d['query']:<22}→ {d['top1'][:22]:<24} 排名 {d['first_rank']}")
    print("\n      B 组逐条（改写型，观察失败案例）：")
    for d in detail_b:
        mark = f"命中(第{d['first_rank']}名, {d['top_scores'][0]:.3f})" if d["first_rank"] else "未命中"
        print(f"        {d['query']:<22}→ {d['top1'][:20]:<22} {mark}")

    seek = seekdb_check(corpus_vecs, [(QUERIES_A, detail_a), (QUERIES_B, detail_b)])
    print("\n[4/5] 与 SeekDB 对照")
    if seek.get("available"):
        print(f"      SeekDB 写入 {seek['count']} 条；Top-1 一致 {seek['top1']}/{seek['total']}，"
              f"Top-3 集合一致 {seek['top3']}/{seek['total']}（并列 0 分时顺序不保证）")
    else:
        print(f"      SeekDB 不可用：{seek.get('error', '')[:80]}")

    print("\n[5/5] 生成图表")
    try:
        draw(sum_a, sum_b, sum_b0, min(detail_b, key=lambda d: d["top_scores"][0]))
        print(f"      {OUT / 'lab3_metrics.png'}")
        print(f"      {OUT / 'lab3_similarity.png'}")
    except ImportError:
        print("      跳过：当前解释器没有 Pillow，报告生成时会补画")

    result = {
        "corpus_size": len(CORPUS),
        "dimension": E.DIM,
        "similarity_stats": stats,
        "A": {"queries": len(QUERIES_A), "metrics": sum_a, "detail": detail_a},
        "B": {"queries": len(QUERIES_B), "metrics": sum_b, "detail": detail_b},
        "B_no_expand": {"metrics": sum_b0, "detail": detail_b0},
        "seekdb": seek,
        "elapsed": round(time.time() - t0, 2),
    }
    (OUT / "lab3_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n完成，耗时 {result['elapsed']}s → {OUT / 'lab3_result.json'}\n")


# ---------------------------------------------------------------- 图表
def _font(size: int, bold: bool = False):
    from PIL import ImageFont
    path = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    return ImageFont.truetype(path, size)


def draw(sum_a, sum_b, sum_b0, row) -> None:
    from PIL import Image, ImageDraw

    W, H = 820, 480
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 18), "两组查询的 Hit@K 对比", font=_font(20, True), fill=(30, 41, 59))
    d.text((40, 50), "A 关键词型（蓝） vs B 改写型（橙）", font=_font(13), fill=(100, 116, 139))

    left, top, bottom = 90, 95, 380
    axis = bottom - top
    d.line([(left, top), (left, bottom)], fill=(120, 130, 145), width=2)
    d.line([(left, bottom), (W - 40, bottom)], fill=(120, 130, 145), width=2)
    for v in (0, .25, .5, .75, 1.0):
        y = bottom - v * axis
        d.line([(left - 6, y), (left, y)], fill=(120, 130, 145), width=2)
        d.text((left - 46, y - 9), f"{v:.2f}", font=_font(13), fill=(100, 116, 139))

    for gi, (label, summary, color) in enumerate([
            ("A", sum_a, (47, 109, 246)), ("B", sum_b, (234, 88, 12))]):
        for ki, k in enumerate(K_LIST):
            v = summary[f"hit@{k}"]
            x0 = left + 70 + gi * 320 + ki * 92
            h = max(1, v * axis)
            d.rectangle([x0, bottom - h, x0 + 62, bottom], fill=color)
            d.text((x0 + 18, bottom - h - 24), f"{v:.2f}", font=_font(14, True), fill=(30, 41, 59))
            d.text((x0 + 14, bottom + 10), f"Hit@{k}", font=_font(13), fill=(51, 65, 85))
    d.text((left + 70, bottom + 44), "查询类型", font=_font(13, True), fill=(51, 65, 85))
    d.text((W - 250, 18), f"B 组无同义词扩展：Hit@1={sum_b0['hit@1']:.2f}",
           font=_font(13), fill=(120, 53, 15))
    img.save(OUT / "lab3_metrics.png")

    # 第二张：相似度最低那条查询的 Top-5 相似度
    W2, H2 = 900, 400
    img2 = Image.new("RGB", (W2, H2), "white")
    d2 = ImageDraw.Draw(img2)
    d2.text((30, 18), f"改写型查询「{row['query']}」的 Top-5 相似度", font=_font(18, True),
            fill=(30, 41, 59))
    for i, (tid, sc) in enumerate(zip(row["top_ids"], row["top_scores"])):
        text = next(c[1] for c in CORPUS if c[0] == tid)
        y = 80 + i * 58
        d2.text((30, y + 4), f"{i + 1}. {text[:24]}", font=_font(14), fill=(51, 65, 85))
        w = max(2, int(sc * 470))
        d2.rectangle([500, y, 500 + w, y + 26], fill=(253, 186, 116))
        d2.text((500 + w + 8, y + 5), f"{sc:.3f}", font=_font(13), fill=(30, 41, 59))
    d2.text((30, 372), "相似度普遍低于 0.1：改写型查询在词袋向量下几乎无信号",
            font=_font(13), fill=(120, 53, 15))
    img2.save(OUT / "lab3_similarity.png")


if __name__ == "__main__":
    main()