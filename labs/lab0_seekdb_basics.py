"""阶段一 · 实验 0：SeekDB 环境配置与向量入门

目标（对照任务书）：完成环境配置，了解 SeekDB 基本用法，完成数据增删改查与简单向量检索。

设计说明
--------
1. 全程使用 pyseekdb 的**嵌入式**模式：不依赖任何数据库服务，一条命令就能复现。
2. 向量由本项目的 embeddings.py 现场算（哈希向量），因此**不需要下载任何模型**，
   离线环境也能跑完整个实验。
3. 每一步都记录到 out/lab0_result.json，报告直接读它，避免"报告与代码各说各话"。
4. 最后额外复现两个初学者必踩的坑（异步索引、默认 embedding 函数），用于教学。

运行：
    .venv\\Scripts\\python.exe labs\\lab0_seekdb_basics.py
"""
from __future__ import annotations

import json
import pathlib
import platform
import shutil
import sys
import time
import traceback

BASE = pathlib.Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(ROOT))

import embeddings as E  # noqa: E402

OUT = BASE / "out"
STORE = OUT / "lab0_store"
OUT.mkdir(parents=True, exist_ok=True)

RESULT: dict = {"env": {}, "steps": [], "search": {}, "pitfalls": [], "summary": {}}
T0 = time.time()


def step(no: int, name: str, detail: str, ok: bool = True) -> None:
    RESULT["steps"].append({"no": no, "name": name, "detail": detail, "ok": ok})
    flag = "OK  " if ok else "FAIL"
    print(f"  [{flag}] {no}. {name}：{detail}")


def title(text: str) -> None:
    print("\n" + "=" * 66)
    print(text)
    print("=" * 66)


# ---------------------------------------------------------------- 0 环境自检
def check_env() -> bool:
    title("步骤 0  环境自检")

    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
    }
    try:
        import pyseekdb
        info["pyseekdb"] = getattr(pyseekdb, "__version__", "unknown")
    except ImportError:
        info["pyseekdb"] = None
    try:
        import pylibseekdb  # noqa: F401
        info["pylibseekdb"] = "installed"
    except ImportError:
        info["pylibseekdb"] = None
    info["embedding_dim"] = E.DIM
    RESULT["env"] = info

    print(f"  Python      : {info['python']}")
    print(f"  平台        : {info['platform']} ({info['machine']})")
    print(f"  pyseekdb    : {info['pyseekdb']}")
    print(f"  pylibseekdb : {info['pylibseekdb'] or '未安装（将无法使用嵌入式引擎）'}")
    print(f"  向量维度    : {info['embedding_dim']}（哈希向量，无需模型）")

    step(0, "环境自检",
         f"Python {info['python']}，pyseekdb {info['pyseekdb']}，"
         f"pylibseekdb {'已安装' if info['pylibseekdb'] else '缺失'}")
    return info["pyseekdb"] is not None and info["pylibseekdb"] is not None


