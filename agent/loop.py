#!/usr/bin/env python3
"""mac-agent supervisor loop v0 — observe/diagnose/act/verify/journal.
Launchd keeps this alive; it never runs the box below itself.
Autonomy tiers: 1 AUTONOMOUS (reversible in-place), 2 CANARY (reachability, heartbeat-gated), 3 HUMAN (never).
"""
import json, os, subprocess, time, datetime, urllib.request, pathlib

HOME = pathlib.Path("/Users/agent")
CASEBASE = HOME / "agent" / "casebase" / "incidents.jsonl"
REPO = HOME / "agent"
LLM_KEY = os.environ.get("LLM_KEY", "")
LLM_URL = "https://api.openai.com/v1/chat/completions"   # swap to any OpenAI-compatible endpoint

def sh(cmd, timeout=30):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)

def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%FT%TZ")

def journal(kind, detail, action=None, result=None):
    CASEBASE.parent.mkdir(parents=True, exist_ok=True)
    row = {"ts": now(), "kind": kind, "detail": detail, "action": action, "result": result}
    with open(CASEBASE, "a") as f:
        f.write(json.dumps(row) + "\n")

def observe():
    o = {}
    o["memory"] = sh("memory_pressure -Q 2>/dev/null | head -1 || true").stdout.strip()
    o["disk_root"] = sh("df -h / | tail -1").stdout.strip()
    o["load"] = sh("uptime").stdout.strip()
    o["failed_jobs"] = sh("launchctl list 2>/dev/null | grep -c '\\t[1-9][0-9]*\\t' || true").stdout.strip()
    o["errors_log"] = sh("log show --last 2m --style compact 2>/dev/null | grep -iE 'error|fail|panic' | tail -5 || true").stdout.strip()[:600]
    return o

def llm_anomaly_report(observations):
    """Escalation brain: only called when reflexes detect drift. Returns a plan or None."""
    if not LLM_KEY:
        return None
    prompt = ("You are the resident supervisor of a macOS box. Observed state:\n" +
              json.dumps(observations) +
              "\nPropose ONE safe reversible action from: restart_service:<label>, "
              "clear_caches, rebuild_nix, journal_only. Answer JSON: {\"action\":..., \"reason\":...}")
    body = json.dumps({"model": os.environ.get("LLM_MODEL", "gpt-4o-mini"),
                       "messages": [{"role": "user", "content": prompt}], "max_tokens": 200}).encode()
    req = urllib.request.Request(LLM_URL, data=body,
                                 headers={"Authorization": "Bearer " + LLM_KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(json.loads(r.read())["choices"][0]["message"]["content"])
    except Exception as e:
        journal("llm_error", str(e)[:200])
        return None

def heartbeat_ok():
    """CANARY gate: the out-of-band lane must see this box before and after."""
    return sh("tailscale ping -c 1 --timeout 5s $(tailscale ip -4 2>/dev/null | head -1) 2>/dev/null").returncode == 0

def act(plan):
    a = plan.get("action", "journal_only")
    if a == "journal_only":
        return "journalled"
    if a.startswith("restart_service:"):            # TIER 1 autonomous
        label = a.split(":", 1)[1]
        r = sh(f"launchctl kickstart -k gui/$(id -u)/{label}")
        return f"kickstart {label}: rc={r.returncode}"
    if a == "clear_caches":                          # TIER 1
        r = sh("rm -rf ~/Library/Caches/* 2>/dev/null; rm -rf /private/tmp/*.tmp 2>/dev/null; true")
        return f"caches cleared rc={r.returncode}"
    if a == "rebuild_nix":                           # TIER 2 canary-gated
        if not heartbeat_ok():
            return "BLOCKED: no out-of-band heartbeat before rebuild"
        r = sh("cd /Users/agent && nix run nix-darwin -- switch --flake /Users/agent/agent#mac", timeout=600)
        ok = heartbeat_ok()
        if not ok:
            sh("nix-env --rollback 2>/dev/null || darwin-rebuild --rollback 2>/dev/null || true")
            return "rebuild attempted, heartbeat LOST after -> rolled back"
        return f"rebuild rc={r.returncode}, heartbeat ok"
    return "unknown action -> journalled only"

def main():
    obs = observe()
    drift = any([
        "error" in obs["errors_log"].lower(),
        int(obs["failed_jobs"] or 0) > 0,
        "/" in obs["disk_root"] and obs["disk_root"].split()[-1].rstrip("%").isdigit() is False and int(obs["disk_root"].split()[-2].replace("%", "")) > 90 if len(obs["disk_root"].split()) > 4 else False,
    ])
    if not drift:
        time.sleep(55)
        return
    plan = llm_anomaly_report(obs) or {"action": "journal_only", "reason": "no LLM key; reflex mode"}
    result = act(plan)
    journal("incident", obs, action=plan.get("action"), result=result)
    sh(f'cd {REPO} && git add -A casebase && git commit -m "casebase: {now()}" --allow-empty -q 2>/dev/null || true')

if __name__ == "__main__":
    main()
