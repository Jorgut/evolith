import json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class HostFixtures(unittest.TestCase):
    def capture(self, root, host, project, data, enabled=True):
        cmd=[sys.executable,str(ROOT/"capture.py"),"--host",host,"--project",project,"--state-dir",str(root)]
        if enabled: cmd.append("--enable")
        return subprocess.run(cmd,input=json.dumps(data),text=True,capture_output=True,check=True)
    def test_codex_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for event in ("PreToolUse","PostToolUse"):
                p=self.capture(root,"codex","a",{"hook_event_name":event,"tool_name":"exec_command","tool_input":{"command":"PRIVATE_SENTINEL"},"session_id":"SECRET"})
                self.assertEqual(p.stdout+p.stderr,"")
            rows=[json.loads(x) for x in (root/"a"/"metadata.jsonl").read_text().splitlines()]
            self.assertEqual([x["event"] for x in rows],["tool_start","tool_complete"])
            for row in rows:
                self.assertEqual(set(row),{"schema_version","event","tool","timestamp","host","project","sha256","sequence","previous_sha256"})
                self.assertEqual(row["tool"],"Bash")
    def test_unknown_and_disabled(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            self.capture(root,"codex","a",{"hook_event_name":"PreToolUse","tool_name":"PRIVATE_SENTINEL"})
            self.capture(root,"codex","a",{"hook_event_name":"PreToolUse","tool_name":"exec_command"},False)
            self.assertFalse((root/"a").exists())
    def test_cross_host_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            self.capture(root,"claude","a",{"hook_event_name":"PreToolUse","tool_name":"Read"})
            self.capture(root,"codex","b",{"hook_event_name":"PostToolUse","tool_name":"apply_patch"})
            self.assertEqual(json.loads((root/"a"/"metadata.jsonl").read_text())["tool"],"Read")
            self.assertEqual(json.loads((root/"b"/"metadata.jsonl").read_text())["tool"],"Edit")
