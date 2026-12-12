import json
import os
import tempfile
import unittest
from pathlib import Path

from freehand.performance_panel import read_journal_timings


class JournalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "log"
        self.log.mkdir()
        self.journal = self.log / "journal.jsonl"

    def write(self, *rows, tail=b""):
        self.journal.write_bytes(b"".join(json.dumps(row).encode() + b"\n" for row in rows) + tail)

    def test_only_selected_fields_and_purposes(self):
        self.write({"kind": "user", "text": "private prompt"},
                   {"kind": "model_call", "ts": 300, "model": "private", "latency_s": 2.5},
                   {"kind": "model_call", "purpose": "title", "latency_s": 8},
                   {"kind": "model_call", "purpose": "compaction", "latency_s": 0},
                   {"kind": "model_call", "latency_s": True})
        self.assertEqual(read_journal_timings(self.root), {"status": "ok", "partial": False, "modelCalls": [
            {"purpose": "response", "durationMs": 2500}, {"purpose": "compaction", "durationMs": None},
            {"purpose": "response", "durationMs": None},
        ]})

    def test_partial_tail_and_bounded_results(self):
        self.write({"kind": "model_call", "latency_s": 1580}, {"kind": "user", "text": "a" * 530_000},
                   *({"kind": "model_call", "latency_s": n} for n in range(1, 35)),
                   tail=b'{"kind":"model_call","latency_s":123}')
        result = read_journal_timings(self.root)
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["partial"])
        self.assertEqual([call["durationMs"] for call in result["modelCalls"]], list(range(5000, 35000, 1000)))

    def test_bad_lines_do_not_hide_a_good_call(self):
        self.journal.write_bytes(b'\xff\n[]\n{"kind":"model_call","latency_s":1.5}\n{"kind":')
        self.assertEqual(read_journal_timings(self.root), {"status": "ok", "partial": True, "modelCalls": [
            {"purpose": "response", "durationMs": 1500},
        ]})

    def test_missing_and_directory_are_unavailable(self):
        unavailable = {"status": "unavailable", "partial": False, "modelCalls": []}
        self.assertEqual(read_journal_timings(self.root), unavailable)
        self.journal.mkdir()
        self.assertEqual(read_journal_timings(self.root), unavailable)

    def test_link_to_another_file_is_refused(self):
        unrelated = self.root / "unrelated.json"
        unrelated.write_bytes(b'{"kind":"model_call","latency_s":9}\n')
        try:
            self.journal.symlink_to(unrelated)
        except OSError:
            try:
                os.link(unrelated, self.journal)
            except OSError:
                self.skipTest("Links unavailable on this filesystem")
            if self.journal.stat().st_nlink == 1:
                self.skipTest("Filesystem reports a single link for a confirmed hard link")
        self.assertEqual(read_journal_timings(self.root)["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
