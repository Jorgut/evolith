import json
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from evidence import envelope, chain_record, verify_chain, GENESIS
import capture

def candidate(n):
    return envelope({"schema_version":1,"event":"tool_start","tool":"Bash","timestamp":"2026-12-09T00:00:00+00:00"},"codex","demo")

class Chain(unittest.TestCase):
    def test_sequence(self):
        a=chain_record(candidate(0))
        b=chain_record(candidate(1),a)
        self.assertEqual(a["previous_sha256"],GENESIS)
        self.assertEqual(b["sequence"],2)
        self.assertEqual(verify_chain([a,b],require_genesis=True),b)
    def test_deleted_and_reordered(self):
        a=chain_record(candidate(0))
        b=chain_record(candidate(1),a)
        c=chain_record(candidate(2),b)
        for rows in ([a,c],[b,a,c],[a,b,b,c],[b,c]):
            with self.assertRaises(ValueError): verify_chain(rows,require_genesis=True)
    def test_rotation_continuity(self):
        with tempfile.TemporaryDirectory() as d:
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                with patch("capture.MAX_LOG_BYTES",1024):
                    for n in range(20): capture.append_metadata(fd,candidate(n))
                    rows=capture.read_log(fd,"metadata.previous.jsonl")+capture.read_log(fd,"metadata.jsonl")
                self.assertEqual(verify_chain(rows,"demo")["sequence"],20)
                self.assertGreater(rows[0]["sequence"],1)
            finally: os.close(fd)
    def test_legacy_refused_without_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/"metadata.jsonl"
            f.write_text(json.dumps(candidate(0))+"\n");f.chmod(0o600)
            before=f.read_bytes()
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                with self.assertRaises(ValueError): capture.append_metadata(fd,candidate(1))
                self.assertEqual(f.read_bytes(),before)
            finally: os.close(fd)
    def test_tail_removal_limitation(self):
        a=chain_record(candidate(0))
        b=chain_record(candidate(1),a)
        self.assertEqual(verify_chain([a],require_genesis=True),a)
        self.assertNotEqual(a["sha256"],b["sha256"])
