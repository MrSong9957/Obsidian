#!/usr/bin/env python3
"""check_docs.py — AGENTS.md 与 rules/ 的硬指标门禁。

机制承接以下文字条款（映射见 out/context-audit/01-盘点清单.md）：
- AGENTS.md §4 禁空词与模糊指代（进行/相关/其中/其）→ 禁词检查
- AGENTS.md §4 句长上限（单句 <=50 字、<=2 分句）→ 句长/分句检查
- AGENTS.md §1 硬指标门禁「断链」→ 断链检查
- rules/经验沉淀.md 分级表（坑点超过 10 条拆入 rules/）→ 条数检查

范围：源文件 = AGENTS.md + rules/*.md。skills 不在范围（用户指定）。
豁免：YAML frontmatter、代码围栏、「坏：」「好：」示例块（含缩进续行）、写作规范自身的禁词枚举行、
      括号内的逗号（不算分句边界）、列表/表格前缀符号（不计字数）、
      [[wikilink]]（Obsidian 约定）、http(s) 外链、@scope 包名、结尾带 / 的泛指目录、
      含「日期-」或「任务关键词」的命名模板占位、无扩展名且不存在的引用（泛指目录或外部仓库名）。

用法：python rules/scripts/check_docs.py
输出：违规清单（文件:行）；有违规时退出码 1，否则 0。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SOURCES = [ROOT / "AGENTS.md"] + sorted((ROOT / "rules").glob("*.md"))

FENCE = re.compile(r"^\s*(```|~~~)")
FRONT = re.compile(r"^---\s*$")
EXAMPLE_MARK = re.compile(r"^(\s*)[-*>]*\s*(?:坏|好)：")
BANNED_ENUM = "禁空词与模糊指代"
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
TICK = re.compile(r"`([^`]+)`")
WIKI = re.compile(r"\[\[[^\]]*\]\]")
URL = re.compile(r"https?://")
EXTS = (".md", ".py", ".json", ".txt", ".png", ".jpg", ".jpeg", ".mp4", ".yaml", ".yml", ".toml")
SENT_SPLIT = re.compile(r"[。！？!?]")
CLAUSE_SPLIT = re.compile(r"[，；,;]")
ASCII_TOK = re.compile(r"[A-Za-z0-9_@#\-./\\]+")
CJK = re.compile(r"[\u4e00-\u9fff]")

findings: list[str] = []


def flag(kind: str, src: Path, line: int, detail: str) -> None:
    findings.append(f"[{kind}] {src.relative_to(ROOT).as_posix()}:{line} {detail}")


def visible_lines(text: str):
    """剔除 frontmatter 与代码围栏，标记示例豁免，返回 [(行号, 行文本, 是否豁免)]。"""
    lines = text.splitlines()
    start = 0
    if lines and FRONT.match(lines[0]):
        start = 1
        while start < len(lines) and not FRONT.match(lines[start]):
            start += 1
        start += 1
    out, in_fence = [], False
    for idx in range(start, len(lines)):
        s = lines[idx]
        if FENCE.match(s):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out.append([idx + 1, s, False])
    mark_indent = None
    for row in out:
        s = row[1]
        if mark_indent is not None:
            indent = len(s) - len(s.lstrip())
            if s.strip() and indent > mark_indent:
                row[2] = True
                continue
            mark_indent = None
        m = EXAMPLE_MARK.match(s)
        if m:
            row[2] = True
            mark_indent = len(m.group(1).expandtabs(4))
    return [(r[0], r[1], r[2]) for r in out]


def exact_case(p: Path) -> bool:
    parts = p.resolve().parts
    node = Path(parts[0])
    for name in parts[1:]:
        try:
            entries = {e.name for e in node.iterdir()}
        except OSError:
            return True
        if name not in entries:
            return False
        node = node / name
    return True


def resolve(src: Path, ref: str):
    r = ref.replace("\\", "/").strip()
    if URL.search(r) or r.endswith("/") or r.startswith("@"):
        return "skip", None
    if "日期-" in r or "任务关键词" in r:
        return "skip", None
    has_ext = r.lower().endswith(EXTS)
    for base in (src.parent, ROOT):
        cand = base / r
        if cand.exists():
            if cand.is_file() and not exact_case(cand):
                return "case", cand
            return "ok", cand
    if not has_ext:
        return "skip", None
    hits = [p for p in ROOT.rglob(Path(r).name) if ".git" not in p.parts and ".audit" not in p.parts]
    if hits:
        return "elsewhere", hits[0]
    return "missing", None


def check_links(src: Path, text: str) -> None:
    for n, s, skip in visible_lines(text):
        if skip:
            continue
        s2 = WIKI.sub("", s)
        refs = [m.group(1) for m in MD_LINK.finditer(s2)]
        refs += [m.group(1) for m in TICK.finditer(s2)]
        for ref in refs:
            kind, hit = resolve(src, ref)
            if kind == "missing":
                flag("断链", src, n, f"`{ref}` 目标不存在")
            elif kind == "case":
                flag("大小写", src, n, f"`{ref}` 实际为 `{hit.name}`（Windows 能打开，大小写敏感环境断链）")
            elif kind == "elsewhere":
                flag("路径错", src, n, f"`{ref}` 不在此相对位置，文件在 {hit.relative_to(ROOT).as_posix()}")


def text_len(s: str) -> int:
    return len(ASCII_TOK.findall(s)) + len(CJK.findall(s))


def banned_hits(s: str):
    hits = []
    for m in re.finditer(r"进行|相关|其", s):
        t = m.group(0)
        if t == "其":
            nxt = s[m.end() : m.end() + 1]
            prv = s[m.start() - 1 : m.start()]
            if nxt in "他余实间次" or prv in "尤与":
                continue
        hits.append(t)
    return hits


PREFIX = re.compile(r"^\s*(?:[-*>|]+|\d+[.、)]?)\s*")


def strip_prefix(s: str) -> str:
    return PREFIX.sub("", s, count=1)


def split_units(sent: str):
    """按句外逗号/分号切分句；括号内的逗号不算分句边界。"""
    units, buf, depth = [], [], 0
    for ch in sent:
        if ch in "（(":
            depth += 1
        elif ch in "）)":
            depth = max(depth - 1, 0)
        if depth == 0 and ch in "，；,;":
            if "".join(buf).strip():
                units.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if "".join(buf).strip():
        units.append("".join(buf))
    return units


def check_style(src: Path, text: str) -> None:
    for n, s, skip in visible_lines(text):
        if skip or BANNED_ENUM in s:
            continue
        body = strip_prefix(s)
        for tok in banned_hits(body):
            flag("禁词", src, n, f"「{tok}」")
        for sent in SENT_SPLIT.split(body):
            sent = sent.strip()
            if not sent:
                continue
            units = split_units(sent)
            length = text_len(sent)
            if length > 50:
                flag("句长", src, n, f"{length} 字（>50）：{sent[:28]}…")
            if len(units) > 2:
                flag("分句", src, n, f"{len(units)} 个分句（>2）：{sent[:28]}…")


def check_quota() -> None:
    lines = (ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    in5, items, start = False, 0, 0
    for n, s in enumerate(lines, 1):
        if re.match(r"^##\s*5", s):
            in5, start = True, n
            continue
        if in5 and s.startswith("## "):
            break
        if in5 and re.match(r"^\s*[-*]\s+", s):
            items += 1
    if items > 10:
        flag("坑点条数", ROOT / "AGENTS.md", start, f"§5 有 {items} 条（>10），按经验沉淀分级表应拆入 rules/")


def main() -> int:
    args = sys.argv[1:]
    if "--file" in args:
        i = args.index("--file")
        target = Path(args[i + 1]).resolve()
        try:
            text = target.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print("check_docs --file：文件不是 UTF-8")
            return 1
        check_links(target, text)
        check_style(target, text)
        if findings:
            print(f"check_docs --file：{len(findings)} 处违规")
            for f in findings:
                print(f)
            return 1
        print("check_docs --file：全部通过")
        return 0
    for src in SOURCES:
        text = src.read_text(encoding="utf-8")
        check_links(src, text)
        check_style(src, text)
    check_quota()
    if findings:
        print(f"check_docs：{len(findings)} 处违规\n")
        for f in findings:
            print(f)
        return 1
    print("check_docs：全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
