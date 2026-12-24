import json, math, sys, urllib.request

def ollama(prompt, **options):
    body = json.dumps({"model": "qwen2.5:3b", "prompt": prompt, "stream": False, "options": options}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))

def metrics(ranking):
    relevant = {"d1", "d4"}
    got = ranking.split(",")
    k = 3
    hits = [d in relevant for d in got[:k]]
    mrr = next((1 / (i + 1) for i, d in enumerate(got) if d in relevant), 0)
    dcg = sum(h / math.log2(i + 2) for i, h in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    print(f"{ranking}: recall@3={sum(hits)/len(relevant):.2f} precision@3={sum(hits)/k:.2f} MRR={mrr:.2f} NDCG@3={dcg/ideal:.2f}")

def acl(mode):
    docs = [("salaries 2026", {"hr"}, 0.95), ("salary bands public", {"hr", "eng"}, 0.60), ("oncall guide", {"eng"}, 0.20)]
    user = "eng"
    if mode == "prefilter":
        top = sorted((d for d in docs if user in d[1]), key=lambda d: -d[2])[:1]
    else:
        top = [d for d in sorted(docs, key=lambda d: -d[2])[:1] if user in d[1]]
    print(f"{mode}: eng user gets {[d[0] for d in top] or 'nothing'}")

def haystack(n):
    lines = [f"Runbook {i}: service-{i} restarts with code {1000+i}." for i in range(n)]
    lines.insert(n // 2, "Runbook X: the payments service restarts with code 7391.")
    r = ollama("\n".join(lines) + "\nWhat code restarts the payments service? Reply with the number only.",
               num_ctx=16384, temperature=0, num_predict=8)
    print(f"{n} distractors, {r['prompt_eval_count']} prompt tokens: {r['response'].strip()}  (correct: 7391)")

c = sys.argv[1]
if c == "metrics": metrics(sys.argv[2])
elif c == "acl": acl(sys.argv[2])
else: haystack(int(sys.argv[2]))
