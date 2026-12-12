import codecs
import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "desktop" / "scripts" / "migrate-t3.py"
PROVIDER = "acpRegistry_freehand"
ORIGINAL = (
    '{\r\n\t"theme" : "café", "number": 900719925474099312345, "escaped": "\\u2713",\r\n'
    '\t"providerInstances": {\r\n'
    '\t  "another": {"config": {"commandPath": "legacy.exe", "commandArgs": ["keep"]}},\r\n'
    '\t  "acpRegistry_freehand": {"driver":"acpRegistry", "enabled":false, "displayName":"Existing",\r\n'
    '\t    "config": { "source" : "local", "commandPath" : "legacy.exe",\r\n'
    '\t      "command\\u0041rgs" : ["-I", "old bridge.py"], "env": {"EXAMPLE":"reserved"},\r\n'
    '\t      "customModels": [{"id":"existing"}] } }\r\n\t}\r\n}\r\n'
)


class MigrationTest(unittest.TestCase):
    def setUp(self):
        # Keep the fixture on the checkout volume; Windows TEMP can be a network share.
        temporary = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent, prefix="desktop_migrate_fixture_")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.settings = self.root / "userdata" / "settings.json"
        self.settings.parent.mkdir()
        self.original = codecs.BOM_UTF8 + ORIGINAL.encode("utf-8")
        self.settings.write_bytes(self.original)
        self.install = self.root / "Freehand Community"
        self.launcher = self.install / "resources" / "freehand" / "freehand-acp.exe"
        self.launcher.parent.mkdir(parents=True)
        self.launcher.touch()
        self.launcher.with_name("freehand.exe").touch()

    def cli(self, *flags):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--settings", str(self.settings), "--install-dir", str(self.install), *flags],
            cwd=self.root, capture_output=True, text=True, check=False,
        )

    def assert_only_settings(self):
        self.assertEqual(list(self.settings.parent.iterdir()), [self.settings])

    def backups(self):
        return list(self.settings.parent.glob("settings.json.pre-freehand-*.bak"))

    def test_dry_run_writes_nothing(self):
        result = self.cli("--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(self.launcher), result.stdout)
        self.assertNotIn("old bridge.py", result.stdout)
        self.assertEqual(self.settings.read_bytes(), self.original)
        self.assert_only_settings()

    def test_apply_preserves_other_bytes_and_repeat_creates_no_backup(self):
        result = self.cli("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = ORIGINAL.replace('"commandPath" : "legacy.exe"',
                                    '"commandPath" : ' + json.dumps(str(self.launcher), ensure_ascii=False))
        expected = expected.replace('["-I", "old bridge.py"]', '[]')
        self.assertEqual(self.settings.read_bytes(), codecs.BOM_UTF8 + expected.encode("utf-8"))
        (backup,) = self.backups()
        self.assertEqual(backup.read_bytes(), self.original)
        self.assertIn(str(backup), result.stdout)
        before = self.settings.stat().st_mtime_ns
        result = self.cli("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Already configured", result.stdout)
        self.assertEqual(self.settings.stat().st_mtime_ns, before)
        self.assertCountEqual(self.settings.parent.iterdir(), [self.settings, backup])

    def test_unsafe_input_does_not_write(self):
        cases = (
            (self.original, (), "--apply"),
            (self.original, ("--apply", "--provider-id", "missing"), "Local ACP command"),
            (b'{"providerInstances":', ("--apply",), "Migration failed"),
            (self.original.replace(b'"local"', b'"registry"'), ("--apply",), "Local ACP command"),
            (self.original.replace(b'"driver":"acpRegistry"', b'"driver":"other"'), ("--apply",), "Local ACP command"),
            (self.original.replace(b'"source" : "local"', b'"source" : "local", "source" : "local"'),
             ("--apply",), "duplicate keys"),
        )
        for original, flags, message in cases:
            with self.subTest(message=message):
                self.settings.write_bytes(original)
                result = self.cli(*flags)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(self.settings.read_bytes(), original)
                self.assert_only_settings()

    def test_missing_executable_does_not_write(self):
        self.launcher.unlink()
        result = self.cli("--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("freehand-acp.exe", result.stderr)
        self.assertEqual(self.settings.read_bytes(), self.original)
        self.assert_only_settings()

    def test_concurrent_edit_and_failed_replace_leave_backup_and_no_stage(self):
        migrate = runpy.run_path(str(SCRIPT))["migrate"]
        external = self.original + b" "
        write_copy = migrate.__globals__["write_copy"]

        def write_after_stage(directory, prefix, suffix, contents):
            staged = write_copy(directory, prefix, suffix, contents)
            if suffix == ".tmp":
                self.settings.write_bytes(external)
            return staged

        with contextlib.redirect_stdout(io.StringIO()):
            with patch.dict(migrate.__globals__, write_copy=write_after_stage):
                with self.assertRaisesRegex(ValueError, "changed during migration"):
                    migrate(self.settings, self.install, PROVIDER, False)
            self.assertEqual(self.settings.read_bytes(), external)
            with patch("os.replace", side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    migrate(self.settings, self.install, PROVIDER, False)
        self.assertEqual(self.settings.read_bytes(), external)
        self.assertCountEqual([path.read_bytes() for path in self.backups()], [self.original, external])
        self.assertCountEqual(self.settings.parent.iterdir(), [self.settings, *self.backups()])


if __name__ == "__main__":
    unittest.main()
