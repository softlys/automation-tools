"""Produce a first-boot Nginx router for a fresh Ubuntu VPS."""
import argparse
import json
from pathlib import Path
import re
import sys

LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")

def services(text):
    def unique(pairs):
        result = {}
        for key, port in pairs:
            name = key.lower()
            if name in result:
                raise ValueError("duplicate hostname")
            result[name] = port
        return result

    data = json.loads(text, object_pairs_hook=unique)
    if not isinstance(data, dict) or not 1 <= len(data) <= 32:
        raise ValueError("provide a JSON object with 1 to 32 hostnames")
    for host, port in data.items():
        labels = host.split(".")
        if (len(host) > 253 or len(labels) < 2 or not labels[-1].isalpha()
                or not all(LABEL.fullmatch(s) for s in labels)):
            raise ValueError("use an ASCII DNS hostname with no scheme, path or wildcard")
        if type(port) is not int or not 1024 <= port <= 65535:
            raise ValueError("upstream port must be an integer from 1024 to 65535")
    return dict(sorted(data.items()))

def virtual_host(host, port):
    return f"""server {{
    listen 80;
    server_name {host};

    location = /_edge {{
        default_type text/plain;
        return 200 "edge ready\\n";
    }}

    location / {{
        proxy_pass http://127.0.0.1:{port};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 3s;
        proxy_read_timeout 30s;
    }}
}}
"""

def render(mapping):
    conf = "\n".join(virtual_host(h, p) for h, p in mapping.items())
    doc = {
        "package_update": True,
        "packages": ["nginx"],
        "write_files": [{
            "path": "/etc/nginx/conf.d/blueprint.conf",
            "owner": "root:root", "permissions": "0644",
            "defer": True, "content": conf
        }],
        "runcmd": [["sh", "-ec",
                    "nginx -t && systemctl enable --now nginx && systemctl reload nginx"]]
    }
    return "#cloud-config\n" + json.dumps(doc, indent=2) + "\n"

def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("services", type=Path)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--out", type=Path, help="write a new cloud-init user-data file")
    group.add_argument("--check", type=Path, help="compare an earlier build")
    args = cli.parse_args(argv)
    try:
        hosts = services(args.services.read_text(encoding="utf-8"))
        artifact = render(hosts).encode("utf-8")
        if args.out:
            with args.out.open("xb") as f:
                f.write(artifact)
        elif args.check:
            if args.check.read_bytes() != artifact:
                print("configuration drift", file=sys.stderr)
                return 1
            print("configuration matches")
        else:
            for name, port in hosts.items():
                print(f"{name} -> 127.0.0.1:{port}")
            print(f"{len(hosts)} routes, {len(artifact)} bytes of user data")
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())

