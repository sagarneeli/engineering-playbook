import sys

def run(loss_at, rtt):
    packets = [(i, "ABC"[i % 3]) for i in range(12)]   # 3 streams, 1 packet per ms
    arrive = {i: i + rtt / 2 + (rtt if i == loss_at else 0) for i, _ in packets}
    for name in ("tcp (one ordered stream)", "quic (independent streams)"):
        done = {}
        for i, s in packets:
            earlier = [j for j, t in packets if j <= i and (name.startswith("tcp") or t == s)]
            done[s] = max(arrive[j] for j in earlier)
        print(f"{name:28}", "  ".join(f"{s} done at {done[s]:.0f}ms" for s in "ABC"))
    print(f"first byte of a request: TCP+TLS1.3 {2*rtt+rtt}ms, QUIC {rtt+rtt}ms")

run(int(sys.argv[1]), int(sys.argv[2]))
