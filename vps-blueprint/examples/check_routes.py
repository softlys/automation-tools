"""Exercise the actual generated server blocks with ephemeral local HTTP servers."""
import http.client
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"{self.server.server_port} {self.path}".encode())

def probe(host, path, status, expected):
    c = http.client.HTTPConnection("127.0.0.1",18080,timeout=5)
    try:
        c.request("GET",path,headers={"Host":host})
        r=c.getresponse()
        data=r.read().decode()
        if r.status != status or expected not in data:
            raise RuntimeError((r.status,data))
        print(host, path, r.status, expected)
    finally:
        c.close()

def check():
    doc=json.loads(Path("user-data").read_text().split("\n",1)[1])
    blocks=doc["write_files"][0]["content"].replace("listen 80;", "listen 127.0.0.1:18080;")
    with tempfile.TemporaryDirectory() as root:
        cfg=Path(root)/"nginx.conf"
        cfg.write_text(f"pid {root}/pid; error_log stderr; events {{}} http {{ access_log off; "+blocks+"}")
        command=["nginx","-p",root+"/","-c",str(cfg)]
        subprocess.run(command+["-t"],check=True)
        with ThreadingHTTPServer(("127.0.0.1",8101),Handler) as a, ThreadingHTTPServer(("127.0.0.1",8102),Handler) as b:
            for server in (a,b):
                threading.Thread(target=server.serve_forever,daemon=True).start()
            proc=subprocess.Popen(command+["-g","daemon off;"])
            try:
                for i in range(50):
                    try:
                        probe("api.example.org","/_edge",200,"edge ready")
                        break
                    except ConnectionRefusedError:
                        time.sleep(.1)
                else:
                    raise RuntimeError("Nginx did not start")
                probe("api.example.org","/status?q=1",200,"8101 /status?q=1")
                probe("reports.example.org","/daily",200,"8102 /daily")
                b.shutdown()
                b.server_close()
                probe("reports.example.org","/daily",502,"Bad Gateway")
                probe("reports.example.org","/_edge",200,"edge ready")
                a.shutdown()
            finally:
                proc.terminate()
                proc.wait(timeout=10)
if __name__=="__main__":
    check()

