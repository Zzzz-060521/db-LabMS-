"""向量化（Embedding）模块。

默认实现是**离线可用**的确定性哈希向量（hashing trick）：
把中文单字 + 二元词 + 英文单词映射到固定维度，符号哈希避免碰撞抵消，
再做 L2 归一化，于是"余弦相似度"就是点积。

它属于"词袋近似"，不是真正的语义模型，但对课设演示足够，
而且**不依赖任何模型下载 / GPU / 外网**，答辩现场不会翻车。

要换成真语义模型，只需实现同样接口（dim / embed / embed_batch）后
在 get_embedder() 里替换，其余代码零改动：
    - pyseekdb.DefaultEmbeddingFunction()      （会联网下模型）
    - pyseekdb 的 MNN embedding function       （离线，需 mnn 包）
    - OpenAI / Ollama embedding                （走 HTTP）
"""
from __future__ import annotations

import hashlib
import math
import os
import re

DIM = int(os.environ.get("LIB_EMBED_DIM", "1024"))

_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9_+#.\-]*")
# 高频虚词不携带语义，留着只会稀释向量。
# 注意：这里必须"单字集合 + 词表"两段拼，不能只写 ".split()" ——
# 中文串里没有空格，split() 会返回整串一个元素，等于完全没过滤（踩过）。
_STOP = set("的了和与及或在是为对从把被之其这那有也就都很而并不我你他她它们么什怎")
_STOP |= set(
    "我们 你们 他们 可以 一个 一种 一些 以及 通过 基于 想要 了解 知道 推荐 关于 "
    "什么 这个 那个 如果 因为 所以 但是 或者 还有 并且 不是 没有 能够 需要 应该".split()
)

# 领域同义词扩展：仅作用于查询，用来补足哈希向量"字面匹配"的短板。
# 写进报告时应说明：这是语义召回的同义词增强，不是模型能力。
THESAURUS = {
    "科幻": ["未来", "太空", "机器人", "赛博", "星际", "人工智能", "废土"],
    "人工智能": ["AI", "机器学习", "深度学习", "神经网络", "大模型", "智能"],
    "机器学习": ["统计学习", "神经网络", "算法", "模型训练", "人工智能"],
    "历史": ["朝代", "古代", "明朝", "清朝", "战争", "帝国"],
    "文学": ["小说", "散文", "叙事", "人物", "故事"],
    "科普": ["物理", "宇宙", "时间", "量子", "演化", "自然"],
    "经济": ["市场", "货币", "贸易", "金融", "增长"],
    "编程": ["代码", "程序", "开发", "语言", "工程"],
    "数据库": ["SQL", "事务", "索引", "查询", "存储"],
    "心理": ["认知", "情绪", "行为", "思维"],
}


def _normalize(text: str) -> str:
    return (text or "").lower().strip()


def _tokens(text: str) -> list[str]:
    """中文：单字 + 相邻二元；英文/数字：整词。"""
    t = _normalize(text)
    out: list[str] = [w for w in _WORD.findall(t) if len(w) > 1]
    chars = _CJK.findall(t)
    out.extend(chars)
    out.extend("".join(pair) for pair in zip(chars, chars[1:]))
    return [tok for tok in out if tok and tok not in _STOP]


def _bucket(token: str) -> tuple[int, float]:
    h = hashlib.md5(token.encode("utf-8")).digest()
    idx = int.from_bytes(h[:4], "little") % DIM
    sign = 1.0 if h[4] & 1 else -1.0
    return idx, sign


def embed(text: str) -> list[float]:
    vec = [0.0] * DIM
    tokens = _tokens(text)
    if not tokens:
        return vec
    tf: dict[str, int] = {}
    for tok in tokens:
        tf[tok] = tf.get(tok, 0) + 1
    for tok, n in tf.items():
        idx, sign = _bucket(tok)
        vec[idx] += sign * (1.0 + math.log(n))
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


def expand_query(query: str) -> str:
    """把命中的同义词并入查询串（同义词权重靠重复一次体现）。"""
    extra: list[str] = []
    q = _normalize(query)
    for key, synonyms in THESAURUS.items():
        if key.lower() in q:
            extra.extend(synonyms)
    return query + " " + " ".join(extra) if extra else query


class HashEmbedder:
    """默认离线向量器。"""

    dim = DIM
    name = "hash"

    def embed(self, text: str) -> list[float]:
        return embed(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        # 查询侧做同义词扩展，文档侧不做
        return embed(expand_query(text))


def get_embedder():
    """返回向量器。设置环境变量 LIB_EMBEDDING=mnn/openai 可扩展接入。"""
    provider = os.environ.get("LIB_EMBEDDING", "hash").lower()
    if provider != "hash":
        raise ValueError(
            f"未实现 {provider!r} 向量器；请按 embeddings.get_embedder() 的注释接入模型。"
        )
    return HashEmbedder()


def to_bytes(vec: list[float]) -> bytes:
    import array

    return array.array("f", vec).tobytes()


def from_bytes(blob: bytes) -> list[float]:
    import array

    a = array.array("f")
    a.frombytes(blob)
    return a.tolist()