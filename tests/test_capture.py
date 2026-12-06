import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
class CaptureTests(unittest.TestCase):
    def run_capture(self, directory, payload, enabled=True, project="alpha", check=True):
        cmd = [sys.executable, str(ROOT / "capture.py"), "--state-dir", directory, "--project", project]
        if enabled:
            cmd.append("--enable")
        return subprocess.run(cmd, input=payload, text=True, check=check, capture_output=True)
    def test_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_capture(d, "{}", False)
            self.assertFalse((pathlib.Path(d)/"alpha"/"metadata.jsonl").exists())
    def test_metadata_only(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_capture(d, json.dumps({"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":"SECRET","session_id":"PRIVATE"}))
            raw = (pathlib.Path(d)/"alpha"/"metadata.jsonl").read_text()
            self.assertNotIn("SECRET", raw)
            self.assertNotIn("PRIVATE", raw)
            self.assertEqual(json.loads(raw)["event"], "tool_start")
    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            for payload in ["not json", "[]", '{"hook_event_name": [], "tool_name": "Bash"}', '{"hook_event_name":"PreToolUse","tool_name":"Unknown"}']:
                self.run_capture(d, payload)
            self.assertFalse((pathlib.Path(d)/"alpha"/"metadata.jsonl").exists())
    def test_project_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            payload = json.dumps({"hook_event_name":"PostToolUse","tool_name":"Read"})
            self.run_capture(d, payload, project="alpha")
            self.run_capture(d, payload, project="beta")
            for name in ("alpha", "beta"):
                lines = (pathlib.Path(d)/name/"metadata.jsonl").read_text().splitlines()
                self.assertEqual(len(lines), 1)
                self.assertEqual(json.loads(lines[0])["event"], "tool_complete")
            self.assertNotEqual(self.run_capture(d, payload, project="../escape", check=False).returncode, 0)
    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            target = root/"target"
            target.mkdir(mode=0o700)
            (root/"alpha").symlink_to(target, target_is_directory=True)
            payload = json.dumps({"hook_event_name":"PreToolUse","tool_name":"Read"})
            self.assertNotEqual(self.run_capture(d, payload, check=False).returncode, 0)
            self.assertFalse((target/"metadata.jsonl").exists())
    def test_public_state_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d).chmod(0o755)
            payload = json.dumps({"hook_event_name":"PreToolUse","tool_name":"Read"})
            self.assertNotEqual(self.run_capture(d, payload, check=False).returncode, 0)
if __name__ == "__main__":
    unittest.main()
