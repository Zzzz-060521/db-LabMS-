"""生成报告用的示意图（ER 图 + 检索流程图）。

输出：docs/figures/er.png、docs/figures/flow.png
依赖：Pillow（DSH 自带运行时已含）
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).resolve().parent
OUT = BASE / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"

INK = (30, 41, 59)
SUB = (51, 65, 85)
LINE = (100, 116, 139)
HEAD = (219, 234, 254)
HEAD2 = (254, 226, 226)
HEAD_OK = (220, 252, 231)
HEAD_WARN = (254, 243, 199)
WHITE = (255, 255, 255)


def font(size: int, bold: bool = False):
    path = FONT_B if bold and pathlib.Path(FONT_B).exists() else FONT
    return ImageFont.truetype(path, size)


class Canvas:
    def __init__(self, w: int, h: int, bg=WHITE):
        self.img = Image.new("RGB", (w, h), bg)
        self.d = ImageDraw.Draw(self.img)

    def entity(self, x, y, w, title, fields, header=HEAD):
        h = 44 + 22 * len(fields) + 12
        self.d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=WHITE, outline=LINE, width=2)
        self.d.rounded_rectangle([x, y, x + w, y + 34], radius=10, fill=header, outline=LINE, width=2)
        self.d.rectangle([x, y + 24, x + w, y + 34], fill=header)
        self.d.text((x + 12, y + 6), title, font=font(17, True), fill=INK)
        for i, f in enumerate(fields):
            self.d.text((x + 14, y + 42 + i * 22), f, font=font(14), fill=SUB)
        return h

    def chip(self, x, y, w, text, header=HEAD_OK, h=54):
        self.d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=header, outline=LINE, width=2)
        self.d.text((x + 16, y + 16), text, font=font(15, True), fill=INK)

    def step(self, x, y, w, title, sub):
        h = 86
        self.d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=WHITE, outline=LINE, width=2)
        self.d.text((x + 14, y + 12), title, font=font(16, True), fill=INK)
        self.d.text((x + 14, y + 44), sub, font=font(14), fill=SUB)

    def arrow(self, pts, label=None, lpos=None):
        for a, b in zip(pts, pts[1:]):
            self.d.line([a, b], fill=LINE, width=2)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        if abs(x2 - x1) >= abs(y2 - y1):
            s = 1 if x2 > x1 else -1
            head = [(x2, y2), (x2 - 11 * s, y2 - 5), (x2 - 11 * s, y2 + 5)]
        else:
            s = 1 if y2 > y1 else -1
            head = [(x2, y2), (x2 - 5, y2 - 11 * s), (x2 + 5, y2 - 11 * s)]
        self.d.polygon(head, fill=LINE)
        if label and lpos:
            self.d.text(lpos, label, font=font(13), fill=(120, 53, 15))

    def save(self, name: str):
        self.img.save(OUT / name, "PNG")
        print("figure:", OUT / name)


# ---------------------------------------------------------------- ER 图
def er_diagram() -> None:
    c = Canvas(1160, 900)

    c.entity(40, 60, 210, "category 类别", ["id  PK", "name  UK", "code"])
    c.entity(340, 60, 280, "book 图书",
             ["id  PK", "isbn  UK", "title", "category_id  FK", "price",
              "total_copies", "avail_copies"])
    c.entity(740, 60, 280, "book_vec 向量索引",
             ["book_id  PK,FK", "dim", "vec  BLOB", "text_src"])

    c.entity(40, 410, 210, "author 作者", ["id  PK", "name  UK", "country"])
    c.entity(340, 410, 280, "book_author 图书-作者",
             ["book_id  PK,FK", "author_id  PK,FK", "seq 署名顺序"])
    c.entity(740, 400, 280, "reader 读者",
             ["id  PK", "card_no  UK", "role  管理员/读者",
              "status  正常/冻结", "max_borrow"])

    c.entity(340, 640, 310, "borrow 借阅记录",
             ["id  PK", "reader_id  FK", "book_id  FK", "borrow_date / due_date",
              "return_date", "status  在借/已还/丢失", "fine 罚金"], header=HEAD2)

    # 关系连线
    c.arrow([(250, 112), (340, 112)], "1 : N", (272, 84))
    c.arrow([(620, 112), (740, 112)], "1 : 1", (652, 84))
    c.arrow([(480, 268), (480, 410)], "1 : N", (492, 328))
    c.arrow([(250, 462), (340, 462)], "1 : N", (272, 434))
    # book → borrow：左侧绕行
    c.arrow([(340, 210), (294, 210), (294, 730), (340, 730)], "1 : N", (244, 640))
    # reader → borrow：右侧绕行
    c.arrow([(880, 530), (880, 775), (650, 775)], "1 : N", (708, 746))

    c.d.text((40, 872),
             "图例：PK 主键    FK 外键    UK 唯一约束        1 : N 一对多        1 : 1 一对一",
             font=font(13), fill=LINE)
    c.save("er.png")


# ---------------------------------------------------------------- 检索流程图
def flow_diagram() -> None:
    c = Canvas(1180, 520, bg=(250, 250, 252))
    y = 60
    steps = [
        (40, "用户输入", "自然语言查询"),
        (270, "向量化", "分词 + 哈希 → 1024 维"),
        (500, "向量近邻", "top-N 候选"),
        (730, "回表 JOIN", "book / category"),
        (960, "结构化过滤", "类别 / 可借 → top-K"),
    ]
    for x, title, sub in steps:
        c.step(x, y, 190, title, sub)
    for x in (40, 270, 500, 730):
        c.arrow([(x + 190, y + 43), (x + 228, y + 43)])

    c.chip(430, 300, 300, "① SeekDB 嵌入式索引（优先）", HEAD_OK)
    c.chip(800, 300, 320, "② SQLite book_vec 余弦（自动降级）", HEAD_WARN)

    # ① 直接向上汇入「向量近邻」
    c.arrow([(580, 300), (580, 148)])
    # ② 绕到右侧再向上，避免与 ① 重叠
    c.arrow([(960, 300), (960, 246), (640, 246), (640, 148)])

    c.d.text((40, 420),
             "说明：① 不可用（未安装 pylibseekdb / 引擎启动失败）时自动切到 ②；两条通道的距离度量一致，",
             font=font(13), fill=INK)
    c.d.text((40, 444),
             "实测同一份数据下 Top-5 结果完全相同。业务数据始终在关系库，向量只是索引，检索结果一律回表取库存。",
             font=font(13), fill=INK)
    c.save("flow.png")


if __name__ == "__main__":
    er_diagram()
    flow_diagram()