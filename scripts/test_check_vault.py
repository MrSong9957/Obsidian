"""Unit tests for scripts/check_vault.py using isolated temporary git repos."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_vault as cv  # noqa: E402


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", f"safe.directory={repo.as_posix()}", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


def write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class VaultHardGatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")
        git(self.repo, "config", "credential.helper", "manager")

        write(self.repo / "sources" / "_index.md", "# Sources\n")
        write(
            self.repo / "sources" / "dev" / "ref.md",
            "---\nname: Ref\ndescription: d\ntype: reference\nupdated: 2026-12-22\ntags: [a]\nsource: self\n---\n\nline1\nline2\n",
        )
        write(self.repo / "templates" / "wiki.md", "---\nname: T\n---\n")
        write(self.repo / "wiki" / "_index.md", "| [[wiki/valid\\|Valid]] | d | a |\n")
        write(
            self.repo / "wiki" / "valid.md",
            '---\nname: Valid\ndescription: d\ntype: concept\nupdated: 2026-12-22\ntags: [a]\nsource: "[[sources/dev/ref.md]]"\n---\n\n正文[^1]\n\n[^1]: [[sources/dev/ref.md]] L1-2 — ok\n',
        )
        write(self.repo / "MEMORY.md", "# Memory\n- 条目：短摘要\n")
        write(self.repo / "AGENTS.md", "# Agents\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "init")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_valid_repo_passes_all_and_staged(self) -> None:
        self.assertEqual(cv.collect_issues(self.repo, "all"), [])
        self.assertEqual(cv.collect_issues(self.repo, "staged"), [])

    def test_sources_layout_rejects_root_file_and_unknown_dir(self) -> None:
        write(self.repo / "sources" / "stray.md", "x")
        write(self.repo / "sources" / "unknown" / "a.md", "x")
        rules = [i.rule for i in cv.collect_issues(self.repo, "all")]
        self.assertEqual(rules.count("sources-layout"), 2)

    def test_protected_paths_blocks_delete_and_template_add_but_allows_move_within_sources(self) -> None:
        (self.repo / "sources" / "tools").mkdir(parents=True, exist_ok=True)
        (self.repo / "sources" / "dev" / "ref.md").rename(self.repo / "sources" / "tools" / "ref.md")
        git(self.repo, "add", "-A")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "protected-paths"]
        self.assertEqual(issues, [])

        git(self.repo, "reset", "--hard", "HEAD")
        git(self.repo, "rm", "templates/wiki.md")
        write(self.repo / "templates" / "new.md", "x")
        git(self.repo, "add", "templates/new.md")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "protected-paths"]
        self.assertEqual(len(issues), 2)

    def test_frontmatter_checks_quotes_and_multiline_yaml(self) -> None:
        write(
            self.repo / "sources" / "agent" / "multi.md",
            "---\ntype: reference\ntitle: Multi\nupdated: 2026-12-22\ntags:\n  - a\n  - b\nsource: https://code.claude.com/docs/zh-CN/memory\n---\n\nok\n",
        )
        write(
            self.repo / "wiki" / "bad.md",
            "---\nname: Bad\ndescription: d\nupdated: 2026/12/22\nsource: [[sources/dev/ref.md]]\n---\n\nok\n",
        )
        git(self.repo, "add", "-A")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "frontmatter"]
        self.assertEqual(len(issues), 2)
        self.assertTrue(all("multi.md" not in i.path for i in issues))

    def test_links_and_workflow_paths(self) -> None:
        write(self.repo / "rules" / "r.md", "见 [[missing-page]] 和 [x](nope.md) 和 `[[ignored]]`\n")
        write(self.repo / "sources" / "dev" / "ext.md", "---\nupdated: 2026-12-22\nsource: self\n---\n\n[[~/.claude/cache/changelog.md]]\n")
        write(self.repo / ".github" / "workflows" / "w.yml", "steps:\n  - working-directory: db/wiki-query\n")
        git(self.repo, "add", "-A")
        issues = cv.collect_issues(self.repo, "staged")
        rules = [i.rule for i in issues]
        self.assertEqual(rules.count("links"), 2)
        self.assertEqual(rules.count("workflow-path"), 1)

    def test_wiki_index_detects_missing_entry(self) -> None:
        write(
            self.repo / "wiki" / "unlisted.md",
            "---\nname: U\ndescription: d\nsource: self\n---\n\nok\n",
        )
        git(self.repo, "add", "wiki/unlisted.md")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "wiki-index"]
        self.assertEqual(len(issues), 1)

    def test_footnotes_pairing_and_sources_line_bounds(self) -> None:
        write(
            self.repo / "wiki" / "fn.md",
            "---\nname: F\ndescription: d\nsource: self\n---\n\n正文[^1][^2]\n\n[^1]: [[wiki/valid]] — 无行号允许\n[^2]: [[sources/dev/ref.md]] L1-999 — 越界\n[^3]: 未引用\n",
        )
        write(self.repo / "wiki" / "_index.md", "| [[wiki/valid\\|Valid]] | d | a |\n| [[wiki/fn\\|F]] | d | a |\n")
        git(self.repo, "add", "-A")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "footnotes"]
        reasons = " | ".join(i.reason for i in issues)
        self.assertIn("未在正文引用", reasons)
        self.assertIn("越界", reasons)
        self.assertNotIn("[^1]", reasons)

    def test_html_tags_skips_code_and_comments(self) -> None:
        write(
            self.repo / "wiki" / "html.md",
            "---\nname: H\ndescription: d\nsource: self\n---\n\n<!-- <div>comment</div> -->\n`<span>code</span>`\n```html\n<br>\n```\n<div>bad</div>\n",
        )
        write(self.repo / "wiki" / "_index.md", "| [[wiki/valid\\|Valid]] | d | a |\n| [[wiki/html\\|H]] | d | a |\n")
        git(self.repo, "add", "-A")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "html-tags"]
        self.assertEqual(len(issues), 1)

    def test_credentials_detects_token_and_masks_output_but_allows_placeholder_url(self) -> None:
        fake_token = "ghp_" + ("A" * 36)
        write(self.repo / "wiki" / "sec.md", f"---\nname: S\ndescription: d\nsource: self\n---\n\nhttps://username:password@github.com\n{fake_token}\n")
        write(self.repo / "wiki" / "_index.md", "| [[wiki/valid\\|Valid]] | d | a |\n| [[wiki/sec\\|S]] | d | a |\n")
        git(self.repo, "add", "-A")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "credentials"]
        self.assertEqual(len(issues), 1)
        self.assertNotIn(fake_token, issues[0].format())
        self.assertIn("REDACTED", issues[0].format())

        git(self.repo, "config", "credential.helper", "store")
        issues_cfg = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "credentials"]
        self.assertEqual(len(issues_cfg), 2)

    def test_memory_limits(self) -> None:
        long_entry = "- " + ("字" * 155)
        extra = "\n".join(f"line {i}" for i in range(205))
        write(self.repo / "MEMORY.md", f"{long_entry}\n{extra}\n")
        git(self.repo, "add", "MEMORY.md")
        issues = [i for i in cv.collect_issues(self.repo, "staged") if i.rule == "memory-limit"]
        self.assertEqual(len(issues), 2)

    def test_pre_commit_hook_blocks_invalid_and_allows_valid(self) -> None:
        scripts_dir = self.repo / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        shutil.copy2(Path(__file__).resolve().parent / "check_vault.py", scripts_dir / "check_vault.py")
        hook = self.repo / ".githooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        shutil.copy2(Path(__file__).resolve().parent.parent / ".githooks" / "pre-commit", hook)
        git(self.repo, "config", "--local", "core.hooksPath", ".githooks")
        git(self.repo, "add", "scripts/check_vault.py", ".githooks/pre-commit")
        res_ok = subprocess.run(
            ["git", "-c", f"safe.directory={self.repo.as_posix()}", "-C", str(self.repo), "commit", "-m", "add hook"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(res_ok.returncode, 0, msg=res_ok.stdout + res_ok.stderr)

        write(self.repo / "sources" / "illegal.md", "bad")
        git(self.repo, "add", "sources/illegal.md")
        res_bad = subprocess.run(
            ["git", "-c", f"safe.directory={self.repo.as_posix()}", "-C", str(self.repo), "commit", "-m", "should fail"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertNotEqual(res_bad.returncode, 0)
        self.assertIn("sources-layout", res_bad.stdout + res_bad.stderr)


if __name__ == "__main__":
    unittest.main()
