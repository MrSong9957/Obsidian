#!/usr/bin/env python3
"""Repository structural hard gates (zero-false-positive rules only).

Usage:
  python scripts/check_vault.py --staged [--vault PATH]
  python scripts/check_vault.py --all [--vault PATH]

Note: In --staged mode, file contents and index layout are read from the Git index
(not the working tree), except `cargo test` which executes in the working tree.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

ALLOWED_SOURCE_DIRS = {
    "agent",
    "claude-code",
    "DeepSeek-Harness",
    "dev",
    "learning",
    "projects",
    "security",
    "tools",
}
SKIP_DIR_NAMES = {
    ".git",
    "node_modules",
    "target",
    "claude-code-system-prompts",
    "__pycache__",
}
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".exe", ".dll",
    ".db", ".sqlite", ".sqlite3", ".pdf", ".zip", ".tar", ".gz",
    ".mp4", ".mp3", ".wav", ".mov", ".woff", ".woff2", ".pyc", ".pyo",
}
TOKEN_PATTERNS = [
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
]
REMOTE_CREDS_RE = re.compile(r"https?://[^/\s@]+@")
HTML_TAG_RE = re.compile(
    r"</?(?:div|span|p|br|hr|table|tr|td|th|ul|ol|li|h[1-6]|img|a|b|i|em|"
    r"strong|details|summary|sup|sub|pre|code|blockquote|font|center|style|script)\b[^>]*>",
    re.IGNORECASE,
)
INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.*?)(?<!`)\1(?!`)")
PLACEHOLDER_TARGETS = {
    "",
    "文件名",
    "实际文件路径",
    "wikilink",
    "相关概念",
    "原始资料名",
    "资料A",
    "sources/实际文件路径",
    "sources/文件名",
    "wiki/xxx.md",
}


@dataclass(frozen=True)
class Issue:
    rule: str
    path: str
    line: int
    reason: str
    fix: str

    def format(self) -> str:
        loc = f"{self.path}:{self.line}" if self.line > 0 else self.path
        return f"[{self.rule}] {loc} — {self.reason} → {self.fix}"


def mask_secrets(text: str) -> str:
    text = re.sub(
        r"\b(ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_-]+",
        r"\1_[REDACTED]",
        text,
    )
    return re.sub(r"(https?://)[^/@\s]+@", r"\1[REDACTED]@", text)


def run_git(vault: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    cmd = [
        "git",
        "-c", f"safe.directory={vault.as_posix()}",
        "-c", "core.quotepath=false",
        "-C", str(vault),
        *args,
    ]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def is_skipped(rel: Path | str) -> bool:
    parts = Path(rel).parts
    return any(part in SKIP_DIR_NAMES for part in parts)


class Snapshot:
    """Unified read-only view over either Git index (--staged) or working tree (--all)."""

    def __init__(self, vault: Path, staged: bool) -> None:
        self.vault = vault
        self.staged = staged
        self._text_cache: dict[str, str | None] = {}
        self._files: set[str] | None = None
        self._dirs: set[str] | None = None
        self._by_stem: dict[str, list[str]] | None = None

    def _load_entries(self) -> tuple[set[str], set[str]]:
        if self._files is not None and self._dirs is not None:
            return self._files, self._dirs
        files: set[str] = set()
        dirs: set[str] = set()
        if self.staged:
            cp = run_git(self.vault, ["ls-files"])
            if cp.returncode != 0:
                raise RuntimeError(f"git ls-files 失败: {mask_secrets(cp.stderr.strip())}")
            for line in cp.stdout.splitlines():
                rel = line.strip().replace("\\", "/")
                if not rel:
                    continue
                files.add(rel)
                p = Path(rel)
                for parent in p.parents:
                    ps = parent.as_posix()
                    if ps != ".":
                        dirs.add(ps)
        else:
            for p in self.vault.rglob("*"):
                rel = p.relative_to(self.vault)
                if ".git" in rel.parts:
                    continue
                posix = rel.as_posix()
                if p.is_file():
                    files.add(posix)
                elif p.is_dir():
                    dirs.add(posix)
        self._files = files
        self._dirs = dirs
        return files, dirs

    def list_files(self) -> list[str]:
        files, _ = self._load_entries()
        return sorted(files)

    def has_file(self, rel_posix: str) -> bool:
        files, _ = self._load_entries()
        return rel_posix in files

    def has_dir(self, rel_posix: str) -> bool:
        _, dirs = self._load_entries()
        return rel_posix.rstrip("/") in dirs

    def exists(self, rel_posix: str) -> bool:
        key = rel_posix.rstrip("/")
        return self.has_file(key) or self.has_dir(key)

    def read_text(self, rel_posix: str) -> str | None:
        if rel_posix in self._text_cache:
            return self._text_cache[rel_posix]
        if self.staged:
            cp = run_git(self.vault, ["show", f":{rel_posix}"])
            val = cp.stdout if cp.returncode == 0 else None
        else:
            p = self.vault / rel_posix
            val = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None
        self._text_cache[rel_posix] = val
        return val

    def stem_index(self) -> dict[str, list[str]]:
        if self._by_stem is not None:
            return self._by_stem
        by_stem: dict[str, list[str]] = defaultdict(list)
        for rel in self.list_files():
            if not rel.lower().endswith(".md") or is_skipped(rel):
                continue
            p = Path(rel)
            by_stem[p.stem.lower()].append(rel)
            by_stem[p.name.lower()].append(rel)
        self._by_stem = by_stem
        return by_stem


def strip_code(text: str) -> str:
    """Blank fenced code blocks and inline code spans while preserving line numbers."""
    out: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.replace("\r\n", "\n").splitlines():
        s = line.lstrip()
        if not in_fence:
            m = re.match(r"^(`{3,}|~{3,})", s)
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                out.append("")
                continue
            out.append(INLINE_CODE_RE.sub("", line))
        else:
            # CommonMark: closing fence contains only the same char (>= opening len) + optional whitespace
            if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", s):
                in_fence = False
                fence_char = ""
                fence_len = 0
            out.append("")
    return "\n".join(out)


def strip_html_comments(text: str) -> str:
    return re.sub(
        r"<!--.*?-->",
        lambda m: "\n" * m.group(0).count("\n"),
        text,
        flags=re.DOTALL,
    )


def parse_frontmatter(text: str) -> tuple[bool, dict[str, tuple[str, int]]]:
    """Return (has_fm, {key: (raw_value_or_multiline_block, line_no)})."""
    norm = text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---(?:\n|$)", norm, re.DOTALL)
    if not m:
        return False, {}
    block = m.group(1)
    fields: dict[str, tuple[str, int]] = {}
    lines = block.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        kv = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not kv:
            i += 1
            continue
        key = kv.group(1)
        val = kv.group(2).strip()
        line_no = i + 2  # line 1 is opening ---
        if not val:
            j = i + 1
            sub_items: list[str] = []
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                if lines[j].strip():
                    sub_items.append(lines[j].strip())
                j += 1
            fields[key] = ("\n".join(sub_items), line_no)
            i = j
            continue
        fields[key] = (val, line_no)
        i += 1
    return True, fields


def is_quoted_scalar(val: str) -> bool:
    return re.match(r'^("[^"]*"|\'[^\']*\')(?:\s+#.*)?$', val.strip()) is not None


def split_flow_list(raw: str) -> list[str]:
    """Split a YAML flow list inner string on top-level commas, respecting quotes."""
    items: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in raw:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
                buf.append(ch)
            elif ch == ",":
                part = "".join(buf).strip()
                if part:
                    items.append(part)
                buf = []
            else:
                buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def check_source_quoting(rel: str, src_raw: str, src_line: int) -> list[Issue]:
    issues: list[Issue] = []
    stripped = src_raw.strip()
    # Multiline YAML block list (e.g. source: on src_line, items starting at src_line + 1)
    if "\n" in stripped or stripped.startswith("- "):
        for offset, item_line in enumerate(stripped.splitlines()):
            m = re.match(r"^-\s+(.+)$", item_line.strip())
            if not m:
                continue
            item = m.group(1).strip()
            if "[[" in item and not is_quoted_scalar(item):
                issues.append(Issue(
                    "frontmatter", rel, src_line + 1 + offset,
                    "source 列表项含 [[wikilink]] 但未加引号（YAML 会解析为嵌套列表）",
                    f'将该项改为双引号包裹，例如 - "{item}"',
                ))
        return issues
    # YAML flow list (e.g. ["[[sources/a.md]]"] # note), distinct from unquoted [[...]]
    flow_m = re.match(r"^\[(.*)\](?:\s+#.*)?$", stripped) if not stripped.startswith("[[") else None
    if flow_m:
        for item in split_flow_list(flow_m.group(1)):
            if "[[" in item and not is_quoted_scalar(item):
                issues.append(Issue(
                    "frontmatter", rel, src_line,
                    "source 列表项含 [[wikilink]] 但未加引号（YAML 会解析为嵌套列表）",
                    f'将该项改为双引号包裹，例如 "{item}"',
                ))
        return issues
    # Plain scalar
    if "[[" in stripped and not is_quoted_scalar(stripped):
        issues.append(Issue(
            "frontmatter", rel, src_line,
            "source 含 [[wikilink]] 但未加引号（YAML 会解析为嵌套列表）",
            f'用双引号包裹，例如 source: "{stripped}"',
        ))
    return issues


def get_staged_changes(vault: Path) -> list[tuple[str, str, str | None]]:
    """Return list of (status, path, old_path_if_rename_or_copy)."""
    cp = run_git(vault, ["diff", "--cached", "--name-status", "-M"])
    if cp.returncode != 0:
        raise RuntimeError(f"git diff --cached 失败: {mask_secrets(cp.stderr.strip())}")
    changes: list[tuple[str, str, str | None]] = []
    for line in cp.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        if status[0] in ("R", "C") and len(parts) >= 3:
            changes.append((status, parts[2], parts[1]))
        elif len(parts) >= 2:
            changes.append((status, parts[1], None))
    return changes


def check_sources_layout(snap: Snapshot) -> list[Issue]:
    issues: list[Issue] = []
    seen_files: set[str] = set()
    seen_dirs: set[str] = set()
    for rel in snap.list_files():
        parts = Path(rel).parts
        if not parts or parts[0] != "sources" or len(parts) < 2:
            continue
        if len(parts) == 2:
            name = parts[1]
            if name != "_index.md" and name not in seen_files:
                seen_files.add(name)
                issues.append(Issue(
                    "sources-layout", f"sources/{name}", 0,
                    "sources/ 根目录除 _index.md 外禁放文件",
                    "按 frontmatter 的 tags/description 移入 sources/<白名单子目录>/",
                ))
        else:
            subdir = parts[1]
            if subdir not in ALLOWED_SOURCE_DIRS and subdir not in seen_dirs:
                seen_dirs.add(subdir)
                issues.append(Issue(
                    "sources-layout", f"sources/{subdir}", 0,
                    f"子目录不在白名单内: {subdir}",
                    f"归入 {sorted(ALLOWED_SOURCE_DIRS)} 之一，或先与用户确认新增分类",
                ))
    # Also catch empty unknown directories in --all mode
    if not snap.staged:
        sources = snap.vault / "sources"
        if sources.is_dir():
            for entry in sorted(sources.iterdir()):
                if entry.is_dir() and entry.name not in ALLOWED_SOURCE_DIRS and entry.name not in seen_dirs:
                    issues.append(Issue(
                        "sources-layout", f"sources/{entry.name}", 0,
                        f"子目录不在白名单内: {entry.name}",
                        f"归入 {sorted(ALLOWED_SOURCE_DIRS)} 之一，或先与用户确认新增分类",
                    ))
    return issues


def check_protected_paths(changes: list[tuple[str, str, str | None]]) -> list[Issue]:
    issues: list[Issue] = []
    for status, path, old_path in changes:
        norm = path.replace("\\", "/")
        old_norm = old_path.replace("\\", "/") if old_path else ""
        if status == "D" and norm.startswith(("sources/", "templates/")):
            issues.append(Issue(
                "protected-paths", norm, 0,
                "禁止删除 sources/ 或 templates/ 下的文件",
                "恢复该文件并取消暂存",
            ))
        elif status == "A" and norm.startswith("templates/"):
            issues.append(Issue(
                "protected-paths", norm, 0,
                "禁止在 templates/ 下新建文件",
                "移出 templates/ 或取消暂存",
            ))
        elif status[0] in ("R", "C") and old_norm:
            if status.startswith("R") and old_norm.startswith("sources/") and not norm.startswith("sources/"):
                issues.append(Issue(
                    "protected-paths", old_norm, 0,
                    f"禁止将 sources/ 文件移出 sources/（目标: {norm}）",
                    "仅允许在 sources/ 子目录间迁移",
                ))
            elif status.startswith("R") and old_norm.startswith("templates/") and not norm.startswith("templates/"):
                issues.append(Issue(
                    "protected-paths", old_norm, 0,
                    f"禁止将 templates/ 文件移出 templates/（目标: {norm}）",
                    "恢复原路径",
                ))
            if norm.startswith("templates/") and not old_norm.startswith("templates/"):
                issues.append(Issue(
                    "protected-paths", norm, 0,
                    f"禁止通过移动/复制在 templates/ 下新增文件（来源: {old_norm}）",
                    "取消暂存或改放其他目录",
                ))
    return issues


def check_frontmatter(snap: Snapshot, targets: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    for rel in targets:
        text = snap.read_text(rel)
        if text is None:
            continue
        has_fm, fm = parse_frontmatter(text)
        if not has_fm:
            issues.append(Issue(
                "frontmatter", rel, 1,
                "缺少 YAML frontmatter",
                "在文件开头补齐 --- 包裹的 frontmatter",
            ))
            continue
        if rel.startswith("wiki/"):
            for req in ("name", "description", "source"):
                val, line_no = fm.get(req, ("", 1))
                if not val.strip():
                    issues.append(Issue(
                        "frontmatter", rel, line_no,
                        f"Wiki 页面缺少必填字段 {req}",
                        f"在 frontmatter 补填非空的 {req}",
                    ))
        if "updated" in fm:
            upd_raw, upd_line = fm["updated"]
            upd = upd_raw.strip('"\'')
            if upd and not re.match(r"^\d{4}-\d{2}-\d{2}$", upd):
                issues.append(Issue(
                    "frontmatter", rel, upd_line,
                    f"updated 日期格式非法: {upd}",
                    "改为 YYYY-MM-DD 格式",
                ))
        if "source" in fm:
            src_raw, src_line = fm["source"]
            issues.extend(check_source_quoting(rel, src_raw, src_line))
    return issues


def _norm_rel(path_str: str) -> str:
    """Normalize a relative POSIX path without collapsing leading dot-dirs like .claude/."""
    cleaned = re.sub(r"^(?:\./)+", "", path_str.replace("\\", "/"))
    parts: list[str] = []
    for part in cleaned.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            else:
                parts.append("..")
        else:
            parts.append(part)
    return "/".join(parts)


def _join_rel(base_dir: str, rel_target: str) -> str | None:
    joined = _norm_rel(f"{base_dir}/{rel_target}" if base_dir else rel_target)
    if joined == ".." or joined.startswith("../"):
        return None
    return joined


def resolve_wiki_target(snap: Snapshot, src_rel: str, raw_target: str) -> str | None:
    target = raw_target.replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
    t_norm = re.sub(r"^(?:\./)+", "", target.replace("\\", "/"))
    src_parent = Path(src_rel).parent.as_posix()
    src_parent = "" if src_parent == "." else src_parent

    if t_norm.endswith("/"):
        rel_dir = _join_rel(src_parent, t_norm)
        if rel_dir and snap.has_dir(rel_dir):
            return rel_dir
        if not t_norm.startswith("../"):
            root_dir = _norm_rel(t_norm)
            if root_dir and not root_dir.startswith("..") and snap.has_dir(root_dir):
                return root_dir
        return None

    cands: list[str] = []
    # Check relative to source file first (mandatory when using ../)
    for suffix in ("", ".md"):
        rel_c = _join_rel(src_parent, f"{t_norm}{suffix}")
        if rel_c:
            cands.append(rel_c)
    if not t_norm.startswith("../"):
        for suffix in ("", ".md"):
            root_c = _norm_rel(f"{t_norm}{suffix}")
            if root_c and not root_c.startswith(".."):
                cands.append(root_c)
    for cand in cands:
        if snap.exists(cand):
            return cand
    if "/" not in t_norm:
        by_stem = snap.stem_index()
        matches = by_stem.get(t_norm.lower()) or by_stem.get(f"{t_norm.lower()}.md")
        if matches:
            return matches[0]
    return None


def check_links(snap: Snapshot, targets: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    for rel in targets:
        text = snap.read_text(rel)
        if text is None:
            continue
        src_parent = Path(rel).parent.as_posix()
        src_parent = "" if src_parent == "." else src_parent
        cleaned = strip_code(text)
        for line_no, line in enumerate(cleaned.splitlines(), 1):
            for m in re.finditer(r"\[\[([^\]]+)\]\]", line):
                raw = m.group(1)
                target = raw.replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
                if (
                    target in PLACEHOLDER_TARGETS
                    or any(ch in target for ch in ("{", "}", "<", ">"))
                    or target.startswith("~")
                ):
                    continue
                if resolve_wiki_target(snap, rel, raw) is None:
                    issues.append(Issue(
                        "links", rel, line_no,
                        f"断链 [[{raw}]]",
                        "修正目标路径，或确认目标文件存在后再链接",
                    ))
            for m in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", line):
                url = m.group(1).strip()
                if url.startswith(("http://", "https://", "mailto:", "#", "file://", "~")):
                    continue
                url_path = unquote(url.split("#", 1)[0].split(" ", 1)[0].strip())
                if not url_path or any(ch in url_path for ch in ("{", "}", "<", ">")):
                    continue
                exists = False
                rel_c = _join_rel(src_parent, url_path)
                if rel_c and snap.exists(rel_c):
                    exists = True
                if not exists and not url_path.startswith("../"):
                    root_c = _norm_rel(url_path.lstrip("/"))
                    if root_c and not root_c.startswith("..") and snap.exists(root_c):
                        exists = True
                if not exists:
                    issues.append(Issue(
                        "links", rel, line_no,
                        f"断链 ({url_path})",
                        "修正相对路径，或确认目标文件存在",
                    ))
    return issues


def check_workflow_paths(snap: Snapshot, workflow_files: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    for rel in workflow_files:
        text = snap.read_text(rel)
        if text is None:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            m = re.match(r"^\s*(?:-\s+)?working-directory:\s*['\"]?([^'\"\s#]+)['\"]?", line)
            if not m:
                continue
            target = m.group(1)
            if "${{" in target:
                continue
            norm = _norm_rel(target)
            if not norm or norm.startswith("..") or not snap.exists(norm):
                issues.append(Issue(
                    "workflow-path", rel, line_no,
                    f"working-directory 不存在: {target}",
                    "更新为仓库内真实存在的目录路径",
                ))
    return issues


def check_wiki_index(snap: Snapshot) -> list[Issue]:
    idx_text = snap.read_text("wiki/_index.md")
    if idx_text is None:
        return [Issue("wiki-index", "wiki/_index.md", 0, "缺少 wiki/_index.md", "运行 scripts/regenerate_index.py index 生成")]
    issues: list[Issue] = []
    for rel in snap.list_files():
        parts = Path(rel).parts
        if len(parts) != 2 or parts[0] != "wiki" or not rel.endswith(".md") or parts[1] == "_index.md":
            continue
        stem = Path(rel).stem
        pat = re.compile(rf"\[\[(?:wiki/)?{re.escape(stem)}(?:\.md)?(?:\\?\||#|\])")
        if not pat.search(idx_text):
            issues.append(Issue(
                "wiki-index", rel, 0,
                "未在 wiki/_index.md 登记",
                "在 wiki/_index.md 补充该页面条目，或运行 python scripts/regenerate_index.py index",
            ))
    return issues


def check_footnotes(snap: Snapshot, wiki_files: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    for rel in wiki_files:
        text = snap.read_text(rel)
        if text is None:
            continue
        cleaned = strip_code(text)
        refs: dict[str, int] = {}
        defs: dict[str, tuple[str, int]] = {}
        for line_no, line in enumerate(cleaned.splitlines(), 1):
            dm = re.match(r"^\[\^([^\]]+)\]:\s*(.+)$", line)
            if dm:
                defs[dm.group(1)] = (dm.group(2), line_no)
                continue
            for rm in re.finditer(r"\[\^([^\]]+)\](?!:)", line):
                refs.setdefault(rm.group(1), line_no)
        for r in sorted(set(refs) - set(defs)):
            issues.append(Issue(
                "footnotes", rel, refs[r],
                f"脚注 [^{r}] 缺少定义",
                f"在底部引用索引添加 [^{r}]: ... 定义",
            ))
        for d in sorted(set(defs) - set(refs)):
            issues.append(Issue(
                "footnotes", rel, defs[d][1],
                f"脚注定义 [^{d}] 未在正文引用",
                f"在正文对应位置标注 [^{d}]，或删除多余定义",
            ))
        for k, (body, line_no) in defs.items():
            wm = re.search(r"\[\[([^\]]+)\]\]", body)
            if not wm:
                continue
            raw_link = wm.group(1)
            link_target = raw_link.replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
            resolved = resolve_wiki_target(snap, rel, raw_link)
            points_to_sources = link_target.replace("\\", "/").startswith("sources/") or (
                resolved is not None
                and snap.has_file(resolved)
                and Path(resolved).parts[0] == "sources"
            )
            if not points_to_sources:
                continue
            # Search strictly after the [[...]] link so filenames like L99-guide.md aren't misread
            after_link = body[wm.end():]
            lm = re.search(r"\bL(\d+)(?:-L?(\d+))?\b", after_link)
            if not lm:
                issues.append(Issue(
                    "footnotes", rel, line_no,
                    f"Sources 脚注 [^{k}] 缺少 L起始行-结束行",
                    f"按格式 [^{k}]: [[文件名]] L起始行-结束行 — 说明 补充真实行号",
                ))
                continue
            if resolved is not None and snap.has_file(resolved):
                t_text = snap.read_text(resolved)
                if t_text is None:
                    continue
                max_line = len(t_text.splitlines())
                start_line = int(lm.group(1))
                end_line = int(lm.group(2) or lm.group(1))
                if start_line < 1 or end_line > max_line or start_line > end_line:
                    issues.append(Issue(
                        "footnotes", rel, line_no,
                        f"脚注 [^{k}] 行号 L{start_line}-{end_line} 越界（{resolved} 共 {max_line} 行）",
                        "重新核对原文并修正行号",
                    ))
    return issues


def check_html_tags(snap: Snapshot, targets: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    for rel in targets:
        text = snap.read_text(rel)
        if text is None:
            continue
        cleaned = strip_html_comments(strip_code(text))
        for line_no, line in enumerate(cleaned.splitlines(), 1):
            m = HTML_TAG_RE.search(line)
            if m:
                issues.append(Issue(
                    "html-tags", rel, line_no,
                    f"正文包含 HTML 标签: {m.group(0)[:40]}",
                    "改用 Markdown / Obsidian 原生语法，或放入代码块",
                ))
    return issues


def check_git_config_creds(vault: Path) -> list[Issue]:
    issues: list[Issue] = []
    cp_helper = run_git(vault, ["config", "--get-regexp", r"^credential(\..+)?\.helper$"])
    if cp_helper.returncode == 0:
        effective: dict[str, list[str]] = defaultdict(list)
        for line in cp_helper.stdout.splitlines():
            parts = line.split(None, 1)
            key = parts[0].lower()
            val = parts[1].strip().lower() if len(parts) > 1 else ""
            if val == "":
                effective[key] = []  # Git resets inherited helpers on empty value
            else:
                effective[key].append(val)
        for key, vals in effective.items():
            for val in vals:
                if val == "store" or val.startswith("store "):
                    issues.append(Issue(
                        "credentials", ".git/config", 0,
                        f"检测到明文凭据存储 {key}={val}",
                        "改为系统凭据管理器（本机为 credential.helper=manager）",
                    ))
    cp_rem = run_git(vault, ["config", "--get-regexp", r"^remote\..*\.url$"])
    if cp_rem.returncode == 0:
        for line in cp_rem.stdout.splitlines():
            has_cred = REMOTE_CREDS_RE.search(line) or any(p.search(line) for p in TOKEN_PATTERNS)
            if has_cred:
                issues.append(Issue(
                    "credentials", ".git/config", 0,
                    f"remote URL 含疑似凭据: {mask_secrets(line.strip())}",
                    "移除 URL 中的 token/密码，改用 Git Credential Manager",
                ))
    return issues


def check_staged_tokens(vault: Path) -> list[Issue]:
    issues: list[Issue] = []
    cp = run_git(vault, ["diff", "--cached", "-U0", "--no-color"])
    if cp.returncode != 0:
        return issues
    current_file = ""
    cur_line = 0
    old_rem = 0
    new_rem = 0
    in_hunk = False
    for line in cp.stdout.splitlines():
        if not in_hunk:
            if line.startswith("+++ b/"):
                current_file = line[6:].rstrip("\t")
            elif line.startswith("+++ /dev/null"):
                current_file = ""
            elif line.startswith("@@ "):
                hm = re.search(r"-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?", line)
                if hm:
                    old_rem = int(hm.group(2)) if hm.group(2) is not None else 1
                    cur_line = int(hm.group(3))
                    new_rem = int(hm.group(4)) if hm.group(4) is not None else 1
                    in_hunk = old_rem > 0 or new_rem > 0
            continue
        if line.startswith("+"):
            added = line[1:]
            for pat in TOKEN_PATTERNS:
                if pat.search(added):
                    issues.append(Issue(
                        "credentials", current_file, cur_line,
                        f"新增行命中高置信 token 形态: {mask_secrets(added.strip()[:60])}",
                        "删除明文 token，仅存系统凭据管理器或环境变量",
                    ))
                    break
            cur_line += 1
            new_rem -= 1
        elif line.startswith("-"):
            old_rem -= 1
        elif line.startswith(" "):
            cur_line += 1
            old_rem -= 1
            new_rem -= 1
        if old_rem <= 0 and new_rem <= 0:
            in_hunk = False
    return issues


def check_all_tokens(vault: Path) -> list[Issue]:
    issues: list[Issue] = []
    for p in sorted(vault.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(vault)
        if (
            any(part in {".git", "__pycache__", "node_modules", "target"} for part in rel.parts)
            or p.suffix.lower() in BINARY_SUFFIXES
        ):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            for pat in TOKEN_PATTERNS:
                if pat.search(line):
                    issues.append(Issue(
                        "credentials", rel.as_posix(), line_no,
                        f"命中高置信 token 形态: {mask_secrets(line.strip()[:60])}",
                        "移除明文 token 并轮换凭据",
                    ))
                    break
    return issues


def check_memory_limits(snap: Snapshot) -> list[Issue]:
    text = snap.read_text("MEMORY.md")
    if text is None:
        return []
    issues: list[Issue] = []
    lines = text.splitlines()
    if len(lines) > 200:
        issues.append(Issue(
            "memory-limit", "MEMORY.md", len(lines),
            f"总行数 {len(lines)} 超过上限 200",
            "精简历史或非长期条目，仅保留少量有效指针",
        ))
    for line_no, line in enumerate(lines, 1):
        if line.startswith("- ") and len(line) > 150:
            issues.append(Issue(
                "memory-limit", "MEMORY.md", line_no,
                f"条目长度 {len(line)} 字符超过上限 150",
                "缩短摘要文字，详情放 wiki/ 页面",
            ))
    return issues


def check_wiki_query_tests(vault: Path) -> list[Issue]:
    manifest = vault / "mcp" / "wiki-query" / "Cargo.toml"
    if not manifest.is_file():
        return []
    if shutil.which("cargo") is None:
        return [Issue(
            "wiki-query-tests", "mcp/wiki-query/Cargo.toml", 0,
            "staged 改动涉及 mcp/wiki-query/，但未找到 cargo",
            "安装或将 cargo 加入 PATH 后重试",
        )]
    cp = subprocess.run(
        ["cargo", "test", "--manifest-path", str(manifest)],
        cwd=str(vault),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if cp.returncode != 0:
        tail = "\n".join((cp.stdout + "\n" + cp.stderr).strip().splitlines()[-15:])
        return [Issue(
            "wiki-query-tests", "mcp/wiki-query/Cargo.toml", 0,
            f"cargo test 失败（退出码 {cp.returncode}）:\n{tail}",
            "修复失败测试后再提交",
        )]
    return []


def collect_issues(vault: Path, mode: str) -> list[Issue]:
    staged = mode == "staged"
    snap = Snapshot(vault, staged=staged)
    issues: list[Issue] = []

    issues.extend(check_sources_layout(snap))
    issues.extend(check_git_config_creds(vault))

    if staged:
        changes = get_staged_changes(vault)
        issues.extend(check_protected_paths(changes))
        issues.extend(check_staged_tokens(vault))

        existing_rels = [
            path.replace("\\", "/")
            for status, path, _ in changes
            if status != "D" and snap.has_file(path.replace("\\", "/"))
        ]
        fm_targets = [
            rel for rel in existing_rels
            if rel.lower().endswith(".md")
            and Path(rel).name != "_index.md"
            and not is_skipped(rel)
            and (
                (Path(rel).parts[0] == "wiki" and len(Path(rel).parts) == 2)
                or Path(rel).parts[0] == "sources"
            )
        ]
        wiki_targets = [rel for rel in fm_targets if Path(rel).parts[0] == "wiki"]
        link_targets = [
            rel for rel in existing_rels
            if rel.lower().endswith(".md")
            and (
                Path(rel).parts[0] in {"wiki", "rules"}
                or rel in {"AGENTS.md", "MEMORY.md", "CLAUDE.md"}
            )
        ]
        wf_targets = [
            rel for rel in existing_rels
            if rel.startswith(".github/workflows/")
            and rel.lower().endswith((".yml", ".yaml"))
        ]
        touched_wiki = any(path.replace("\\", "/").startswith("wiki/") for _, path, _ in changes)
        touched_memory = any(path.replace("\\", "/") == "MEMORY.md" for _, path, _ in changes)
        touched_wq = any(path.replace("\\", "/").startswith("mcp/wiki-query/") for _, path, _ in changes)

        issues.extend(check_frontmatter(snap, fm_targets))
        issues.extend(check_links(snap, link_targets))
        issues.extend(check_workflow_paths(snap, wf_targets))
        if touched_wiki:
            issues.extend(check_wiki_index(snap))
        issues.extend(check_footnotes(snap, wiki_targets))
        issues.extend(check_html_tags(snap, fm_targets))
        if touched_memory:
            issues.extend(check_memory_limits(snap))
        if touched_wq:
            issues.extend(check_wiki_query_tests(vault))
    else:
        all_files = snap.list_files()
        wiki_targets = [
            rel for rel in all_files
            if len(Path(rel).parts) == 2
            and Path(rel).parts[0] == "wiki"
            and rel.lower().endswith(".md")
            and Path(rel).name != "_index.md"
        ]
        src_targets = [
            rel for rel in all_files
            if Path(rel).parts[0] == "sources"
            and rel.lower().endswith(".md")
            and Path(rel).name != "_index.md"
            and not is_skipped(rel)
        ]
        fm_targets = wiki_targets + src_targets
        link_targets = list(wiki_targets)
        if snap.has_file("wiki/_index.md"):
            link_targets.append("wiki/_index.md")
        link_targets.extend(
            rel for rel in all_files
            if len(Path(rel).parts) == 2
            and Path(rel).parts[0] == "rules"
            and rel.lower().endswith(".md")
        )
        for name in ("AGENTS.md", "MEMORY.md", "CLAUDE.md"):
            if snap.has_file(name):
                link_targets.append(name)
        wf_targets = [
            rel for rel in all_files
            if rel.startswith(".github/workflows/")
            and len(Path(rel).parts) == 3
            and rel.lower().endswith((".yml", ".yaml"))
        ]

        issues.extend(check_frontmatter(snap, fm_targets))
        issues.extend(check_links(snap, link_targets))
        issues.extend(check_workflow_paths(snap, wf_targets))
        issues.extend(check_wiki_index(snap))
        issues.extend(check_footnotes(snap, wiki_targets))
        issues.extend(check_html_tags(snap, fm_targets))
        issues.extend(check_all_tokens(vault))
        issues.extend(check_memory_limits(snap))

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Obsidian 仓库零误报结构性硬门槛检查")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--staged", action="store_true", help="仅检查当前 git staged 改动（pre-commit 用）")
    group.add_argument("--all", action="store_true", help="全库巡检")
    parser.add_argument("--vault", help="仓库根目录（默认 scripts/ 的父目录）")
    args = parser.parse_args()

    vault = Path(args.vault).resolve() if args.vault else Path(__file__).resolve().parent.parent
    mode = "staged" if args.staged else "all"

    issues = collect_issues(vault, mode)
    if issues:
        for item in issues:
            print(item.format(), file=sys.stderr)
        print(f"[check_vault] 失败：共 {len(issues)} 项违规", file=sys.stderr)
        return 1
    print(f"[check_vault] 通过（模式：{mode}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
