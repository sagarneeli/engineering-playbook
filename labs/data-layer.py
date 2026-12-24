import hashlib, sqlite3, sys, time

def index():
    db = sqlite3.connect(":memory:")
    db.execute("create table orders(id integer primary key, email text, total int)")
    db.executemany("insert into orders(email,total) values(?,?)",
                   ((f"u{i}@x.io", i % 500) for i in range(300_000)))
    q = "select * from orders where email='u299999@x.io'"
    def run(label):
        plan = db.execute("explain query plan " + q).fetchone()[-1]
        t = time.perf_counter()
        for _ in range(20):
            db.execute(q).fetchall()
        print(f"{label:9} {(time.perf_counter()-t)*50:8.3f} ms   plan: {plan}")
    run("no index")
    db.execute("create index i_email on orders(email)")
    run("indexed")

def bloom(bits_per_item, hashes=7):
    n = 10_000
    m = n * bits_per_item
    filt = bytearray(m)
    def slots(key):
        for i in range(hashes):
            yield int.from_bytes(hashlib.sha256(f"{i}:{key}".encode()).digest()[:8], "big") % m
    for i in range(n):
        for s in slots(f"user{i}"):
            filt[s] = 1
    missed = sum(not all(filt[s] for s in slots(f"user{i}")) for i in range(n))
    false_pos = sum(all(filt[s] for s in slots(f"ghost{i}")) for i in range(n))
    print(f"{bits_per_item} bits/item: false negatives={missed}  false positives={false_pos/n:.2%}")

def pitr():
    base = {1: "alice", 2: "bob"}                      # nightly backup
    wal = [(10, "insert", 3, "carol"), (20, "insert", 4, "dan"),
           (30, "delete_all", None, None),             # the bad DELETE
           (40, "insert", 5, "erin")]                  # written after the mistake
    def replay(until):
        rows = dict(base)
        for t, op, key, val in wal:
            if t >= until:
                break
            if op == "insert":
                rows[key] = val
            else:
                rows.clear()
        return rows
    print("backup only     :", base)
    print("replay to t=30  :", replay(30))
    print("replay to latest:", replay(999))

cmd = sys.argv[1]
if cmd == "index": index()
elif cmd == "bloom": bloom(int(sys.argv[2]))
else: pitr()
