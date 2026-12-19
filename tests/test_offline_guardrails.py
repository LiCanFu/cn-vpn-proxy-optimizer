import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

from scripts.verify_ai_nodes import classify_gate4_gemini


ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "cn-vpn-proxy-optimizer"


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        workspace = Path(temporary.name)
        self.home = workspace / "home"
        self.source = workspace / "source"
        self.source.mkdir()
        for name in ("install.sh", "SKILL.md", "README.md", "LICENSE"):
            shutil.copy2(ROOT / name, self.source / name)
        for name in ("scripts", "references"):
            shutil.copytree(ROOT / name, self.source / name)
        self.target = self.home / ".codex" / "skills" / SKILL_NAME
        self.target.parent.mkdir(parents=True)

    def install(self, *flags, **extra_env):
        return subprocess.run(
            ["bash", str(self.source / "install.sh"), *flags],
            env={**os.environ, "HOME": str(self.home), **extra_env},
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_link_backs_up_existing_directory(self):
        self.target.mkdir()
        (self.target / "original.txt").write_text("keep me", encoding="utf-8")
        result = self.install("--link")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.target.is_symlink())
        self.assertEqual(self.target.resolve(), self.source.resolve())
        backups = list(self.target.parent.glob(f"{SKILL_NAME}.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "original.txt").read_text(encoding="utf-8"), "keep me")

    def test_link_failure_restores_existing_directory(self):
        self.target.mkdir()
        original = self.target / "original.txt"
        original.write_text("keep me", encoding="utf-8")
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        fake_ln = bin_dir / "ln"
        fake_ln.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        fake_ln.chmod(0o755)
        result = self.install("--link", PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.target.is_symlink())
        self.assertEqual(original.read_text(encoding="utf-8"), "keep me")
        self.assertEqual(list(self.target.parent.glob(f"{SKILL_NAME}.bak.*")), [])

    def test_same_source_is_preserved_in_both_modes(self):
        self.target.symlink_to(self.source, target_is_directory=True)
        source_skill = (self.source / "SKILL.md").read_bytes()
        for mode in ("--link", "--copy"):
            with self.subTest(mode=mode):
                result = self.install(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("跳过覆盖", result.stdout)
                self.assertTrue(self.target.is_symlink())
                self.assertEqual(self.target.resolve(), self.source.resolve())
                self.assertEqual((self.source / "SKILL.md").read_bytes(), source_skill)

    def test_copy_installs_license_without_following_existing_link(self):
        self.target.mkdir()
        sentinel = self.home / "license-sentinel"
        sentinel.write_bytes(b"keep me")
        (self.target / "LICENSE").symlink_to(sentinel)
        result = self.install("--copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.target / "LICENSE").is_symlink())
        self.assertEqual((self.target / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertEqual(sentinel.read_bytes(), b"keep me")

    def test_agents_only_installs_at_opt_in_path(self):
        result = self.install("--agents", "--link")
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.home / ".agents" / "skills" / SKILL_NAME
        self.assertTrue(target.is_symlink())
        self.assertEqual(target.resolve(), self.source.resolve())
        self.assertFalse(self.target.exists())


class ProbeTests(unittest.TestCase):
    def test_detect_help_exits_before_probe_json(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                result = subprocess.run(
                    [sys.executable, "-B", str(ROOT / "scripts" / "detect_env.py"), flag],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith("usage:"))
                self.assertNotIn('"network"', result.stdout)
                self.assertNotIn("{", result.stdout)

    def test_gate4_gemini_classification(self):
        cases = (
            (0, "400", '{"reason":"API_KEY_INVALID"}', ("pass", "")),
            (0, "400", "API key not valid", ("pass", "")),
            (0, "400", "User location is not supported", ("location_blocked", "gemini_location_blocked")),
            (0, "404", '{"status":"NOT_FOUND"}', ("indeterminate", "gemini_not_found")),
            (28, "000", "", ("indeterminate", "gemini_timeout")),
            (0, "503", "API_KEY_INVALID", ("indeterminate", "gemini_unexpected_http_503")),
        )
        for curl_code, http_code, body, expected in cases:
            with self.subTest(curl_code=curl_code, http_code=http_code, body=body):
                self.assertEqual(classify_gate4_gemini(curl_code, http_code, body), expected)


class DocumentationTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        markdown_files = (ROOT / "SKILL.md", *sorted((ROOT / "references").glob("*.md")))
        for document in markdown_files:
            contents = document.read_text(encoding="utf-8")
            for href in re.findall(r"\]\(<?([^\s)>]+)>?\)", contents):
                link = urlsplit(href)
                if link.scheme or link.netloc:
                    continue
                with self.subTest(document=document.name, href=href):
                    target = document.parent / unquote(link.path) if link.path else document
                    self.assertTrue(target.exists(), f"Missing link target: {target}")
                    if link.fragment and target.suffix == ".md":
                        headings = re.findall(r"^#{1,6} +(.+)$", target.read_text(encoding="utf-8"), re.M)
                        anchors = {
                            re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                            for heading in headings
                        }
                        self.assertIn(unquote(link.fragment), anchors)
