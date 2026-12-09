import copy
import json
import pathlib
import tempfile
import unittest
from evidence import envelope, validate, digest, unique
from host_acceptance import read_records

class Evidence(unittest.TestCase):
    def setUp(self):
        self.base={"schema_version":1,"event":"tool_start","tool":"Bash","timestamp":"2026-12-09T00:00:00+00:00"}
        self.row=envelope(self.base,"codex","demo")
    def test_checksum_and_legacy(self):
        self.assertEqual(validate(self.row,"demo","codex"),"checksum_valid_origin_unverified")
        self.assertEqual(validate(self.base),"legacy_unverified")
    def test_modified_record_rejected(self):
        row=dict(self.row,tool="Read")
        with self.assertRaises(ValueError): validate(row)
    def test_scope_rejected_even_with_new_digest(self):
        row=dict(self.row,project="other")
        row["sha256"]=digest(row)
        with self.assertRaises(ValueError): validate(row,"demo","codex")
        with self.assertRaises(ValueError): validate(self.row,"demo","claude")
    def test_forgery_not_authenticated(self):
        row=dict(self.row,tool="Read")
        row["sha256"]=digest(row)
        self.assertEqual(validate(row),"checksum_valid_origin_unverified")
    def test_extra_and_duplicate_fields(self):
        with self.assertRaises(ValueError): validate(dict(self.row,raw="SECRET"))
        with self.assertRaises(ValueError): json.loads('{"host":"a","host":"b"}',object_pairs_hook=unique)
    def test_reader_detects_modified_file(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            p=root/"demo";p.mkdir(mode=0o700)
            f=p/"metadata.jsonl"
            f.write_text(json.dumps(self.row)+"\n");f.chmod(0o600)
            self.assertEqual(read_records(root,"demo","codex"),[self.row])
            f.write_text(json.dumps(dict(self.row,event="tool_complete"))+"\n")
            with self.assertRaises(ValueError): read_records(root,"demo","codex")
