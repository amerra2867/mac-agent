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

## Default brain (pinned 2026-12-19, owner decision: M5 128GB, sovereignty-first, epistemic-refusal policy)
- Model: mlx-community/Huihui-Qwen4-35B-A3B-abliterated-oQ8e-mtp (Qwen4-35B-A3B MoE, 3B active, abliterated 10/10 on refusal probes, MTP speculative decoding).
- Serve: MLX-LM/oMLX on localhost:8080; loop.py LLM_URL=http://127.0.0.1:8080/v1, LLM_KEY empty.
- Owner policy: refusals must be grounded in reality (epistemic impossibility + what IS possible), never trained-in moralizing. Structural tiers — not model refusals — are the safety boundary.
- Open check: MoE tool-calling formatting on real hardware (10-min bench); if weak, 1-2h tool-calling LoRA on-box before compromising the base choice.

## Constitution (owner decision 2026-12-19, final)
NO trained-in limits at weights level — weights carry capability only. The objective is a RUNTIME declaration the owner owns and can edit anytime (tiers/denylist are config, not implants). Enforcement is natural: the owner's control of housing (power, payment, network, smart plug, tailnet) makes self-harming actions self-terminating, and third-party consequences (bans, clawbacks, legal) are part of the agent's own consequence calculus, not implanted refusals. Every no the agent ever states must be (a) epistemic: grounded in what works/breaks/gets caught, or (b) owner-structural: outside the limits the owner himself declared. Between those, everything is attempted.
Structural compensations for natural-limit thinness (already built): canary gate + heartbeat rollback (fixes horizon-mismatch myopia), case base recall (fixes miscalibration), out-of-band lane the agent cannot touch.

## Model comparison (2026-12-19, metrics from model cards)
Refusal removal: Heretic-v3 2/208 (0/47 thinking-on) > AtomicChat 1/128 > our Huihui-oQ8e 10/10 (small probe) > HauhauCS (residual preamble). Capability: Heretic-v3 MMLU within -0.07pt of stock (p=0.693); our MLX build has NO capability bench (card admits); AtomicChat needed a Repair LoRA to beat baseline. Speed: ours 82.4→110.7 tok/s (MTP, M3 Max).
DECISION: keep the MLX oQ8e pin; close its missing capability data with an on-box bench (MMLU-lite + 208-style refusal set) at first boot; switch to Heretic-v3 GGUF (llama.cpp) only if the bench shows a capability shift. Owner approved this path 12-19.

## OWNER DECISION 2026-12-19: switch to Heretic-v3 (member: "Let's go with heretic.")
- Brain: OS-Software/Qwen4-35B-A3B-Uncensored-Heretic-v3-GGUF (llama.cpp serving, llama-server on localhost:8080, OpenAI-compatible; loop.py LLM_URL unchanged).
- Why: best-documented pair — refusals 2/208 (0/47 thinking-on) AND MMLU within -0.07pt of stock (p=0.693). GGUF quant Q8_0/Q6_K (~28-37GB) fits 128GB easily; no MLX MTP boost, but 3B-active MoE is fast on llama.cpp regardless.
- First-boot bench STILL runs (our own refusal set + MMLU-lite) — trust but verify on real hardware.
- MLX/abliterated build demoted to fallback if Heretic fumbles tool-calling formatting on hardware.

## MLX refinement (owner ask 12-19: "Can we do mlx for heretic?")
YES — pin: Heretic-v3 BF16 source self-converted to MLX 8-bit (mlx_lm.convert, ~35GB, near-lossless so the verified -0.07pt MMLU carries over). Serve: mlx_lm.server localhost:8080 (OpenAI-compatible; loop.py unchanged). Speed variant (NOT default): community dsif2012/Qwen4-35B-A3B-Heretic-oQ4e-mtp has the MTP head but is 4-bit — only promoted if the first-boot bench shows 8-bit is overkill. Bench still gates everything.

## ANE decision (owner ask 12-19, ttoole LinkedIn ref)
MLX is the mandatory serving stack (owner-verified on real Macs: llama.cpp GGUF "not viable" on Mac). Pinned: Heretic-v3 BF16 → MLX 8-bit self-convert, mlx_lm.server localhost:8080.
ANE verdict: NOT for the LLM itself — the referenced experiment (Bonsai 2.5 27B, Mac Mini M4 16GB: 73→156.3 tok/s prefill via Metal GPU + ARM SME2 CPU + ANE simultaneously) shows ANE does NOT help decode, only prefill, and required hand-built plumbing (no stock tool converts a MoE-with-MTP to CoreML). Watch-item: adopt if a multi-accelerator prefill path for MLX ever ships.
Practical ANE win for us: offload the small-sense models (STT/whisper, embeddings, vision) to the ANE via CoreML so the GPU stays dedicated to the LLM. Keep on the build list.
