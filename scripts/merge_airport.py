#!/usr/bin/env python3
"""Local-only airport merge for the VPN Gate JP pool.

Run this ON YOUR WINDOWS PC, never on a public server, and never
commit its inputs/outputs to GitHub:

  1. GitHub Actions already generated the JP-only pool and published it
     to GitHub Pages, e.g. https://<user>.github.io/<repo>/vpngate-jp.yaml
     That file contains only public VPN Gate nodes -- no secrets.
  2. This script downloads that JP file, injects YOUR airport
     subscription URL (read from a local file, never committed),
     adds dialer-proxy: "FRONT" -- actually "前置" -- to every JP node,
     and writes a merged Mihomo config for local import only.

Usage (Windows, Python 3.10+ -- no third-party packages):
  python scripts\\merge_airport.py --jp-url https://<user>.github.io/<repo>/vpngate-jp.yaml --airport-url-file airport-url.txt --out merged.yaml

  airport-url.txt: one line, your airport subscription URL, nothing else.
  Keep that file on your PC only. It is in .gitignore -- do NOT push it,
  do NOT paste the URL in chat, do NOT put it in the public repo.

Output merged.yaml is for local import into Clash Verge / Mihomo only.
Do NOT upload it to GitHub Pages: it contains your airport URL in
proxy-providers.airport.url, and anyone with the link could use it.

Chain: PC -> airport node ("前置") -> JP home-broadband node -> website.
Groups: "前置" (airport, url-test), "家宽出口" (JP nodes, url-test),
"总出口" (fallback: 家宽出口 -> 前置 -> REJECT), "节点选择" (select).
"""
import argparse
import re
import sys
import urllib.request

TEMPLATE_HEAD = """mixed-port: 7890
allow-lan: false
mode: rule
log-level: info
ipv6: false
dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  nameserver:
    - https://8.8.8.8/dns-query#家宽出口
    - https://1.1.1.1/dns-query#家宽出口
  default-nameserver:
    - 223.5.5.5

proxy-providers:
  airport:
    type: http
    url: "{airport_url}"
    interval: 86400
    path: ./airport.yaml
    health-check:
      enable: true
      url: "https://1.1.1.1/cdn-cgi/trace"
      expected-status: 200
      interval: 180

proxies:
"""


def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract_proxies(jp_yaml):
    """Return (proxy_blocks, names). proxy_blocks is the raw text under
    proxies: in the JP file, with dialer-proxy added to each node.
    Works textually (stdlib only, no PyYAML) so it also runs on a
    bare Windows Python install."""
    m = re.search(r"^proxies:\n(.*?)^proxy-groups:", jp_yaml, re.M | re.S)
    if not m:
        raise ValueError("could not find proxies: section in JP yaml")
    body = m.group(1)
    # Split on node starts: "  - name: \"...\""
    parts = re.split(r"(?m)^(  - name: )", body)
    # parts[0] is "" (or whitespace before first node); then repeating
    # (marker, rest-of-node) pairs.
    blocks = []
    names = []
    i = 1
    while i + 1 < len(parts) + 1 and i < len(parts):
        marker = parts[i]
        rest = parts[i + 1]
        block = marker + rest
        # Node name is on the first line.
        nm = re.search(r'^\s*- name: "([^"]+)"', block, re.M)
        if nm:
            names.append(nm.group(1))
        block = block.rstrip("\n") + '\n    dialer-proxy: "前置"\n'
        blocks.append(block)
        i += 2
    if not blocks:
        raise ValueError("no JP nodes found in JP yaml")
    return blocks, names


def main():
    ap = argparse.ArgumentParser(description="Merge JP pool + airport front locally.")
    ap.add_argument("--jp-url", default="", help="Pages URL of vpngate-jp.yaml")
    ap.add_argument("--jp-file", default="", help="or read JP yaml from a local file")
    ap.add_argument("--airport-url-file", default="airport-url.txt",
                    help="local file with one line: your airport subscription URL")
    ap.add_argument("--out", default="merged.yaml")
    args = ap.parse_args()

    try:
        with open(args.airport_url_file, encoding="utf-8") as f:
            airport_url = f.read().strip().splitlines()[0].strip()
    except Exception as e:
        print(f"ERROR: cannot read airport URL file {args.airport_url_file}: {e}", file=sys.stderr)
        print("Create it locally with one line: your airport subscription URL.", file=sys.stderr)
        return 1
    if not airport_url.startswith(("http://", "https://")):
        print("ERROR: airport URL must start with http:// or https://", file=sys.stderr)
        return 1

    if args.jp_file:
        jp_yaml = open(args.jp_file, encoding="utf-8").read()
    elif args.jp_url:
        jp_yaml = fetch_text(args.jp_url)
    else:
        print("ERROR: give --jp-url or --jp-file", file=sys.stderr)
        return 1
    blocks, names = extract_proxies(jp_yaml)

    groups = []
    groups.append('  - name: "前置"\n    type: url-test\n    url: "https://1.1.1.1/cdn-cgi/trace"\n'
                  '    expected-status: 200\n    interval: 180\n    tolerance: 80\n    lazy: false\n    use:\n      - airport\n')
    groups.append('  - name: "家宽出口"\n    type: url-test\n    url: "https://1.1.1.1/cdn-cgi/trace"\n'
                  '    expected-status: 200\n    interval: 180\n    tolerance: 80\n    lazy: false\n    proxies:\n'
                  + "".join(f'      - "{n}"\n' for n in names))
    groups.append('  - name: "总出口"\n    type: fallback\n    url: "https://1.1.1.1/cdn-cgi/trace"\n'
                  '    expected-status: 200\n    interval: 180\n    lazy: false\n    proxies:\n'
                  '      - "家宽出口"\n      - "前置"\n      - REJECT\n')
    groups.append('  - name: "节点选择"\n    type: select\n    proxies:\n'
                  '      - "总出口"\n      - "家宽出口"\n      - "前置"\n')

    out = TEMPLATE_HEAD.format(airport_url=airport_url)
    out += "".join(blocks)
    out += "\nproxy-groups:\n" + "\n".join(groups)
    out += "\nrules:\n  - MATCH,节点选择\n"

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"merged {len(names)} JP nodes + airport front -> {args.out}")
    print("Import this file LOCALLY into Clash Verge (as a local profile).")
    print("Do NOT upload it to GitHub: it contains your airport subscription URL.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
