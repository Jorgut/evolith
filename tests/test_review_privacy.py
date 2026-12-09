import json, os, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class ReviewPrivacy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.src=self.root/"input.json"
        self.state=self.root/"state"
        self.item={"id":"demo","domain":"coding","trigger":"build error","action":"inspect logs","confidence":0.9}
    def cli(self,*args,ok=True):
        p=subprocess.run([sys.executable,str(ROOT/"instincts.py"),"--state-dir",str(self.state),"--project","demo",*args],capture_output=True,text=True)
        self.assertEqual(p.returncode,0 if ok else 2,p.stderr)
        return json.loads(p.stdout) if ok else p
    def write(self,item):
        self.src.write_text(json.dumps([item]))
    def test_sensitive_import_atomic(self):
        for s in ["password=synthetic123","Bearer "+"X"*20,"ghp_"+"X"*30,"-----BEGIN PRIVATE KEY-----","https://demo:synthetic@invalid.example","demo@example.invalid"]:
            self.write(dict(self.item,action=s))
            p=self.cli("import",str(self.src),"--apply",ok=False)
            self.assertNotIn(s,p.stdout+p.stderr)
            self.assertFalse(self.state.exists())
    def test_review_history_atomic_and_export_clean(self):
        self.write(self.item)
        self.cli("import",str(self.src),"--apply")
        self.cli("review","demo","approved","--confirm")
        self.assertEqual(self.cli("export","--approved-only"),[self.item])
        self.cli("review","demo","rejected","--confirm")
        row=self.cli("status")[0]
        self.assertEqual([x["decision"] for x in row["review_history"]],["approved","rejected"])
        self.assertEqual(row["review_history"][0]["local_uid"],os.getuid())
        self.assertEqual(row["review_history"][1]["previous"],"approved")
    def test_legacy_sensitive_export_blocked(self):
        self.cli("status")
        f=self.state/"demo"/"instincts.json"
        f.write_text(json.dumps([dict(self.item,action="password=synthetic123",review="approved")]))
        f.chmod(0o600)
        before=f.read_bytes()
        self.cli("export",ok=False)
        self.cli("review","demo","approved","--confirm",ok=False)
        self.assertEqual(f.read_bytes(),before)
    def test_history_corruption_rejected(self):
        self.cli("status")
        f=self.state/"demo"/"instincts.json"
        f.write_text(json.dumps([dict(self.item,review="approved",review_history=[])]))
        f.chmod(0o600)
        self.cli("status",ok=False)
    def test_legacy_review_compatible(self):
        self.cli("status")
        f=self.state/"demo"/"instincts.json"
        f.write_text(json.dumps([dict(self.item,review="approved")]))
        f.chmod(0o600)
        self.cli("review","demo","rejected","--confirm")
        self.assertEqual(self.cli("status")[0]["review_history"][0]["previous"],"approved")
