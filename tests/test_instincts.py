import json, pathlib, subprocess, sys, tempfile, unittest
CLI_PATH=pathlib.Path(__file__).resolve().parents[1]/"instincts.py"
class CLI(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.state=self.root/"state"
        self.src=self.root/"input.json"
    def runcli(self,*args,project="a",ok=True):
        p=subprocess.run([sys.executable,str(CLI_PATH),"--state-dir",str(self.state),"--project",project,*args],capture_output=True,text=True)
        self.assertEqual(p.returncode,0 if ok else 2,p.stderr)
        return json.loads(p.stdout) if ok else None
    def item(self,n=1):
        return {"id":f"i{n}","domain":"coding","trigger":f"trigger {n}","action":f"action {n}","confidence":0.9}
    def write(self,data):
        self.src.write_text(json.dumps(data))
    def test_roundtrip_review(self):
        self.write([self.item()])
        self.runcli("import",str(self.src))
        self.assertEqual(self.runcli("status"),[])
        self.runcli("import",str(self.src),"--apply")
        self.assertEqual(self.runcli("status")[0]["review"],"pending")
        self.assertEqual(self.runcli("export","--approved-only"),[])
        self.runcli("review","i1","approved","--confirm")
        self.assertEqual(self.runcli("export","--approved-only"),[self.item()])
        self.runcli("review","i1","rejected","--confirm")
        self.assertEqual(self.runcli("export","--approved-only"),[])
    def test_duplicate_atomic(self):
        self.write([self.item(),self.item()])
        self.runcli("import",str(self.src),"--apply",ok=False)
        self.assertEqual(self.runcli("status"),[])
        self.write([self.item()])
        self.runcli("import",str(self.src),"--apply")
        other=dict(self.item(),id="other")
        self.write([other])
        self.runcli("import",str(self.src),"--apply",ok=False)
        self.assertEqual(len(self.runcli("status")),1)
    def test_isolation(self):
        self.write([self.item()])
        self.runcli("import",str(self.src),"--apply")
        self.assertEqual(self.runcli("status",project="b"),[])
        self.runcli("status",project="../escape",ok=False)
    def test_invalid(self):
        for patch in [{"confidence":True},{"confidence":float("nan")},{"confidence":2},{"id":"../bad"},{"action":"bad\nline"},{"review":"approved"},{"action":"a"*2001}]:
            self.write([dict(self.item(),**patch)])
            self.runcli("import",str(self.src),"--apply",ok=False)
        self.src.write_text('[{"id":"a","id":"b"}]')
        self.runcli("import",str(self.src),ok=False)
        self.src.write_text(" "*1048577)
        self.runcli("import",str(self.src),ok=False)
        self.runcli("import","https://example.com",ok=False)
    def test_symlink(self):
        self.write([self.item()])
        link=self.root/"link"
        link.symlink_to(self.src)
        self.runcli("import",str(link),ok=False)
        self.runcli("status")
        (self.state/"b").symlink_to(self.state/"a",target_is_directory=True)
        self.runcli("status",project="b",ok=False)
    def test_evolve_review_gate(self):
        self.write([self.item(n) for n in range(3)])
        self.runcli("import",str(self.src),"--apply")
        self.assertEqual(self.runcli("evolve"),[])
        for n in range(3): self.runcli("review",f"i{n}","approved","--confirm")
        self.assertEqual(self.runcli("evolve")[0]["status"],"proposal_only")
    def test_concurrent_imports(self):
        processes=[]
        for n in range(12):
            src=self.root/f"input-{n}.json"
            src.write_text(json.dumps([self.item(n)]))
            processes.append(subprocess.Popen([sys.executable,str(CLI_PATH),"--state-dir",str(self.state),"--project","a","import",str(src),"--apply"],stdout=subprocess.PIPE,stderr=subprocess.PIPE))
        for p in processes:
            out,err=p.communicate(timeout=20)
            self.assertEqual(p.returncode,0,err)
        self.assertEqual({i["id"] for i in self.runcli("status")},{f"i{n}" for n in range(12)})
    def test_corrupt_store_preserved(self):
        self.runcli("status")
        target=self.state/"a"/"instincts.json"
        for payload in [b"broken",b"[] trailing",b'[{"review":"approved"}]']:
            target.write_bytes(payload)
            target.chmod(0o600)
            self.write([self.item()])
            self.runcli("import",str(self.src),"--apply",ok=False)
            self.assertEqual(target.read_bytes(),payload)
    def test_privacy_boundaries(self):
        self.write([dict(self.item(),secret="PRIVATE_SENTINEL")])
        p=subprocess.run([sys.executable,str(CLI_PATH),"--state-dir",str(self.state),"--project","a","import",str(self.src),"--apply"],capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("PRIVATE_SENTINEL",p.stdout+p.stderr)
        self.assertFalse(self.state.exists())
        self.write([self.item()])
        self.runcli("import",str(self.src),"--apply")
        self.assertEqual((self.state/"a"/"instincts.json").stat().st_mode & 0o777,0o600)
        self.assertEqual(self.runcli("export",project="b"),[])
if __name__=="__main__": unittest.main()

