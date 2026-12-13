# -*- coding: utf-8 -*-
"""把字典里一条多镜头的完整提示词拆成两条，写成提示词文档。

用处
Seedance 插件单次最长 30 秒。一条完整提示词超过 30 秒时，要在镜头边界拆成两条，各提交一次。
这个脚本做拆条：镜头正文原样照抄，只改必须改的几处，再生成一份文档，列明改了哪里，交用户审。

改哪几处
1. 第一句：总时长改成本条的秒数，写明含哪几镜，去掉「长视频模式」。第一句后面的画风描述不动。
2. 片段 B 每一镜的秒数从 0 起算。
3. 片段 B 加一段「开场前已发生的事」。配置里给了才加。
4. 片段 B 里按全片秒数写的句子，换算成本条的秒数。句子在配置里列出。
5. 两条各加一段「参考图」。配置里给了才加。

用法
在工作区根目录运行：
    python3 -I rules/视频制作补充/arcane_split.py <配置文件>

配置文件每个片子一份，TOML 格式，可以写中文注释。例子：docs/双城打斗短片-拆条配置.toml。
路径都从工作区根目录算起。字段：

- dictionary：字典的路径。
- entry：字典里的编号，例 "E2"。脚本按「### E2」这个标题找原稿。
- output：输出文档的路径。文档已存在时，只重写标记行以上的部分。
- cut：片段 A 的最后一镜是第几镜。
- title：文档标题，例 "双城打斗短片"。
- prefix：批次前缀，例 "H"。两个小节的编号是 H.1、H.2。
- version：两条提示词的版本号，例 "v1"。不填是 "v1"。
- state_b：片段 B 开场就带着的状态，一段文字。可以不填。
- reference：「参考图」一段。可以不填。
- [[fix]]：片段 B 里一句要换算秒数的话。可以有多条，也可以没有。每条三个字段：
  - old：原稿里的那几个字，在片段 B 里必须恰好出现一次。
  - new：换成的写法，用 {} 占位换算后的秒数。
  - at：old 里写的秒数。

限制
- 只切成两条。
- 原稿要是字典 E 类范例那种骨架：有一行以「总时长」开头的开头句；有「【全局固定设定」「【分镜时间轴」
  「【全局收束」三个开头；镜头行写成「镜 N [a-b秒]」。别的骨架拆不了，脚本会报错。
- 不对就停下报错，不写文件。报错的情况：配置文件缺字段或格式不对；编号找不到；切点不在镜头里，或切在
  最后一镜；镜头编号不连续；镜头的时间码不首尾相接；old 找不到或出现多次；换算后的秒数是负数；
  输出文档已存在，里面没有标记行。
"""
import re
import sys
import tomllib

MARK = "<!-- 这一行下面是手写段落，arcane_split.py 重跑时不改 -->"
SHOT = re.compile(r"镜 (\d+) \[(\d+)-(\d+)秒\]")
REQUIRED = ("dictionary", "entry", "output", "cut", "title", "prefix")
TAIL_A = "，是全片的上半段"
TAIL_B = "，是全片的下半段，秒数已换算成本条内的秒数"


def fail(msg):
    sys.exit("arcane_split.py：" + msg)


def once(text, old, new):
    """把 text 里的 old 换成 new。old 必须恰好出现一次。"""
    n = text.count(old)
    if n != 1:
        fail("片段 B 里「%s」出现了 %d 次，应当恰好 1 次。" % (old, n))
    return text.replace(old, new)


