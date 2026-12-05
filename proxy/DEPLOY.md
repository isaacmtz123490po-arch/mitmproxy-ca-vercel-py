# Proxy mitmproxy ya configurado
Variables (secretos, nunca en el repo): MITM_CA_PEM, PROXY_USER, PROXY_PASS, WEB_PASS.

Fly.io:
  fly launch --no-deploy --copy-config
  fly secrets set PROXY_USER=usuario PROXY_PASS=clave WEB_PASS=clave2 MITM_CA_PEM="$(cat mitmproxy-ca.pem)"
  fly deploy
Celular: proxy manual -> <app>.fly.dev puerto 8080, con usuario y clave. Interfaz: https://<app>.fly.dev
Railway/VPS: el mismo Dockerfile; el puerto 8080 debe ser TCP público.
