#!/bin/bash
# LabScan .deb post-install (replaces electron-builder's default template).

if type update-alternatives >/dev/null 2>&1; then
    if [ -L '/usr/bin/labscan' -a -e '/usr/bin/labscan' -a "$(readlink '/usr/bin/labscan')" != '/etc/alternatives/labscan' ]; then
        rm -f '/usr/bin/labscan'
    fi
    update-alternatives --install '/usr/bin/labscan' 'labscan' '/opt/LabScan/labscan' 100 || ln -sf '/opt/LabScan/labscan' '/usr/bin/labscan'
else
    ln -sf '/opt/LabScan/labscan' '/usr/bin/labscan'
fi

# Chromium sandbox. The default template tests user namespaces *as root*, which always works,
# so it leaves chrome-sandbox at 0755; on Ubuntu 24.04+ AppArmor then blocks user namespaces for
# normal users and the app cannot open a window. Always keep the SUID helper as a fallback...
chown root:root '/opt/LabScan/chrome-sandbox' 2>/dev/null || true
chmod 4755 '/opt/LabScan/chrome-sandbox' || true

# ...and, where AppArmor restricts unprivileged user namespaces, allow them for LabScan only.
if [ -d /etc/apparmor.d ] && [ -e /etc/apparmor.d/abi/4.0 ]; then
    cat > /etc/apparmor.d/labscan <<'PROFILE'
abi <abi/4.0>,
include <tunables/global>

profile labscan /opt/LabScan/labscan.bin flags=(unconfined) {
  userns,
  include if exists <local/labscan>
}
PROFILE
    if hash apparmor_parser 2>/dev/null; then
        apparmor_parser --replace --write-cache --skip-read-cache /etc/apparmor.d/labscan 2>/dev/null || true
    fi
fi

if hash update-mime-database 2>/dev/null; then
    update-mime-database /usr/share/mime || true
fi
if hash update-desktop-database 2>/dev/null; then
    update-desktop-database /usr/share/applications || true
fi
exit 0