def read_lines(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().split("\n")
    except FileNotFoundError:
        fail("找不到文件：%s" % path)


def load_config(path):
    """读配置文件，查必需的字段和 fix 的写法。"""
    try:
        with open(path, "rb") as fh:
            cfg = tomllib.load(fh)
    except FileNotFoundError:
        fail("找不到配置文件：%s" % path)
    except tomllib.TOMLDecodeError as e:
        fail("配置文件格式不对：%s" % e)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        fail("配置文件里缺这几项：%s" % "、".join(missing))
    if not isinstance(cfg["cut"], int):
        fail("配置里的 cut 应当是整数：片段 A 的最后一镜是第几镜。")
    fixes = cfg.get("fix", [])
    if not isinstance(fixes, list):
        fail("配置里的 fix 要写成 [[fix]]，一句一组。")
    for fix in fixes:
        ok = isinstance(fix, dict) and isinstance(fix.get("old"), str) and fix["old"] \
            and isinstance(fix.get("new"), str) and "{}" in fix["new"] \
            and isinstance(fix.get("at"), int)
        if not ok:
            fail("配置里有一条 fix 写得不对。每条要有 old、new、at：old 是原稿里的句子，"
                 "new 里用 {} 占位换算后的秒数，at 是 old 里写的秒数。这一条是：%r" % (fix,))
    return cfg


def find_source(lines, entry):
    """按编号找词条，把原稿拆成开头句、三段正文和镜头表。"""
    heads = [i for i, l in enumerate(lines) if re.match(r"### %s\b" % re.escape(entry), l)]
    if len(heads) != 1:
        fail("字典里「### %s」这个标题有 %d 个，应当恰好 1 个。" % (entry, len(heads)))
    start = heads[0]
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith(("### ", "## ", "---"))), len(lines))
    name = lines[start][4:].strip()[len(entry):].strip()
    first = next((i for i in range(start + 1, end) if lines[i].startswith("总时长")), None)
    if first is None:
        fail("词条「%s」里找不到以「总时长」开头的一行。这个脚本只拆 E 类范例那种骨架。" % entry)
    body = lines[first:end]
    while body and not body[-1].strip():
        body.pop()

    def one(prefix):
        hit = [i for i, l in enumerate(body) if l.startswith(prefix)]
        if len(hit) != 1:
            fail("原稿里以「%s」开头的行有 %d 行，应当恰好 1 行。" % (prefix, len(hit)))
        return hit[0]

    i_glob, i_tl, i_close = one("【全局固定设定"), one("【分镜时间轴"), one("【全局收束")
    i_shot = next((i for i in range(i_tl, i_close) if SHOT.match(body[i])), None)
    if i_shot is None:
        fail("原稿的「分镜时间轴」里找不到镜头行。镜头行写成「镜 N [a-b秒]」。")
    if not i_glob < i_tl < i_shot < i_close:
        fail("原稿的顺序不对。应当先是「全局固定设定」，再是「分镜时间轴」，最后是「全局收束」。")

    shots, n = {}, None
    for l in body[i_shot:i_close]:
        m = SHOT.match(l)
        if m:
            n = int(m.group(1))
            if n in shots:
                fail("镜 %d 出现了两次。" % n)
            shots[n] = {"span": (int(m.group(2)), int(m.group(3))), "lines": []}
        if l.strip():
            shots[n]["lines"].append(l)
    nums = sorted(shots)
    if nums != list(range(nums[0], nums[0] + len(nums))):
        fail("镜头编号不连续：%s。" % "、".join("镜 %d" % k for k in nums))
    for a, b in zip(nums, nums[1:]):
        if shots[a]["span"][1] != shots[b]["span"][0]:
            fail("镜 %d 的结束秒同镜 %d 的开始秒接不上。" % (a, b))
    for k in nums:
        if shots[k]["span"][0] >= shots[k]["span"][1]:
            fail("镜 %d 的时间码不对，开始秒不小于结束秒。" % k)
    return {"name": name, "header": body[0], "glob": body[i_glob:i_tl], "tl_head": body[i_tl:i_shot],
            "closing": body[i_close:], "shots": shots}


def lead(header, dur, first, last, tail):
    """改开头句：只改第一个句号之前那一句，后面的画风描述不动。"""
    m = re.match(r"总时长 \d+ 秒[^。]*。", header)
    if not m:
        fail("原稿的开头句不对。应当以「总时长 N 秒」起、以「。」止。现在是：%s" % header)
    head = re.sub(r"^总时长 \d+ 秒", "本条 %d 秒" % dur, m.group())
    head = head.replace("，长视频模式", "")
    if "长视频模式" in head:
        fail("开头句里的「长视频模式」删不掉，它前面不是「，」。现在是：%s" % head)
    return head.rstrip("。") + "，含镜 %d 到镜 %d" % (first, last) + tail + "。" + header[m.end():]


