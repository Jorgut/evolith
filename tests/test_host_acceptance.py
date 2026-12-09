import json, pathlib, tempfile, unittest
from unittest.mock import patch
import host_acceptance as h

class Acceptance(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        for name in ("host-a","host-b"):
            p=self.root/name
            p.mkdir(mode=0o700)
            f=p/"metadata.jsonl"
            f.write_text("".join(json.dumps({"schema_version":1,"event":e,"tool":"Bash","timestamp":"2026-12-09T00:00:00+00:00"})+"\n" for e in ("tool_start","tool_complete")))
            f.chmod(0o600)
    def test_fixture_not_certified(self):
        with patch("host_acceptance.probe",return_value={"matches_tested_version":True}):
            r=h.inspect(self.root,"codex")
        self.assertTrue(r["paired_events"])
        self.assertFalse(r["live_hooks_verified"])
    def test_disabled_detected(self):
        (self.root/"host-disabled").mkdir()
        self.assertFalse(h.inspect(self.root,"claude")["disabled_path_absent"])
    def test_extra_fields_rejected(self):
        p=self.root/"host-a"/"metadata.jsonl"
        p.write_text('{"secret":"synthetic"}\n')
        with self.assertRaises(ValueError): h.inspect(self.root,"claude")
    def test_symlink_rejected(self):
        p=self.root/"host-a"/"metadata.jsonl"
        p.unlink()
        p.symlink_to(self.root/"host-b"/"metadata.jsonl")
        with self.assertRaises(OSError): h.inspect(self.root,"claude")
    def test_store_flow(self):
        self.assertTrue(h.exercise_store())
