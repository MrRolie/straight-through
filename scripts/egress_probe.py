"""Try a TCP connection to an address given as an IP literal (no DNS involved).
Prints one marker line; exit 0 connected, 1 refused or no route, 2 the probe could not run."""
import socket
import sys

try:
    ip = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.readline().strip()
    socket.inet_aton(ip)
except (OSError, IndexError):
    print("EGRESS-PROBE error: no IP literal given")
    sys.exit(2)
try:
    socket.create_connection((ip, 443), timeout=5).close()
    print(f"EGRESS-PROBE connected {ip}:443")
    sys.exit(0)
except OSError as e:
    print(f"EGRESS-PROBE blocked {ip}:443 ({e.__class__.__name__})")
    sys.exit(1)
