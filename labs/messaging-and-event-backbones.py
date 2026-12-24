import sys

events = [f"order-{i}" for i in range(1, 7)]

def send(e, buggy):
    return f"EMAIL {e} total=" + ("$0 (bug!)" if buggy else "$49")

def queue():
    q, dlq = list(events), []
    while q:                                  # consume, ack, gone
        print(" ", send(q.pop(0), buggy=True))
    print("bug fixed. messages left to reprocess:", len(q))

def log():
    topic, offsets = list(events), {"email": 0, "analytics": 0}
    def consume(group, buggy=False):
        for e in topic[offsets[group]:]:
            if group == "email":
                print(" ", send(e, buggy))
        offsets[group] = len(topic)
    consume("email", buggy=True)
    consume("analytics")
    print("bug fixed. rewinding only the email group")
    offsets["email"] = 0
    consume("email")
    print("offsets:", offsets)

def partitions(n):
    import zlib
    for key in ["cust-a", "cust-b", "cust-a", "cust-c", "cust-a", "cust-b"]:
        print(f"{key} -> partition {zlib.crc32(key.encode()) % n}")

c = sys.argv[1]
if c == "queue": queue()
elif c == "log": log()
else: partitions(int(sys.argv[2]))
