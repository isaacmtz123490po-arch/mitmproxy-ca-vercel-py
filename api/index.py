"""Generador de CA raíz con el código real de mitmproxy (mitmproxy.certs).
GET /          -> formulario para personalizar la CA
GET /?download=1&org=..&cn=..&key_size=..&days=..&basename=..&formats=pem,cer,p12,dhparam
"""
import datetime, html, io, os, re, sys, tempfile, zipfile
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mitmproxy import certs  # noqa: E402

KEY_SIZES = (2048, 3072, 4096)
FORMATS = {
    "pem": ("ca.pem", "ca-cert.pem"),   # llave+cert / solo cert
    "cer": ("ca-cert.cer",),
    "p12": ("ca.p12", "ca-cert.p12"),
    "dhparam": ("dhparam.pem",),
}


def build_zip(org, cn, key_size, days, basename, formats):
    old = certs.CA_EXPIRY
    certs.CA_EXPIRY = datetime.timedelta(days=days)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            certs.CertStore.create_store(Path(tmp), basename, key_size, organization=org, cn=cn)
            wanted = {f"{basename}-{s}" for f in formats for s in FORMATS[f]}
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for p in sorted(Path(tmp).iterdir()):
                    if p.name in wanted:
                        z.write(p, p.name)
            return buf.getvalue()
    finally:
        certs.CA_EXPIRY = old


FORM = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Generador de CA raíz</title>
<style>body{font:16px system-ui;max-width:520px;margin:30px auto;padding:0 16px}
label{display:block;margin:14px 0 4px;font-weight:600}input,select{width:100%;padding:8px;box-sizing:border-box}
button{margin-top:20px;padding:10px 18px;font-size:16px}.f label{display:inline;font-weight:400;margin-right:12px}
.f input{width:auto}small{color:#666}</style>
<h2>Generador de CA raíz (mitmproxy)</h2>
<form method=get><input type=hidden name=download value=1>
<label>Organización</label><input name=org value="mitmproxy">
<label>Nombre común (CN)</label><input name=cn value="mitmproxy">
<label>Prefijo de archivos</label><input name=basename value="mitmproxy">
<label>Tamaño de llave RSA</label><select name=key_size><option>2048<option>3072<option>4096</select>
<label>Vigencia (días)</label><input type=number name=days min=1 max=7300 value=3650>
<label>Formatos</label><div class=f>
<input type=checkbox name=formats value=pem checked>PEM
<input type=checkbox name=formats value=cer checked>CER
<input type=checkbox name=formats value=p12 checked>P12
<input type=checkbox name=formats value=dhparam>dhparam</div>
<button>Generar y descargar zip</button></form>
<p><small>La llave privada se genera al momento y no se guarda en el servidor.</small></p>"""


def clean(v, default, n=64):
    v = (v or default).strip()[:n] or default
    return v


class handler(BaseHTTPRequestHandler):
    def _send(self, code, ctype, body, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        g = lambda k, d="": q.get(k, [d])[0]
        if not g("download"):
            return self._send(200, "text/html; charset=utf-8", FORM.encode())
        try:
            key_size = int(g("key_size", "2048"))
            days = int(g("days", "3650"))
            assert key_size in KEY_SIZES and 1 <= days <= 7300
        except Exception:
            return self._send(400, "text/plain; charset=utf-8", b"key_size debe ser 2048/3072/4096 y days entre 1 y 7300")
        basename = re.sub(r"[^A-Za-z0-9_-]", "", clean(g("basename"), "mitmproxy", 32)) or "mitmproxy"
        formats = [f for f in (q.get("formats") or ["pem", "cer", "p12"]) if f in FORMATS]
        if not formats:
            return self._send(400, "text/plain; charset=utf-8", b"elige al menos un formato")
        data = build_zip(clean(g("org"), "mitmproxy"), clean(g("cn"), "mitmproxy"), key_size, days, basename, formats)
        self._send(200, "application/zip", data, {"Content-Disposition": f'attachment; filename="{basename}-ca.zip"'})
