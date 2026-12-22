"""单独验证 SeekDB 嵌入式在本机是否可用（不依赖本项目其余代码）。

    python check_seekdb.py

通过后页面顶部会显示「向量检索后端：seekdb」。

Windows 上如果直接 pip install pyseekdb 会在 Client(path=...) 处报
「嵌入式不可用」——因为 pyseekdb 的依赖声明把 Windows 排除了，需要手动：

    pip install pyseekdb
    pip install pylibseekdb
"""
from __future__ import annotations

import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, "seekdb_check_store")


def main() -> int:
    print("=" * 58)
    print("SeekDB 嵌入式自检")
    print("=" * 58)

    try:
        import pyseekdb
    except ImportError as exc:
        print(f"[1/4] 导入 pyseekdb 失败：{exc}")
        print("      → pip install pyseekdb")
        return 1
    print(f"[1/4] pyseekdb {getattr(pyseekdb, '__version__', '?')} 导入成功")

    try:
        import pylibseekdb  # noqa: F401
        print("[2/4] pylibseekdb 已安装（嵌入式引擎可用）")
    except ImportError:
        print("[2/4] 缺少 pylibseekdb —— 这正是 Windows 上最常见的坑")
        print("      → pip install pylibseekdb")
        print("      → 若 pip 说没有匹配版本，确认 Python 是 3.11/3.12/3.13 的 64 位版本")
        return 1

    shutil.rmtree(STORE, ignore_errors=True)
    t0 = time.time()
    print("[3/4] 正在启动嵌入式引擎（首次初始化 1–3 分钟，别 Ctrl-C）…")
    try:
        from pyseekdb import HNSWConfiguration

        client = pyseekdb.Client(path=STORE)
        # embedding_function=None：向量显式传入，不触发 pyseekdb 的默认模型（会拉起 MNN）
        # sync_mode="immediate"：默认 async，写完立即查询会返回空
        cfg = HNSWConfiguration(dimension=3, distance="cosine", sync_mode="immediate")
        col = client.create_collection(
            name="selftest", configuration=cfg, embedding_function=None
        )
        col.upsert(
            ids=["1", "2", "3"],
            embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.9, 0.1, 0.0]],
            documents=["人工智能与未来社会", "深海生物图鉴", "机器学习入门"],
            metadatas=[{"k": "ai"}, {"k": "bio"}, {"k": "ai"}],
        )
        print(f"      建集合 + 写 3 条向量：{time.time() - t0:.1f}s")
    except Exception as exc:  # noqa: BLE001
        print(f"      启动/写入失败：{type(exc).__name__}: {exc}")
        print("      常见原因：pylibseekdb 与 Python 版本不匹配；磁盘空间不足；")
        print("                端口/进程残留（删掉 seekdb_check_store 目录重试）")
        return 1

    try:
        res = col.query(query_embeddings=[[1.0, 0.05, 0.0]], n_results=2,
                        include=["documents", "distances"])
        docs = (res.get("documents") or [[]])[0]
        ids = (res.get("ids") or [[]])[0]
        print(f"[4/4] 查询成功，Top2 ids={ids} docs={docs}")
        ok = bool(ids) and ids[0] in ("1", "3")
        print("\n结果：" + ("✅ SeekDB 可用，页面顶部会显示后端 seekdb" if ok
                           else "⚠️ 能连通但检索结果异常，请检查向量维度与距离度量"))
        return 0 if ok else 2
    except Exception as exc:  # noqa: BLE001
        print(f"[4/4] 查询失败：{type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())