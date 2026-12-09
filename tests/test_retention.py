import concurrent.futures
import json
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch
import capture

def event(n):
    return {"schema_version":1,"event":"tool_start","tool":"Bash","timestamp":str(n)}

class Retention(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
        self.addCleanup(os.close,self.fd)
    def test_rotation_bound(self):
        with patch("capture.MAX_LOG_BYTES",512):
            for n in range(100): capture.append_metadata(self.fd,event(n))
        paths=[self.root/"metadata.jsonl",self.root/"metadata.previous.jsonl"]
        for p in paths:
            self.assertLessEqual(p.stat().st_size,512)
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            for line in p.read_text().splitlines(): self.assertEqual(json.loads(line)["tool"],"Bash")
        self.assertEqual(json.loads(paths[0].read_text().splitlines()[-1])["timestamp"],"99")
    def test_parallel_append(self):
        def append(n):
            capture.append_metadata(self.fd,event(n))
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(append,range(100)))
        rows=[json.loads(x) for x in (self.root/"metadata.jsonl").read_text().splitlines()]
        self.assertEqual({r["timestamp"] for r in rows},{str(n) for n in range(100)})
        self.assertEqual(len(rows),100)
    def test_unsafe_archive(self):
        target=self.root/"target"
        target.write_text("keep")
        (self.root/"metadata.previous.jsonl").symlink_to(target)
        with self.assertRaises(OSError): capture.append_metadata(self.fd,event(1))
        self.assertEqual(target.read_text(),"keep")
    def test_oversized_legacy_preserved(self):
        p=self.root/"metadata.jsonl"
        p.write_bytes(b"x"*513)
        p.chmod(0o600)
        with patch("capture.MAX_LOG_BYTES",512):
            with self.assertRaises(OSError): capture.append_metadata(self.fd,event(1))
        self.assertEqual(p.read_bytes(),b"x"*513)
    def test_unsafe_lock(self):
        target=self.root/"target"
        target.write_text("keep")
        (self.root/".metadata.lock").symlink_to(target)
        with self.assertRaises(OSError): capture.append_metadata(self.fd,event(1))
        self.assertEqual(target.read_text(),"keep")
