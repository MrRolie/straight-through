"""Try to open a TCP connection to the model endpoint's host. Exit 0 if it connects, 1 if not."""
import socket
import sys

host = sys.argv[1] if len(sys.argv) > 1 else "api.openai.com"
try:
    socket.create_connection((host, 443), timeout=5).close()
    print(f"reached {host}:443")
    sys.exit(0)
except OSError as e:
    print(f"no route to {host}:443 ({e.__class__.__name__})")
    sys.exit(1)
