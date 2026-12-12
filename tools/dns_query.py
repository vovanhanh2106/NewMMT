"""Hoi DNS proxy cua agent va in ket qua BI CHAN / CHO PHEP (khong can nslookup). In ASCII de console Windows hien thi dung.
    python tools/dns_query.py facebook.com --port 5353        (agent chay thu: scripts\\agent_dev.*)
    python tools/dns_query.py facebook.com                    (agent cai that: cong 53)
Ma thoat: 0 = CHO PHEP, 3 = BI CHAN (NXDOMAIN), 2 = loi upstream, 1 = khong tra loi."""
import argparse, os, random, socket, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "common"), os.path.join(ROOT, "agent")]
from ogk_agent import dnspacket as P

ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--port", type=int, default=53); ap.add_argument("--host", default="127.0.0.1"); a = ap.parse_args()
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3)
try:
    s.sendto(P.build_query(random.randint(1, 65535), a.name, P.A), (a.host, a.port)); d, _ = s.recvfrom(4096)
except OSError as e:
    print(f"{a.name} -> KHONG TRA LOI tu {a.host}:{a.port} ({e}). Agent da chay chua? Dung cong dung chua?"); sys.exit(1)
rc = d[3] & 15
print(a.name, "->", {0: "CHO PHEP (co tra loi)", 3: "BI CHAN (NXDOMAIN)", 2: "LOI UPSTREAM (SERVFAIL - may khong ra Internet?)"}.get(rc, f"rcode {rc}"), [x[0] for x in P.parse_answers(d)[1]] or "")
sys.exit(rc if rc in (2, 3) else 0)
