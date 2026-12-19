# mac-agent — one-line human bootstrap, then the agent owns the box

## Human steps (~15 min): see README.md at repo root (recovery SIP, 3 credentials, one curl, smart plug).

## After bootstrap, the agent owns:
- `agent/loop.py` — the supervisor tick (observe/diagnose/act/verify/journal, 60s)
- `agent/launchd/` — its own launchd jobs (launchd is the dumb layer that never gets cleverer)
- `casebase/incidents.jsonl` — every incident + fix, git-journalled (recall beats re-diagnosis)
- nix-darwin config — system changes are rebuilds; rollback = previous generation

## Autonomy tiers (hardcoded in loop.py):
1. AUTONOMOUS — restart_service, clear_caches (reversible in-place)
2. CANARY — rebuild_nix / anything reachability-affecting: gated on the Tailscale heartbeat, auto-rollback if the heartbeat is lost after the change
3. HUMAN — keys, firmware, purchases, erase (never autonomous)

## Out-of-band lane (never agent-owned): Tailscale heartbeat + smart plug + Find My.

## First-boot flow:
bootstrap.sh → launchd bootstrap job → clones/updates this repo into /Users/agent/agent →
loads com.agent.loop → the loop starts ticking. The agent's FIRST tasks (self-set):
1. `git log` the case base, 2. write its own darwin flake for the noise-off + ssh state bootstrap left,
3. `nix run nix-darwin -- switch` under the canary gate, 4. journal the handover.
