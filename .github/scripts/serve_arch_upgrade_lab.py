#!/usr/bin/env python3
"""Serve only the signed lab manifest and its two listed assets on loopback."""
import argparse
import http.server
import json
from pathlib import Path
import re
import ssl

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--cert", required=True)
parser.add_argument("--key", required=True)
args = parser.parse_args()
feed = Path(__file__).resolve().parent / "feed"
manifest = json.loads((feed / "version.json").read_text())
names = {artifact["filename"] for artifact in manifest["downloads"].values()}
if len(names) != 2 or any(not re.fullmatch(r"crossdesk-[a-z0-9.-]+\.pkg\.tar\.zst", n) for n in names):
    raise SystemExit("Refusing to serve an invalid lab manifest")
paths = {"/version.json", *("/" + name for name in names)}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(feed), **kwargs)

    def send_head(self):
        if self.path not in paths:
            self.send_error(404)
            return None
        return super().send_head()


context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain(args.cert, args.key)
with http.server.ThreadingHTTPServer(("127.0.0.1", 8443), Handler) as server:
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()
