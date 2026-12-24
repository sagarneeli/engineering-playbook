import sys

def pod(holder):
    ns = {"holder": "10.0.0.7" if holder else None}
    ip = ns["holder"] or "10.0.0.7"
    print("app starts, pod IP", ip)
    ip_after = ns["holder"] or "10.0.0.8"
    print("app crashes and restarts, pod IP", ip_after, "" if ip == ip_after else "<- peers now point at nothing")

pod(sys.argv[1] == "pause")
