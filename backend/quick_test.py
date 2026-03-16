import requests
tests = [
    "Eating only bananas for a week can cure diabetes.",
    "Government secretly installed chips inside new currency notes to track citizens.",
    "WHO officially declared that 5G towers cause cancer and recommended immediate shutdown.",
]
for text in tests:
    r = requests.post("http://127.0.0.1:8000/api/v1/verify", json={"text": text})
    d = r.json()
    v = d["fake_news"]["verdict"]
    s = d["credibility_score"]
    src = d["fake_news"]["model_source"]
    print(f"{v:>10} {s:>3}/100 [{src}] | {text[:60]}")
