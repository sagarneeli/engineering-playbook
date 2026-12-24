import random, signal, subprocess, sys

def probes(liveness_checks_db):
    restarts, serving = 0, []
    for second in range(12):
        db_up = not 3 <= second <= 8           # database outage
        live = db_up if liveness_checks_db else True
        if not live:
            restarts += 1
        serving.append("y" if db_up else "n")
    print(f"liveness checks db={liveness_checks_db}: in load balancer {''.join(serving)}, restarts={restarts}")

def oom():
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    p.send_signal(signal.SIGKILL)              # what the kernel OOM killer sends
    p.wait()
    print(f"returncode={p.returncode}; a shell or Docker reports 128+{-p.returncode} = {128-p.returncode}")

def canary(weight, error_rate):
    random.seed(4)
    n = int(10_000 * weight)
    errors = sum(random.random() < error_rate for _ in range(n))
    base = 0.01
    verdict = "abort" if errors / n > base * 2 else "promote"
    print(f"weight={weight:.0%} requests={n} errors={errors} ({errors/n:.2%}, baseline {base:.0%}) -> {verdict}; users hurt={errors}")

c = sys.argv[1]
if c == "probes": probes(sys.argv[2] == "yes")
elif c == "oom": oom()
else: canary(float(sys.argv[2]), float(sys.argv[3]))
