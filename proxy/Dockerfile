FROM python:3.12-slim
RUN pip install --no-cache-dir mitmproxy
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 8080 8081
CMD ["/entrypoint.sh"]
