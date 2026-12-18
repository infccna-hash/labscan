// Linux only: put a small launcher in front of the Electron binary.
// Chromium checks its sandbox before any app JavaScript runs, so a sandbox that cannot start
// (AppImage on Ubuntu 24.04+: chrome-sandbox can't be SUID inside the squashfs, and AppArmor
// restricts user namespaces) kills the app before main.js can react. The launcher detects that
// case and only then starts without the Chromium sandbox; the .deb keeps the full sandbox.
const fs = require('fs');
const path = require('path');

const LAUNCHER = `#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
SB="$HERE/chrome-sandbox"
EXTRA=""
suid_ok=0
if [ -u "$SB" ] && [ "$(stat -c %u "$SB" 2>/dev/null)" = "0" ]; then suid_ok=1; fi
if [ "$suid_ok" = "0" ]; then
  restricted=0
  [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null)" = "1" ] && restricted=1
  [ "$(cat /proc/sys/user/max_user_namespaces 2>/dev/null)" = "0" ] && restricted=1
  [ "$(cat /proc/sys/kernel/unprivileged_userns_clone 2>/dev/null)" = "0" ] && restricted=1
  [ -n "$LABSCAN_ASSUME_RESTRICTED" ] && restricted=1
  if [ "$restricted" = "1" ]; then
    EXTRA="--no-sandbox"
    LABSCAN_NO_SANDBOX=1; export LABSCAN_NO_SANDBOX
  fi
fi
exec "$HERE/labscan.bin" $EXTRA "$@"
`;

exports.default = async function afterPack(ctx) {
  if (ctx.electronPlatformName !== 'linux') return;
  const exe = path.join(ctx.appOutDir, ctx.packager.executableName);
  if (fs.existsSync(exe + '.bin')) return;
  fs.renameSync(exe, exe + '.bin');
  fs.writeFileSync(exe, LAUNCHER, { mode: 0o755 });
};