def clip(src, first, last, tail, reference, state, fixes):
    """切出一条：从镜 first 到镜 last。返回 (秒数, 提示词)。"""
    shots = src["shots"]
    off = shots[first]["span"][0]
    dur = shots[last]["span"][1] - off
    out = [lead(src["header"], dur, first, last, tail), ""] + src["glob"]
    if reference:
        out += [reference, ""]
    if state:
        out += [state, ""]
    out += src["tl_head"]
    for n in range(first, last + 1):
        a, b = shots[n]["span"]
        head = shots[n]["lines"][0]
        out += ["镜 %d [%d-%d秒]" % (n, a - off, b - off) + head[SHOT.match(head).end():]]
        out += shots[n]["lines"][1:]
        out.append("")
    out += src["closing"]
    text = "\n".join(out)
    for fix in fixes:
        sec = fix["at"] - off
        if sec < 0:
            fail("「%s」写的是第 %d 秒，在本条开始之前，换算不出本条的秒数。" % (fix["old"], fix["at"]))
        text = once(text, fix["old"], fix["new"].replace("{}", str(sec), 1))
    return dur, text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        fail("用法：python3 -I rules/视频制作补充/arcane_split.py <配置文件>")
    cfg = load_config(sys.argv[1])
    src = find_source(read_lines(cfg["dictionary"]), cfg["entry"])
    shots = src["shots"]
    first, last, cut = min(shots), max(shots), cfg["cut"]
    if cut not in shots or cut == last:
        fail("切点 %s 不对。cut 是片段 A 的最后一镜的编号，范围是镜 %d 到镜 %d。" % (cfg["cut"], first, last - 1))
    reference, state, fixes = cfg.get("reference", ""), cfg.get("state_b", ""), cfg.get("fix", [])
    off_b = shots[cut + 1]["span"][0]
    dur_a, text_a = clip(src, first, cut, TAIL_A, reference, "", [])
    dur_b, text_b = clip(src, cut + 1, last, TAIL_B, reference, state, fixes)

    opening = re.match(r"总时长 \d+ 秒[^。]*。", src["header"]).group()
    rows = [("两条的第一句", opening, "写本条多少秒、含哪几镜", "插件没有长视频模式，单次最长 30 秒"),
            ("片段 B 每一镜的秒数", "从 %d 秒起算" % off_b, "从 0 秒起算", "片段 B 单独生成，按本条内的秒数写")]
    if state:
        rows.append(("片段 B 新增「开场前已发生的事」", "没有", "写明前面已经出现的伤痕、损坏、断口",
                     "这些事发生在片段 A，片段 B 要开场就带着"))
    for fix in fixes:
        rows.append(("片段 B 里的一句", fix["old"], fix["new"].replace("{}", str(fix["at"] - off_b), 1),
                     "秒数换算"))
    if reference:
        rows.append(("两条新增「参考图」一段", "没有", "写明每张图是谁，人物照图",
                     "参考图要挂给 Seedance，得说清哪张图是谁"))

    def cell(s):
        return str(s).replace("|", "\\|")

    total = shots[last]["span"][1] - shots[first]["span"][0]
    prefix, version = cfg["prefix"], cfg.get("version", "v1")
    doc = "\n".join(
        ["# %s 提示词" % cfg["title"], "",
         "来源：`%s`「%s」一节，下称原稿。全片 %d 秒，%d 镜。Seedance 单次最长 30 秒，所以拆成两条出，"
         "出完拼成 %d 秒。批次前缀 %s。" % (cfg["dictionary"], src["name"], total, len(shots), total, prefix), "",
         "## 改动清单", "",
         "每一镜的正文照抄原稿，由脚本 `arcane_split.py` 从原稿切出来。改动只有下表几处：", "",
         "| 位置 | 原稿 | 改成 | 原因 |", "|---|---|---|---|"]
        + ["| %s | %s | %s | %s |" % tuple(cell(c) for c in row) for row in rows]
        + ["",
           "## %s.1 片段 A（镜 %d–%d，%d 秒）%s" % (prefix, first, cut, dur_a, version),
           "", "```text", text_a, "```", "",
           "## %s.2 片段 B（镜 %d–%d，%d 秒）%s" % (prefix, cut + 1, last, dur_b, version),
           "", "```text", text_b, "```", ""])

    output = cfg["output"]
    try:
        with open(output, encoding="utf-8") as fh:
            old = fh.read()
    except FileNotFoundError:
        old = ""
    if old and MARK not in old:
        fail("输出文档已存在，里面没有标记行，不覆盖：%s" % output)
    tail = old[old.index(MARK):] if old else MARK + "\n"
    with open(output, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(doc + "\n" + tail)
    print("片段 A：镜 %d 到镜 %d，%d 秒，%d 个字符。" % (first, cut, dur_a, len(text_a)))
    print("片段 B：镜 %d 到镜 %d，%d 秒，%d 个字符。" % (cut + 1, last, dur_b, len(text_b)))
    print("已写入：%s" % output)


sys.exit(main())
