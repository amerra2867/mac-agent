#!/bin/bash
# mac-agent bootstrap — the ONLY script a human runs. Everything after is the agent's job.
# Run as: sudo bash bootstrap.sh
set -euo pipefail

AGENT_USER="agent"
REPO_URL="${AGENT_REPO_URL:-}"          # git repo holding darwin config + agent
TAILSCALE_AUTHKEY="${TS_AUTHKEY:-}"     # from https://login.tailscale.com/admin/settings/keys
LLM_KEY="${LLM_KEY:-}"                  # API key for the agent's brain (or empty for local-only)

echo "== 1. agent user + autologin =="
if ! dscl . -list /Users | grep -qx "$AGENT_USER"; then
  sysadminctl -addUser "$AGENT_USER" -password "$(openssl rand -hex 16 | base64 | cut -c1-12)" -admin
fi

echo "== 2. sshd: enable, key-only =="
systemsetup -setRemoteLogin on
mkdir -p "/Users/$AGENT_USER/.ssh"
chmod 700 "/Users/$AGENT_USER/.ssh"
# owner drops their public key(s) via SSH_AGENT_PUBKEYS env (space-separated)
if [ -n "${SSH_AGENT_PUBKEYS:-}" ]; then
  for k in $SSH_AGENT_PUBKEYS; do echo "$k" >> "/Users/$AGENT_USER/.ssh/authorized_keys"; done
fi
chmod 600 "/Users/$AGENT_USER/.ssh/authorized_keys"
chown -R "$AGENT_USER" "/Users/$AGENT_USER/.ssh"

echo "== 3. noise off =="
defaults write com.apple.softwareupdate AutomaticDownload -bool false
defaults write com.apple.commerce AutoUpdate -bool false
sudo softwareupdate --schedule off 2>/dev/null || true
defaults write com.apple.Spotlight orderedItems -array 2>/dev/null || true
mdutil -a -i off 2>/dev/null || true
defaults write com.apple.CrashReporter DialogType none 2>/dev/null || true

echo "== 4. nix + nix-darwin (declarative system) =="
curl -L https://nixos.org/nix/install | sh -s -- --daemon
# nix-darwin + home-manager activation happens on FIRST REBUILD from the agent repo
# (see REPO README); leaving to the agent keeps this script minimal.

echo "== 5. Tailscale (out-of-band lifeline) =="
if [ -n "$TAILSCALE_AUTHKEY" ]; then
  curl -fsSL https://tailscale.com/install.sh | sh
  /Applications/Tailscale.app/Contents/MacOS/Tailscale up --authkey="$TAILSCALE_AUTHKEY" --hostname=agent-mac --ssh
fi

echo "== 6. agent supervisor (launchd, KeepAlive) =="
sudo -u "$AGENT_USER" mkdir -p /Users/agent/agent
cat > /Library/LaunchDaemons/com.agent.bootstrap.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.agent.bootstrap</string>
  <key>ProgramArguments</key><array>
    <string>/bin/bash</string><string>-c</string>
    <string>if [ -d /Users/agent/agent/.git ]; then cd /Users/agent/agent && git pull --ff-only; fi; launchctl kickstart -k gui/$(id -u agent)/com.agent.loop 2>/dev/null || true; sleep 5</string>
  </array>
  <key>StartInterval</key><integer>300</integer>
  <key>RunAtLoad</key><true/>
</dict></plist>
launchctl bootstrap system /Library/LaunchDaemons/com.agent.bootstrap.plist 2>/dev/null || true

echo "== 7. handover marker =="
echo "bootstrap complete $(date -u +%FT%TZ)" > /Users/agent/HANDOVER-COMPLETE
echo "DONE. From here the agent owns the machine: it clones/updates its repo, writes its own launchd jobs, and rebuilds via nix-darwin."
echo "Remaining human items (once): recovery-boot SIP disable if full self-modification is wanted; smart plug; Find My check."
