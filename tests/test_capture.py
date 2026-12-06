import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
class CaptureTests(unittest.TestCase):
    def run_capture(self, directory, payload, enabled=True):
        cmd = [sys.executable, str(ROOT / "capture.py"), "--state-dir", directory]
        if enabled:
            cmd.append("--enable")
        subprocess.run(cmd, input=payload, text=True, check=True)
    def test_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_capture(d, "{}", False)
            self.assertFalse((pathlib.Path(d)/"metadata.jsonl").exists())
    def test_metadata_only(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_capture(d, json.dumps({"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":"SECRET","session_id":"PRIVATE"}))
            raw = (pathlib.Path(d)/"metadata.jsonl").read_text()
            self.assertNotIn("SECRET", raw)
            self.assertNotIn("PRIVATE", raw)
            self.assertEqual(json.loads(raw)["event"], "tool_start")
    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            for payload in ["not json", "[]", '{"hook_event_name": [], "tool_name": "Bash"}', '{"hook_event_name":"PreToolUse","tool_name":"Unknown"}']:
                self.run_capture(d, payload)
            self.assertFalse((pathlib.Path(d)/"metadata.jsonl").exists())
if __name__ == "__main__":
    unittest.main()
