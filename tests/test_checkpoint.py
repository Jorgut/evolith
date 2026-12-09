import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from evidence import envelope,chain_record
from checkpoint import create_checkpoint,compare
import capture
ROOT=pathlib.Path(__file__).resolve().parents[1]

def chain(n=4,tool="Bash"):
    rows=[]
    for i in range(n):
        row=envelope({"schema_version":1,"event":"tool_start","tool":tool,"timestamp":"2026-12-09T00:00:00+00:00"},"codex","demo")
        rows.append(chain_record(row,rows[-1] if rows else None))
    return rows

class Checkpoint(unittest.TestCase):
    def test_tail_deletion(self):
        rows=chain()
        cp=create_checkpoint(rows,"demo")
        self.assertEqual(compare(rows[:-1],"demo",cp),"rollback_or_missing")
        self.assertEqual(compare([],"demo",cp),"rollback_or_missing")
    def test_replacement(self):
        rows=chain()
        self.assertEqual(compare(chain(tool="Read"),"demo",create_checkpoint(rows,"demo")),"checkpoint_mismatch")
    def test_append(self):
        rows=chain()
        cp=create_checkpoint(rows[:2],"demo")
        self.assertEqual(compare(rows,"demo",cp),"checkpoint_matched")
    def test_retained_boundary(self):
        rows=chain()
        cp=create_checkpoint(rows[:2],"demo")
        self.assertEqual(compare(rows[2:],"demo",cp),"checkpoint_matched")
        self.assertEqual(compare(rows[3:],"demo",cp),"checkpoint_outside_retention")
    def test_invalid_scope(self):
        rows=chain()
        cp=create_checkpoint(rows,"demo")
        with self.assertRaises(ValueError): compare(rows,"other",cp)
        with self.assertRaises(ValueError): compare(rows,"demo",dict(cp,sequence=True))
    def test_cli_snapshot_and_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            state=root/"state";state.mkdir(mode=0o700)
            project=state/"demo";project.mkdir(mode=0o700)
            fd=os.open(project,os.O_RDONLY|os.O_DIRECTORY)
            try:
                for row in chain():
                    candidate=envelope({k:row[k] for k in ("schema_version","event","tool","timestamp")},"codex","demo")
                    capture.append_metadata(fd,candidate)
            finally: os.close(fd)
            log=project/"metadata.jsonl"
            before=log.read_bytes()
            cmd=[sys.executable,str(ROOT/"checkpoint.py"),"--state-dir",str(state),"--project","demo"]
            out=subprocess.check_output(cmd+["export"])
            cp=root/"checkpoint.json";cp.write_bytes(out);cp.chmod(0o600)
            result=subprocess.run(cmd+["verify",str(cp)],capture_output=True,check=True)
            self.assertEqual(json.loads(result.stdout)["status"],"checkpoint_matched")
            self.assertEqual(log.read_bytes(),before)
            log.write_bytes(b"\n".join(before.splitlines()[:-1])+b"\n")
            result=subprocess.run(cmd+["verify",str(cp)],capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertEqual(json.loads(result.stdout)["status"],"rollback_or_missing")
