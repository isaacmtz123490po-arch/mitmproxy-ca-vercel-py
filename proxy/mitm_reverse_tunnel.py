#!/usr/bin/env python3
"""Maintain a private reverse SSH tunnel to a local mitmproxy listener.

The remote forwarded port binds to 127.0.0.1 on the SSH server by default,
so it is not directly reachable from the public Internet.
"""

import argparse
import signal
import subprocess
import sys
import time
from pathlib import Path

stopping = False


def stop(_signum, _frame):
    global stopping
    stopping = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ssh_target", help="SSH destination, e.g. user@your-server")
    parser.add_argument("--key", required=True, help="Path to your SSH private key")
    parser.add_argument("--local-host", default="127.0.0.1", help="Host where mitmproxy listens (default: 127.0.0.1)")
    parser.add_argument("--local-port", type=int, default=8080, help="Local mitmproxy port (default: 8080)")
    parser.add_argument("--remote-port", type=int, default=18080, help="Port bound on the SSH server's localhost (default: 18080)")
    parser.add_argument("--expose", action="store_true", help="Bind the remote port on 0.0.0.0 so your phone can reach it. Requires --auth-enabled")
    parser.add_argument("--auth-enabled", action="store_true", help="Confirm mitmproxy runs with --proxyauth")
    args = parser.parse_args()

    if args.expose and not args.auth_enabled:
        parser.error("--expose needs --auth-enabled: start mitmproxy with --proxyauth user:password first")
    bind = "0.0.0.0" if args.expose else "127.0.0.1"

    key = Path(args.key).expanduser()
    if not key.is_file():
        parser.error(f"SSH key not found: {key}")
    if not (1 <= args.local_port <= 65535 and 1 <= args.remote_port <= 65535):
        parser.error("Ports must be between 1 and 65535")

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    delay = 2

    while not stopping:
        forward = f"{bind}:{args.remote_port}:{args.local_host}:{args.local_port}"
        cmd = [
            "ssh", "-N", "-T",
            "-i", str(key),
            "-o", "BatchMode=yes",
            "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=3",
            "-o", "StrictHostKeyChecking=yes",
            "-R", forward,
            args.ssh_target,
        ]
        print(f"Connecting reverse tunnel: server localhost:{args.remote_port} -> {args.local_host}:{args.local_port}", flush=True)
        try:
            proc = subprocess.Popen(cmd)
            while proc.poll() is None and not stopping:
                time.sleep(0.5)
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        except FileNotFoundError:
            print("Error: OpenSSH client 'ssh' was not found.", file=sys.stderr)
            return 2
        except OSError as exc:
            print(f"SSH launch error: {exc}", file=sys.stderr)

        if not stopping:
            print(f"Tunnel ended; reconnecting in {delay}s.", flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 60)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
