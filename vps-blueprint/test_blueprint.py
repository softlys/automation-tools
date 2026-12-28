from pathlib import Path
import tempfile
import json
import unittest
from blueprint import main, render, services

class Tests(unittest.TestCase):
    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):
            services('{"web.example.org":8000,"WEB.example.org":8001}')

    def test_inputs(self):
        for name in ("host", "a..com", "h.example;}", "x.io\n", "*.org", "127.0.0.1",
                     "-h.org", "foo/.org", "a"*64+".org", "ftp://foo.org"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                services(json.dumps({name:8000}))

    def test_ports(self):
        for p in (False, 99, 65536, 1024.0, "8100", None):
            with self.assertRaises(ValueError):
                services(json.dumps({"a.io":p}))

    def test_size(self):
        for raw in ("[]", "{}", "bad", json.dumps({f"a{i}.org":8100 for i in range(33)})):
            with self.assertRaises(ValueError):
                services(raw)

    def test_stable(self):
        self.assertEqual(render(services('{"b.io":1024,"A.io":65535}')),
                         render(services('{"a.io":65535,"b.io":1024}')))

    def test_first_boot(self):
        raw = render(services(Path("examples/services.json").read_text()))
        self.assertTrue(raw.startswith("#cloud-config\n"))
        doc = json.loads(raw.split("\n",1)[1])
        cfg = doc["write_files"][0]
        self.assertTrue(cfg["defer"])
        self.assertEqual(cfg["content"].count("proxy_pass http://127.0.0.1:"), 2)
        self.assertIn("nginx -t &&", doc["runcmd"][0][-1])

    def test_drift_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"user-data"
            run = lambda op: main(["examples/services.json",op,str(path)])
            self.assertEqual(run("--out"), 0)
            self.assertEqual(run("--check"), 0)
            path.write_bytes(b"edited")
            self.assertEqual(run("--check"), 1)
            self.assertEqual(run("--out"), 2)
            self.assertEqual(path.read_bytes(),b"edited")

if __name__ == "__main__":
    unittest.main()

