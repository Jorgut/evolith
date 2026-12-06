import pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
class Branding(unittest.TestCase):
    def test_version(self):
        self.assertEqual(subprocess.check_output([sys.executable,str(ROOT/"evolith.py"),"--version"],text=True).strip(),"Evolith 0.1.0-alpha.1")
    def test_icon_exists(self):
        raw=(ROOT/"docs/branding/evolith.webp").read_bytes()
        self.assertEqual(raw[:4],b"RIFF")
        self.assertEqual(raw[8:12],b"WEBP")
