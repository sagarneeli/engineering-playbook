import sys

def dr(snapshot_every_min, wal, restore_min):
    disaster = 137                                   # minutes since midnight
    last_snapshot = disaster // snapshot_every_min * snapshot_every_min
    rpo = 1 if wal else disaster - last_snapshot
    rto = 10 + 5 + restore_min + 10                  # cluster, manifests, data, verify
    print(f"snapshot every {snapshot_every_min}m, wal={wal}: lose {rpo} min of orders, back in {rto} min")

dr(int(sys.argv[1]), sys.argv[2] == "wal", int(sys.argv[3]))
