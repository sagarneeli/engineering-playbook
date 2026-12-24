import json, sys, urllib.request

def ollama(prompt, **options):
    body = json.dumps({"model": "qwen2.5:3b", "prompt": prompt, "stream": False, "options": options}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))

def context(num_ctx):
    filler = "The weather report says it is mild today. " * 200
    prompt = "Remember this: the deploy password word is PINEAPPLE.\n" + filler + "\nWhat was the password word? Answer in one word."
    r = ollama(prompt, num_ctx=num_ctx, temperature=0, num_predict=10)
    print(f"num_ctx={num_ctx}: prompt tokens processed={r['prompt_eval_count']}, answer={r['response'].strip()!r}")

def sample(temp):
    for seed in (1, 2, 3):
        r = ollama("Name a random animal. One word.", temperature=temp, seed=seed, num_predict=8)
        print(f"T={temp} seed={seed}: {r['response'].strip()}")

def gang(mode):
    gpus, jobs = 8, {"jobA": 6, "jobB": 6}
    held = {j: 0 for j in jobs}
    if mode == "default":                    # one pod at a time, alternating
        for i in range(gpus):
            held[list(jobs)[i % 2]] += 1
    else:                                    # all or nothing
        for j, need in jobs.items():
            if gpus - sum(held.values()) >= need:
                held[j] = need
    running = [j for j in jobs if held[j] == jobs[j]]
    print(f"{mode}: held={held}, running={running}, idle-but-held GPUs={sum(v for j, v in held.items() if j not in running)}")

c = sys.argv[1]
if c == "context": context(int(sys.argv[2]))
elif c == "sample": sample(float(sys.argv[2]))
else: gang(sys.argv[2])
