#!/bin/bash
# LabScan .deb post-remove.
case "$1" in
    remove|purge|0)
        if type update-alternatives >/dev/null 2>&1; then
            update-alternatives --remove 'labscan' '/opt/LabScan/labscan' 2>/dev/null || true
        fi
        [ -L '/usr/bin/labscan' ] && [ ! -e '/opt/LabScan/labscan' ] && rm -f '/usr/bin/labscan'
        if [ -f /etc/apparmor.d/labscan ]; then
            hash apparmor_parser 2>/dev/null && apparmor_parser --remove /etc/apparmor.d/labscan 2>/dev/null || true
            rm -f /etc/apparmor.d/labscan
        fi
        ;;
esac
exit 0
