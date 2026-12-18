#!/usr/bin/env bash
# Production: prepares a fresh Ubuntu 24.04 VPS for dev-hub (plan 004 D5.1, runbook deploy/CLAUDE.md).
# Run ONCE as root ON THE VPS, by the owner: `bash bootstrap.sh` (copied with `scp scripts/prod/bootstrap.sh root@<ip>:/root/`).
# Every step checks its own state first, so running it again changes nothing. SSH is hardened last, and only after
# the owner confirms that key login as `devhub` works in a second terminal.
set -euo pipefail

APP_USER=devhub
SWAP_FILE=/swapfile
SSH_CONF=/etc/ssh/sshd_config.d/10-devhub.conf
# A fresh Ubuntu runs unattended-upgrades right after boot; wait for its dpkg lock instead of failing (D12 F5).
# Keep the provider's changed config files without asking (a dpkg question would stop the script).
APT=(apt-get -o DPkg::Lock::Timeout=300 -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold)

step() { printf '\n== %s\n' "$*"; }
skip() { printf '   already done: %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

# Writes stdin to a file when its content differs; returns 0 when it changed the file, 1 when it was already so.
# A failed write stops the script: callers use it in `if`, where `set -e` does not apply.
write_if_changed() {
  local target=$1 mode=$2 tmp
  tmp=$(mktemp)
  cat > "$tmp"
  if [ -f "$target" ] && cmp -s "$tmp" "$target"; then rm -f "$tmp"; return 1; fi
  install -D -m "$mode" "$tmp" "$target" || { rm -f "$tmp"; die "could not write $target"; }
  rm -f "$tmp"
}

step "1. Checks: root on Ubuntu 24.04"
[ "$(id -u)" -eq 0 ] || die "run as root: bash bootstrap.sh"
# shellcheck source=/dev/null
. /etc/os-release
if [ "${ID:-}" != ubuntu ] || [ "${VERSION_ID:-}" != "24.04" ]; then
  die "this script is for Ubuntu 24.04, found ${PRETTY_NAME:-unknown}"
fi

step "2. System packages"
export DEBIAN_FRONTEND=noninteractive
"${APT[@]}" update
"${APT[@]}" -y full-upgrade
"${APT[@]}" -y install ca-certificates curl git ufw unattended-upgrades

step "3. Automatic security updates"
if write_if_changed /etc/apt/apt.conf.d/20auto-upgrades 644 <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
then echo "   written: /etc/apt/apt.conf.d/20auto-upgrades"; else skip "20auto-upgrades"; fi

step "4. Swap (2 GiB, for the image build)"
if [ -n "$(swapon --show --noheadings)" ]; then
  skip "swap is on"
else
  [ -f "$SWAP_FILE" ] || fallocate -l 2G "$SWAP_FILE"
  chmod 600 "$SWAP_FILE"
  mkswap "$SWAP_FILE"
  swapon "$SWAP_FILE"
  grep -q "^$SWAP_FILE " /etc/fstab || echo "$SWAP_FILE none swap sw 0 0" >> /etc/fstab
  echo "   swap on: $SWAP_FILE"
fi

step "5. User $APP_USER (SSH key only; the password is for sudo)"
if id "$APP_USER" >/dev/null 2>&1; then skip "user exists"; else adduser --disabled-password --gecos "" "$APP_USER"; fi
usermod -aG sudo "$APP_USER"
if [ "$(passwd -S "$APP_USER" | awk '{print $2}')" = P ]; then
  skip "sudo password is set"
else
  echo "   Choose the sudo password of $APP_USER (never used for SSH):"
  passwd "$APP_USER"
fi
[ -s /root/.ssh/authorized_keys ] || die "/root/.ssh/authorized_keys is empty: add your SSH public key to the Linode first"
home_ssh=/home/$APP_USER/.ssh
install -d -m 700 -o "$APP_USER" -g "$APP_USER" "$home_ssh"
if [ -s "$home_ssh/authorized_keys" ]; then
  skip "$home_ssh/authorized_keys exists (not overwritten)"
else
  install -m 600 -o "$APP_USER" -g "$APP_USER" /root/.ssh/authorized_keys "$home_ssh/authorized_keys"
  echo "   copied root's authorized_keys to $APP_USER"
fi

step "6. Docker Engine and the compose plugin (Docker's apt repository)"
if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  skip "$(docker --version)"
else
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  "${APT[@]}" update
  "${APT[@]}" -y install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
usermod -aG docker "$APP_USER"

step "7. Docker log rotation (10 MB x 3 per container)"
if write_if_changed /etc/docker/daemon.json 644 <<'EOF'
{"log-driver": "json-file", "log-opts": {"max-size": "10m", "max-file": "3"}}
EOF
then systemctl restart docker; echo "   written /etc/docker/daemon.json, Docker restarted"; else skip "daemon.json"; fi

step "8. Firewall (ufw): 22, 80, 443/tcp, 443/udp"
# Ports published by Docker bypass ufw; compose publishes only 80 and 443, and the Akamai Cloud Firewall is the
# outer layer. ufw is the second layer for everything else on the host.
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable

step "9. SSH: key only, no root login"
ssh_is_hard() {
  local effective
  effective=$(sshd -T 2>/dev/null)
  grep -qx 'permitrootlogin no' <<<"$effective" && grep -qx 'passwordauthentication no' <<<"$effective"
}
if [ -f "$SSH_CONF" ] && ssh_is_hard; then
  # sshd -T reads the files, not the running daemon: apply them again in case an earlier run stopped before.
  systemctl reload-or-restart ssh
  skip "$SSH_CONF is in effect (ssh reloaded)"
else
  ip=$(hostname -I | awk '{print $1}')
  echo "   Open a SECOND terminal on your PC and run:  ssh $APP_USER@$ip"
  echo "   When you are logged in there, type yes here. Anything else stops with SSH unchanged."
  read -r -p "   Key login as $APP_USER works? " answer < /dev/tty ||
    die "this step needs an interactive terminal: run 'bash bootstrap.sh' in an ssh session"
  [ "$answer" = yes ] || die "SSH not changed. Fix the key login as $APP_USER, then run this script again."
  # sshd keeps the first value it reads; 10-devhub.conf sorts before 50-cloud-init.conf (D12 F6).
  write_if_changed "$SSH_CONF" 644 <<'EOF' || true
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
EOF
  sshd -t
  # Ubuntu 24.04 starts ssh through ssh.socket: reload when the service runs, start it otherwise (D12 F6).
  systemctl reload-or-restart ssh
  ssh_is_hard || die "sshd -T does not show 'permitrootlogin no' and 'passwordauthentication no'; check $SSH_CONF (Akamai LISH console if locked out)"
  echo "   SSH: root login and passwords are off"
fi

echo "   Unattended upgrades install Ubuntu security fixes but never reboot, and Docker's own packages update"
echo "   with 'sudo apt-get update && sudo apt-get -y upgrade' (runbook: monthly, then reboot when asked)."

step "10. Done. Next, as $APP_USER (runbook deploy/CLAUDE.md, \"Deploy on Akamai\" from step 3, deploy key)"
echo "   ssh $APP_USER@$(hostname -I | awk '{print $1}')"
if [ -f /var/run/reboot-required ]; then
  echo "   A reboot is required by the upgrades (D12 F5): run 'reboot' now, then log in as $APP_USER."
fi
