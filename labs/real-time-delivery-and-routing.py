import ipaddress, random, sys

def route(ip):
    table = {"0.0.0.0/0": "internet", "10.0.0.0/8": "corp", "10.1.0.0/16": "cluster", "10.1.2.0/24": "rack-2"}
    hits = [ipaddress.ip_network(n) for n in table if ipaddress.ip_address(ip) in ipaddress.ip_network(n)]
    best = max(hits, key=lambda n: n.prefixlen)
    print(f"{ip:12} matches {[str(h) for h in hits]} -> {table[str(best)]}")

def sfu(n, kbps=1500):
    print(f"{n} people: mesh uplink {kbps*(n-1)/1000:.1f} Mbps each, SFU uplink {kbps/1000:.1f} Mbps each, SFU egress {kbps*n*(n-1)/1000:.0f} Mbps")

def gps():
    random.seed(5)
    road = lambda x: (x, 0.0)
    raw = [(x, random.gauss(0, 8)) for x in range(0, 100, 20)]
    for x, y in raw:
        print(f"raw ({x:3},{y:6.1f})  matched {road(x)}")

c = sys.argv[1]
if c == "route":
    for ip in sys.argv[2:]: route(ip)
elif c == "sfu": sfu(int(sys.argv[2]))
else: gps()
