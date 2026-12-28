# VPS Blueprint

[![Collection checks](https://github.com/softlys/automation-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/softlys/automation-tools/actions/workflows/ci.yml)

Describe localhost applications once and generate first-boot Nginx routing for a new Ubuntu 24.04 VPS. Check the planned routes before sending the file to a provider. Compare an earlier export against the same input in CI.

## Try it offline

Python 3.10+ and the standard library are sufficient.

```sh
python blueprint.py examples/services.json
python blueprint.py examples/services.json --out user-data
python blueprint.py examples/services.json --check user-data
```

```text
api.example.org -> 127.0.0.1:8101
reports.example.org -> 127.0.0.1:8102
2 routes, 1407 bytes of user data
```

The first command only previews. The second refuses to overwrite a file. The last compares exact bytes and returns 0 for a match, 1 for drift and 2 for invalid input or I/O errors. It compares files locally, without inspecting any server.

## From file to VPS

1. Copy [services.json](examples/services.json) to a local file such as `local.json`. Replace the examples with 1–32 ASCII DNS names and integer loopback ports between 1024 and 65535. Run the commands above against the new file.
2. Review the generated cloud-config. It updates the package index, installs Nginx, writes one deferred configuration under `/etc/nginx/conf.d`, tests the configuration and enables and reloads Nginx. Use the complete file, including the first line, as cloud-init user data on a **fresh** Ubuntu 24.04 cloud image that supports the provider's user-data mechanism.
3. Deploy the application processes separately on the configured loopback ports. Check `cloud-init status --wait` and `sudo nginx -t`. A local request such as `curl -H 'Host: api.example.org' http://127.0.0.1/_edge` checks the proxy. Use an application path to verify the upstream.

This is an IPv4 HTTP setup for an isolated environment or a network behind a TLS terminator. It leaves the distribution's default virtual host in place and does not provision certificates, DNS, authentication, firewall policy, accounts, SSH access or application code. Do not send sensitive traffic over plain HTTP. A 502 with a working edge endpoint suggests checking the application process and its port. The generator needs no provider credentials.

## Tests

Run `python -m unittest -v`. The [Linux job](.github/workflows/check.yml) also checks the cloud-init schema and starts a local Nginx process on port 18080 with two disposable upstreams. The [smoke test](examples/check_routes.py) checks hostname selection, path and query forwarding, and the difference between a failed upstream and proxy health. It changes only the listen address of the generated server blocks. A provider boot remains a separate acceptance test.

[Cloud-init modules](https://docs.cloud-init.io/en/latest/reference/modules.html) · [Nginx proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

