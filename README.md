# mac-agent — minimal human bootstrap, agent-owned after

## What YOU do once (~15 min hands-on):
1. **Recovery SIP** (the one true low-level step): reboot holding power → Options → Utilities → Terminal → `csrutil disable` → reboot. (Skip if you keep SIP; agent stays out of sealed-system work.)
2. **Create the keys**: generate an SSH keypair on your daily machine; in your Tailscale admin create an auth key; get one LLM API key.
3. **One line** on the Mac (Terminal, as admin):
   `curl -fsSL <RAW-URL>/bootstrap.sh | AGENT_REPO_URL=<git repo> TS_AUTHKEY=<key> LLM_KEY=<key> SSH_AGENT_PUBKEYS="<pubkey>" sudo -E bash`
4. **Smart plug** on the Mac's power + confirm Find My is on. (2 min)

## What the AGENT owns from there:
- Its own repo (darwin config, launchd jobs, agent loop) — every change journaled in git
- Service supervision (launchd), monitoring tick, cache/ops hygiene
- nix-darwin rebuilds for system changes; rollback = previous generation
- Incident memory (case base) so fixes are recalled, not re-derived

## Autonomy tiers (hardcoded in the supervisor):
1. AUTONOMOUS — reversible in-place ops (services, caches, config rebuilds)
2. CANARY — reachability-affecting changes verified by the Tailscale heartbeat; auto-rollback on lost heartbeat
3. HUMAN — keys, firmware, purchases, erase

## Out-of-band lane (never agent-owned):
Tailscale tailnet + smart plug power-cycle + Find My. The agent owns the system; this lane owns the agent.
