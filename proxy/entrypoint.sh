#!/bin/sh
# Variables requeridas: MITM_CA_PEM (contenido de mitmproxy-ca.pem, con llave), PROXY_USER, PROXY_PASS, WEB_PASS
set -e
mkdir -p /root/.mitmproxy
if [ -n "$MITM_CA_PEM" ]; then
  printf '%s\n' "$MITM_CA_PEM" > /root/.mitmproxy/mitmproxy-ca.pem
  chmod 600 /root/.mitmproxy/mitmproxy-ca.pem
fi
[ -n "$PROXY_USER" ] && [ -n "$PROXY_PASS" ] && [ -n "$WEB_PASS" ] || { echo "Faltan PROXY_USER, PROXY_PASS o WEB_PASS"; exit 1; }
exec mitmweb --listen-host 0.0.0.0 --listen-port 8080 \
  --web-host 0.0.0.0 --web-port 8081 \
  --set proxyauth="$PROXY_USER:$PROXY_PASS" \
  --set web_password="$WEB_PASS" \
  --set confdir=/root/.mitmproxy
