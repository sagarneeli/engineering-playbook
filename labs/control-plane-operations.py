import sys

def outage():
    desired, pods = 3, ["p1", "p2", "p3"]
    for step, event in enumerate(["ok", "api down", "pod dies", "still down", "api back"]):
        api_up = event not in ("api down", "pod dies", "still down")
        if event == "pod dies":
            pods.remove("p2")
        if api_up and len(pods) < desired:
            pods.append(f"p{step}")
        print(f"{event:11} api_up={api_up!s:5} running={pods}")

def quorum(members, failed):
    need = members // 2 + 1
    print(f"{members} members, {failed} failed: need {need}, have {members-failed} -> {'writes OK' if members-failed >= need else 'NO WRITES'}")

def drain(replicas, nodes, min_available):
    placement = {f"n{i}": replicas // nodes + (i < replicas % nodes) for i in range(nodes)}
    for node, count in placement.items():
        healthy = sum(placement.values())
        allowed = healthy - min_available
        if count > allowed:
            print(f"{node}: evict {max(allowed,0)} of {count}, then wait for replacements ({'can proceed' if allowed > 0 else 'BLOCKED forever'})")
        else:
            print(f"{node}: evict {count}, ok")

c = sys.argv[1]
if c == "outage": outage()
elif c == "quorum": quorum(int(sys.argv[2]), int(sys.argv[3]))
else: drain(*map(int, sys.argv[2:5]))
