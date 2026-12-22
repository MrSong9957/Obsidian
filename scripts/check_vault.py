#!/usr/bin/env python3
"""Repository structural hard gates (zero-false-positive rules only).

Usage:
  python scripts/check_vault.py --staged [--vault PATH]
  python scripts/check_vault.py --all [--vault PATH]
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
REMOTE_CREDS_RE = re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")
HTML_TAG_RE = re.compile(
    r"</?(?:div|span|p|br|hr|table|tr|td|th|ul|ol|li|h[1-6]|img|a|b|i|em|"
    r"strong|details|summary|sup|sub|pre|code|blockquote|font|center|style|script)\b[^>]*>",
    re.IGNORECASE,
)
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
    return re.sub(r"(https?://[^/@\s]+:)[^/@\s]+@", r"\1[REDACTED]@", text)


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


def is_skipped(rel: Path) -> bool:
    return any(part in SKIP_DIR_NAMES for part in rel.parts)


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
            out.append(re.sub(r"`[^`]*`", "", line))
        else:
            if s.startswith(fence_char * fence_len):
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
    """Return (has_fm, {key: (raw_value_or_nonempty_marker, line_no)})."""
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
            # Check subsequent indented YAML list/map items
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


def build_stem_index(vault: Path) -> dict[str, list[Path]]:
    by_stem: dict[str, list[Path]] = defaultdict(list)
    for p in vault.rglob("*.md"):
        if not p.is_file():
            continue
        rel = p.relative_to(vault)
        if is_skipped(rel):
            continue
        by_stem[p.stem.lower()].append(p)
        by_stem[p.name.lower()].append(p)
    return by_stem


def get_staged_changes(vault: Path) -> list[tuple[str, str, str | None]]:
    """Return list of (status, path, old_path_if_rename)."""
    cp = run_git(vault, ["diff", "--cached", "--name-status", "-M"])
    if cp.returncode != 0:
        raise RuntimeError(f"git diff --cached 失败: {mask_secrets(cp.stderr.strip())}")
    changes: list[tuple[str, str, str | None]] = []
    for line in cp.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        if status.startswith("R") and len(parts) >= 3:
            changes.append((status, parts[2], parts[1]))
        elif len(parts) >= 2:
            changes.append((status, parts[1], None))
    return changes


def check_sources_layout(vault: Path) -> list[Issue]:
    issues: list[Issue] = []
    sources = vault / "sources"
    if not sources.is_dir():
        return issues
    for entry in sorted(sources.iterdir()):
        rel = f"sources/{entry.name}"
        if entry.is_file() and entry.name != "_index.md":
            issues.append(Issue(
                "sources-layout", rel, 0,
                "sources/ 根目录除 _index.md 外禁放文件",
                "按 frontmatter 的 tags/description 移入 sources/<白名单子目录>/",
            ))
        elif entry.is_dir() and entry.name not in ALLOWED_SOURCE_DIRS:
            issues.append(Issue(
                "sources-layout", rel, 0,
                f"子目录不在白名单内: {entry.name}",
                f"归入 {sorted(ALLOWED_SOURCE_DIRS)} 之一，或先与用户确认新增分类",
            ))
    return issues


def check_protected_paths(changes: list[tuple[str, str, str | None]]) -> list[Issue]:
    issues: list[Issue] = []
    for status, path, old_path in changes:
        norm = path.replace("\\", "/")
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
        elif status.startswith("R") and old_path:
            old_norm = old_path.replace("\\", "/")
            if old_norm.startswith("sources/") and not norm.startswith("sources/"):
                issues.append(Issue(
                    "protected-paths", old_norm, 0,
                    f"禁止将 sources/ 文件移出 sources/（目标: {norm}）",
                    "仅允许在 sources/ 子目录间迁移",
                ))
            elif old_norm.startswith("templates/") and not norm.startswith("templates/"):
                issues.append(Issue(
                    "protected-paths", old_norm, 0,
                    f"禁止将 templates/ 文件移出 templates/（目标: {norm}）",
                    "恢复原路径",
                ))
    return issues


def check_frontmatter(vault: Path, targets: list[Path]) -> list[Issue]:
    issues: list[Issue] = []
    for p in targets:
        rel = p.relative_to(vault).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        has_fm, fm = parse_frontmatter(text)
        if not has_fm:
            issues.append(Issue(
                "frontmatter", rel, 1,
                "缺少 YAML frontmatter",
                "在文件开头补齐 --- 包裹的 frontmatter",
            ))
            continue
        is_wiki = rel.startswith("wiki/")
        if is_wiki:
            for req in ("name", "description", "source"):
                val = fm.get(req, ("", 1))[0].strip()
                if not val:
                    issues.append(Issue(
                        "frontmatter", rel, fm.get(req, ("", 1))[1],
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
            quoted_ok = re.match(r'^("[^"]*"|\'[^\']*\')(?:\s+#.*)?$', src_raw) is not None
            if "[[" in src_raw and not quoted_ok:
                issues.append(Issue(
                    "frontmatter", rel, src_line,
                    "source 含 [[wikilink]] 但未加引号（YAML 会解析为嵌套列表）",
                    f'用双引号包裹，例如 source: "{src_raw}"',
                ))
    return issues


def resolve_wiki_target(
    vault: Path,
    src_file: Path,
    raw_target: str,
    by_stem: dict[str, list[Path]],
) -> Path | None:
    target = raw_target.replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
    t_norm = target.replace("\\", "/").lstrip("./")
    if t_norm.endswith("/"):
        d = vault / t_norm
        return d if d.is_dir() else None
    for cand in (vault / t_norm, vault / f"{t_norm}.md", src_file.parent / t_norm, src_file.parent / f"{t_norm}.md"):
        if cand.exists():
            return cand
    if "/" not in t_norm:
        matches = by_stem.get(t_norm.lower()) or by_stem.get(f"{t_norm.lower()}.md")
        if matches:
            return matches[0]
    return None


def check_links(vault: Path, targets: list[Path], by_stem: dict[str, list[Path]]) -> list[Issue]:
    issues: list[Issue] = []
    for p in targets:
        rel = p.relative_to(vault).as_posix()
        cleaned = strip_code(p.read_text(encoding="utf-8", errors="replace"))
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
                if resolve_wiki_target(vault, p, raw, by_stem) is None:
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
                c1 = p.parent / url_path
                c2 = vault / url_path.lstrip("/")
                if not (c1.exists() or c2.exists()):
                    issues.append(Issue(
                        "links", rel, line_no,
                        f"断链 ({url_path})",
                        "修正相对路径，或确认目标文件存在",
                    ))
    return issues


def check_workflow_paths(vault: Path, workflow_files: list[Path]) -> list[Issue]:
    issues: list[Issue] = []
    for p in workflow_files:
        rel = p.relative_to(vault).as_posix()
        for line_no, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = re.match(r"^\s*(?:-\s+)?working-directory:\s*['\"]?([^'\"\s#]+)['\"]?", line)
            if not m:
                continue
            target = m.group(1)
            if "${{" in target:
                continue
            if not (vault / target).exists():
                issues.append(Issue(
                    "workflow-path", rel, line_no,
                    f"working-directory 不存在: {target}",
                    "更新为仓库内真实存在的目录路径",
                ))
    return issues


def check_wiki_index(vault: Path) -> list[Issue]:
    issues: list[Issue] = []
    wiki_dir = vault / "wiki"
    idx = wiki_dir / "_index.md"
    if not wiki_dir.is_dir():
        return issues
    if not idx.is_file():
        return [Issue("wiki-index", "wiki/_index.md", 0, "缺少 wiki/_index.md", "运行 scripts/regenerate_index.py index 生成")]
    idx_text = idx.read_text(encoding="utf-8", errors="replace")
    for p in sorted(wiki_dir.glob("*.md")):
        if p.name == "_index.md":
            continue
        stem = p.stem
        if f"wiki/{stem}" not in idx_text and f"[[{stem}" not in idx_text:
            issues.append(Issue(
                "wiki-index", f"wiki/{p.name}", 0,
                "未在 wiki/_index.md 登记",
                "在 wiki/_index.md 补充该页面条目，或运行 python scripts/regenerate_index.py index",
            ))
    return issues


def check_footnotes(vault: Path, wiki_files: list[Path], by_stem: dict[str, list[Path]]) -> list[Issue]:
    issues: list[Issue] = []
    for p in wiki_files:
        rel = p.relative_to(vault).as_posix()
        cleaned = strip_code(p.read_text(encoding="utf-8", errors="replace"))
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
            resolved = resolve_wiki_target(vault, p, raw_link, by_stem)
            points_to_sources = link_target.replace("\\", "/").startswith("sources/") or (
                resolved is not None
                and resolved.is_file()
                and resolved.relative_to(vault).parts[0] == "sources"
            )
            if not points_to_sources:
                continue
            lm = re.search(r"L(\d+)(?:-L?(\d+))?", body)
            if not lm:
                issues.append(Issue(
                    "footnotes", rel, line_no,
                    f"Sources 脚注 [^{k}] 缺少 L起始行-结束行",
                    f"按格式 [^{k}]: [[文件名]] L起始行-结束行 — 说明 补充真实行号",
                ))
                continue
            if resolved is not None and resolved.is_file():
                max_line = len(resolved.read_text(encoding="utf-8", errors="replace").splitlines())
                end_line = int(lm.group(2) or lm.group(1))
                start_line = int(lm.group(1))
                if start_line < 1 or end_line > max_line or start_line > end_line:
                    target_rel = resolved.relative_to(vault).as_posix()
                    issues.append(Issue(
                        "footnotes", rel, line_no,
                        f"脚注 [^{k}] 行号 L{start_line}-{end_line} 越界（{target_rel} 共 {max_line} 行）",
                        "重新核对原文并修正行号",
                    ))
    return issues


def check_html_tags(vault: Path, targets: list[Path]) -> list[Issue]:
    issues: list[Issue] = []
    for p in targets:
        rel = p.relative_to(vault).as_posix()
        cleaned = strip_html_comments(strip_code(p.read_text(encoding="utf-8", errors="replace")))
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
    cp_helper = run_git(vault, ["config", "--get", "credential.helper"])
    if cp_helper.returncode == 0 and cp_helper.stdout.strip().lower() == "store":
        issues.append(Issue(
            "credentials", ".git/config", 0,
            "检测到明文凭据存储 credential.helper=store",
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
    for line in cp.stdout.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("@@ "):
            hm = re.search(r"\+(\d+)", line)
            cur_line = int(hm.group(1)) if hm else 0
            continue
        if line.startswith("+") and not line.startswith("+++"):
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
    return issues


def check_all_tokens(vault: Path) -> list[Issue]:
    issues: list[Issue] = []
    for p in sorted(vault.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(vault)
        if any(part in {".git", "__pycache__", "node_modules", "target"} for part in rel.parts) or p.suffix.lower() in BINARY_SUFFIXES:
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


def check_memory_limits(vault: Path) -> list[Issue]:
    mem = vault / "MEMORY.md"
    if not mem.is_file():
        return []
    issues: list[Issue] = []
    lines = mem.read_text(encoding="utf-8", errors="replace").splitlines()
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
    issues: list[Issue] = []
    by_stem = build_stem_index(vault)

    issues.extend(check_sources_layout(vault))
    issues.extend(check_git_config_creds(vault))

    if mode == "staged":
        changes = get_staged_changes(vault)
        issues.extend(check_protected_paths(changes))
        issues.extend(check_staged_tokens(vault))

        existing_paths = [
            vault / path
            for status, path, _ in changes
            if status != "D" and (vault / path).is_file()
        ]
        fm_targets = [
            p for p in existing_paths
            if p.suffix.lower() == ".md"
            and p.name != "_index.md"
            and not is_skipped(p.relative_to(vault))
            and (
                (p.relative_to(vault).parts[0] == "wiki" and len(p.relative_to(vault).parts) == 2)
                or p.relative_to(vault).parts[0] == "sources"
            )
        ]
        wiki_targets = [p for p in fm_targets if p.relative_to(vault).parts[0] == "wiki"]
        link_targets = [
            p for p in existing_paths
            if p.suffix.lower() == ".md"
            and (
                p.relative_to(vault).parts[0] in {"wiki", "rules"}
                or p.relative_to(vault).as_posix() in {"AGENTS.md", "MEMORY.md", "CLAUDE.md"}
            )
        ]
        wf_targets = [
            p for p in existing_paths
            if p.relative_to(vault).as_posix().startswith(".github/workflows/")
            and p.suffix.lower() in {".yml", ".yaml"}
        ]
        touched_wiki = any(path.replace("\\", "/").startswith("wiki/") for _, path, _ in changes)
        touched_memory = any(path.replace("\\", "/") == "MEMORY.md" for _, path, _ in changes)
        touched_wq = any(path.replace("\\", "/").startswith("mcp/wiki-query/") for _, path, _ in changes)

        issues.extend(check_frontmatter(vault, fm_targets))
        issues.extend(check_links(vault, link_targets, by_stem))
        issues.extend(check_workflow_paths(vault, wf_targets))
        if touched_wiki:
            issues.extend(check_wiki_index(vault))
        issues.extend(check_footnotes(vault, wiki_targets, by_stem))
        issues.extend(check_html_tags(vault, fm_targets))
        if touched_memory:
            issues.extend(check_memory_limits(vault))
        if touched_wq:
            issues.extend(check_wiki_query_tests(vault))
    else:
        wiki_targets = [
            p for p in sorted((vault / "wiki").glob("*.md"))
            if p.name != "_index.md"
        ] if (vault / "wiki").is_dir() else []
        src_targets = [
            p for p in sorted((vault / "sources").rglob("*.md"))
            if p.name != "_index.md" and not is_skipped(p.relative_to(vault))
        ] if (vault / "sources").is_dir() else []
        fm_targets = wiki_targets + src_targets
        link_targets = list(wiki_targets)
        if (vault / "wiki" / "_index.md").is_file():
            link_targets.append(vault / "wiki" / "_index.md")
        if (vault / "rules").is_dir():
            link_targets.extend(sorted((vault / "rules").glob("*.md")))
        for name in ("AGENTS.md", "MEMORY.md", "CLAUDE.md"):
            if (vault / name).is_file():
                link_targets.append(vault / name)
        wf_dir = vault / ".github" / "workflows"
        wf_targets = (
            [p for p in sorted(wf_dir.glob("*.y*ml")) if p.is_file()]
            if wf_dir.is_dir()
            else []
        )

        issues.extend(check_frontmatter(vault, fm_targets))
        issues.extend(check_links(vault, link_targets, by_stem))
        issues.extend(check_workflow_paths(vault, wf_targets))
        issues.extend(check_wiki_index(vault))
        issues.extend(check_footnotes(vault, wiki_targets, by_stem))
        issues.extend(check_html_tags(vault, fm_targets))
        issues.extend(check_all_tokens(vault))
        issues.extend(check_memory_limits(vault))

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
