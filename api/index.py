"""Genera la CA raíz usando el código REAL de mitmproxy (mitmproxy.certs.CertStore.create_store)."""
import io, os, sys, tempfile, zipfile
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mitmproxy import certs  # noqa: E402


def build_zip(org: str, cn: str, basename: str = "mitmproxy") -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        certs.CertStore.create_store(Path(tmp), basename, 2048, organization=org, cn=cn)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(Path(tmp).iterdir()):
                z.write(f, f.name)
        return buf.getvalue()


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        org = q.get("org", ["mitmproxy"])[0][:64]
        cn = q.get("cn", ["mitmproxy"])[0][:64]
        data = build_zip(org, cn)
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", 'attachment; filename="mitmproxy-ca.zip"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