# ---------------------------------------------------------------- 主实验
def run() -> None:
    title("实验 0：SeekDB 环境配置与向量入门")
    print(f"  时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")

    ready = check_env()
    if not ready:
        print("\n  [中断] 缺少 pyseekdb 或 pylibseekdb，无法继续。")
        print("        安装： pip install pyseekdb pylibseekdb")
        RESULT["summary"] = {"ok": False, "reason": "缺少 pyseekdb / pylibseekdb"}
        (OUT / "lab0_result.json").write_text(
            json.dumps(RESULT, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.exit(1)

    import pyseekdb
    from pyseekdb import HNSWConfiguration

    # ---- 1 建库连接
    shutil.rmtree(STORE, ignore_errors=True)
    t = time.time()
    client = pyseekdb.Client(path=str(STORE))
    cost = time.time() - t
    step(1, "创建嵌入式实例", f"数据目录 out/lab0_store，耗时 {cost:.1f}s")

    # ---- 2 建集合
    cfg = HNSWConfiguration(dimension=E.DIM, distance="cosine", sync_mode="immediate")
    try:
        col = client.create_collection(name="docs", configuration=cfg,
                                       embedding_function=None)
    except Exception:
        col = client.get_collection(name="docs", embedding_function=None)
    step(2, "创建集合", f'docs（维度 {E.DIM}，距离 cosine，sync_mode=immediate）')

    # ---- 3 增
    docs = [
        ("d1", "人工智能正在改变城市治理的方式"),
        ("d2", "深度学习需要大量标注数据和算力"),
        ("d3", "明朝万历年间的政治制度与官僚体系"),
        ("d4", "深海热液附近存在极端环境下的生命"),
        ("d5", "机器学习模型在上线前需要评估泛化能力"),
    ]
    vecs = [E.embed(text) for _, text in docs]
    col.add(ids=[i for i, _ in docs], embeddings=vecs,
            documents=[t for _, t in docs],
            metadatas=[{"topic": "ai" if i in ("d1", "d2", "d5") else
                        "history" if i == "d3" else "science"} for i, _ in docs])
    n = col.count()
    step(3, "增（写入 5 条）", f"add() 完成，count() = {n}")

    # ---- 4 查
    got = col.get(ids=["d1", "d3"])
    step(4, "查（按 id 取）", f"取回 {len(got.get('ids', []))} 条：{got.get('documents')}")

    # ---- 5 改
    new_vec = E.embed("人工智能与机器人共同参与城市治理")
    col.upsert(ids=["d1"], embeddings=[new_vec],
               documents=["人工智能与机器人共同参与城市治理"],
               metadatas=[{"topic": "ai"}])
    after = col.get(ids=["d1"])
    step(5, "改（upsert 覆盖 d1）", f"d1 文本已更新为：{after.get('documents')}")

    # ---- 6 删
    col.delete(ids=["d4"])
    n2 = col.count()
    step(6, "删（删除 d4）", f"count() 由 {n} 变为 {n2}" + ("，符合预期" if n2 == n - 1 else "，异常"))

    # ---- 7 简单向量检索
    query = "人工智能如何参与城市治理？"
    qv = E.embed(query)
    res = col.query(query_embeddings=[qv], n_results=3,
                    include=["documents", "distances"])
    ids = (res.get("ids") or [[]])[0]
    dist = (res.get("distances") or [[]])[0]
    texts = (res.get("documents") or [[]])[0]
    hits = [{"id": i, "text": t, "distance": round(float(d), 4),
             "similarity": round(1 - float(d), 4)}
            for i, t, d in zip(ids, texts, dist)]
    RESULT["search"] = {"query": query, "top": hits}
    print(f"\n  查询：{query}")
    print(f"  {'排名':<4}{'id':<6}{'余弦距离':<10}{'相似度':<9}文本")
    for k, h in enumerate(hits, 1):
        print(f"  {k:<4}{h['id']:<6}{h['distance']:<10}{h['similarity']:<9}{h['text']}")
    step(7, "简单向量检索", f"Top-3 命中 {len(hits)} 条，首条为 {ids[0] if ids else '无'}")

    # ---- 8 两个常见坑
    pitfalls = []

    # 坑 1：不指定 sync_mode，写入后立刻查可能返回空
    try:
        c2 = client.create_collection(
            name="async_demo",
            configuration=HNSWConfiguration(dimension=E.DIM, distance="cosine"),
            embedding_function=None,
        )
        c2.add(ids=["x1"], embeddings=[E.embed("异步索引测试")],
               documents=["异步索引测试"])
        r2 = c2.query(query_embeddings=[E.embed("异步索引测试")], n_results=1)
        empty = not ((r2.get("ids") or [[]])[0])
        pitfalls.append({
            "name": "索引默认异步（sync_mode=async）",
            "symptom": "写入成功但立即查询返回空结果（ids 为 [[]]）" if empty else "本次未复现（引擎版本差异）",
            "reason": "HNSW 索引默认异步同步，写入后索引尚未构建完成",
            "fix": "建集合时指定 sync_mode='immediate'，或查询前调用 refresh_index()",
            "reproduced": empty,
        })
    except Exception as exc:  # noqa: BLE001
        pitfalls.append({"name": "索引默认异步（sync_mode=async）",
                         "symptom": f"复现失败：{type(exc).__name__}: {exc}",
                         "reason": "-", "fix": "-", "reproduced": False})

    # 坑 2：不指定 embedding_function，pyseekdb 会去加载默认模型（依赖 MNN）
    try:
        client.create_collection(name="default_ef_demo",
                                 configuration=HNSWConfiguration(dimension=E.DIM))
        pitfalls.append({
            "name": "默认向量函数（不传 embedding_function）",
            "symptom": "已装 MNN：不报错，但默认模型是 384 维，与自定义维度冲突",
            "reason": "不传 embedding_function 时会加载 DefaultEmbeddingFunction（依赖 MNN，默认 384 维）",
            "fix": "向量自行计算时显式传 embedding_function=None",
            "reproduced": False,
        })
    except Exception as exc:  # noqa: BLE001
        pitfalls.append({
            "name": "默认向量函数（不传 embedding_function）",
            "symptom": f"{type(exc).__name__}: {str(exc)[:120]}",
            "reason": "不传 embedding_function 时会加载 DefaultEmbeddingFunction（依赖 MNN，默认 384 维）",
            "fix": "向量自行计算时显式传 embedding_function=None",
            "reproduced": isinstance(exc, ModuleNotFoundError),
        })

    RESULT["pitfalls"] = pitfalls
    for p in pitfalls:
        mark = "复现" if p["reproduced"] else "未复现"
        print(f"  · [{mark}] {p['name']}：{p['symptom']}")
    step(8, "常见坑复现", f"{sum(1 for p in pitfalls if p['reproduced'])}/2 个坑成功复现")

    # ---- 汇总
    RESULT["summary"] = {
        "ok": True,
        "elapsed": round(time.time() - T0, 1),
        "collections": ["docs", "async_demo", "default_ef_demo"],
        "final_count": n2,
    }
    title(f"实验完成：8 个步骤全部执行，总耗时 {RESULT['summary']['elapsed']}s")
    print(f"  结果已写入：{OUT / 'lab0_result.json'}\n")


if __name__ == "__main__":
    try:
        run()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        RESULT["summary"] = {"ok": False, "reason": traceback.format_exc(limit=2)}
        (OUT / "lab0_result.json").write_text(
            json.dumps(RESULT, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.exit(1)
    (OUT / "lab0_result.json").write_text(
        json.dumps(RESULT, ensure_ascii=False, indent=2), encoding="utf-8")