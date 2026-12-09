import json
import pathlib
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import host_config

class ConfigTests(unittest.TestCase):
    def test_default_disabled_and_no_writes(self):
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"state"
            config=host_config.preview("claude","demo",path)
            for event in ("PreToolUse","PostToolUse"):
                args=shlex.split(config["hooks"][event][0]["hooks"][0]["command"])
                self.assertNotIn("--enable",args)
                subprocess.run(args,input='{}',text=True,check=True)
            self.assertFalse(path.exists())
    def test_shell_quoting(self):
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"state ' ; $(echo BAD)"
            config=host_config.preview("codex","demo",path,True)
            args=shlex.split(config["hooks"]["PreToolUse"][0]["hooks"][0]["command"])
            self.assertEqual(args[args.index("--state-dir")+1],str(path))
            subprocess.run(args,input=json.dumps({"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":"SECRET"}),text=True,check=True)
            self.assertNotIn("SECRET",(path/"demo"/"metadata.jsonl").read_text())
    def test_reject_project_and_relative_path(self):
        for project,path in [("../bad","/tmp/test"),("demo","relative")]:
            with self.assertRaises(ValueError):
                host_config.preview("claude",project,path)
    def test_doctor_missing(self):
        with patch("host_config.shutil.which",return_value=None):
            result=host_config.probe("codex")
            self.assertFalse(result["installed"])
            self.assertFalse(result["live_hooks_verified"])
    def test_doctor_version_only(self):
        with patch("host_config.shutil.which",return_value="/bin/codex"), patch("host_config.subprocess.run",return_value=subprocess.CompletedProcess([],0,"codex-cli 0.175.0","")):
            result=host_config.probe("codex")
            self.assertTrue(result["matches_tested_version"])
            self.assertFalse(result["live_hooks_verified"])
