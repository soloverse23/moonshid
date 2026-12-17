"""Live view of the workflow agents:  python3 tools/agents.py      (add -w to refresh every 5 s)"""
import glob, json, os, sys, time

BASE = os.path.expanduser("~/.claude/projects/-Users-mosiho-Projects-Moonshid")


def last_action(path):
    with open(path, "rb") as f:
        f.seek(max(0, os.path.getsize(path) - 400_000))
        lines = f.read().decode("utf-8", "ignore").splitlines()
    for line in reversed(lines):
        try:
            content = json.loads(line).get("message", {}).get("content")
        except Exception:
            continue
        for b in reversed(content if isinstance(content, list) else []):
            if b.get("type") == "tool_use":
                i = b.get("input", {})
                what = i.get("description") or i.get("file_path") or i.get("command") or ""
                return f"{b['name']}: {what}"
            if b.get("type") == "text" and b.get("text", "").strip():
                return b["text"].strip()
    return "starting"


def show():
    runs = glob.glob(f"{BASE}/*/subagents/workflows/wf_*")
    if not runs:
        return print("no workflow found")
    run = max(runs, key=os.path.getmtime)
    agents = {}
    for line in open(f"{run}/journal.jsonl"):
        e = json.loads(line)
        if e.get("type") == "started":
            agents[e["agentId"]] = [e.get("label", "?"), False]
        elif e.get("type") == "result" and e.get("agentId") in agents:
            agents[e["agentId"]][1] = True
    print(time.strftime("%H:%M:%S"), os.path.basename(run))
    for aid, (label, done) in agents.items():
        p = f"{run}/agent-{aid}.jsonl"
        if done:
            print(f"  [done]    {label}")
        elif os.path.exists(p):
            idle = int(time.time() - os.path.getmtime(p))
            print(f"  [running] {label:28s} {idle:4d}s ago  {' '.join(last_action(p).split())[:90]}")


while True:
    if "-w" in sys.argv:
        os.system("clear")
    show()
    if "-w" not in sys.argv:
        break
    time.sleep(5)
