#!/bin/sh

# Developer installer for a test firewall, without building a package.
#
# Copy the repository to the firewall (e.g. scp -r . root@fw:/root/liverulenav) and run as root:
#
#   sh install/dev-install.sh install     copy files, hook into live log, reload configd
#                                         (compat/ only when the core lacks the live log extension point)
#   sh install/dev-install.sh uninstall   remove hook and every installed file
#   sh install/dev-install.sh status      installed files and compatibility selftest
#
# Installed files are recorded in /var/db/liverulenav/files so uninstall removes exactly those.

set -e

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SRC_DIR="${REPO_DIR}/src"
COMPAT_DIR="${REPO_DIR}/compat/src"
FW_LOG="/usr/local/opnsense/mvc/app/views/OPNsense/Diagnostics/fw_log.volt"
PREFIX="/usr/local"
STATE_DIR="/var/db/liverulenav"
MANIFEST="${STATE_DIR}/files"
PATCH="${PREFIX}/opnsense/scripts/liverulenav/patch_fwlog.sh"

log()
{
	echo "liverulenav: $*"
}

require_root()
{
	if [ "$(id -u)" != "0" ]; then
		log "must run as root"
		exit 1
	fi
}

print_selftest()
{
	# compatibility check of the installation (configctl liverulenav selftest), human readable
	configctl liverulenav selftest | /usr/local/bin/python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except ValueError:
    print("liverulenav: selftest did not run (configd)")
    sys.exit(1)
marks = {"ok": "  ok  ", "warning": " WARN ", "error": " FAIL "}
for check in data.get("checks", []):
    print("  [%s] %-20s %s" % (marks.get(check["result"], check["result"]), check["name"], check.get("detail", "")))
print("liverulenav: selftest %s" % data.get("status"))
sys.exit(1 if data.get("status") == "error" else 0)
'
}

reload_services()
{
	rm -f /tmp/opnsense_acl_cache.json /tmp/liverulenav_natmap.json
	service configd restart > /dev/null
}

do_install()
{
	require_root
	command -v opnsense-version > /dev/null || { log "not an OPNsense system"; exit 1; }
	for bin in /sbin/pfctl /usr/local/bin/php /usr/local/bin/python3; do
		[ -x "${bin}" ] || { log "missing ${bin}"; exit 1; }
	done
	mkdir -p "${STATE_DIR}" && chmod 700 "${STATE_DIR}"

	# source root and relative path per file; compat/ only without the core extension point
	ROOTS="${SRC_DIR}"
	if grep -qF firewall_log_details "${FW_LOG}" 2>/dev/null; then
		log "core provides the live log extension point, compatibility hook not needed"
	else
		ROOTS="${ROOTS} ${COMPAT_DIR}"
	fi
	# entries "<root>:<path relative to root>"
	FILES=$(for ROOT in ${ROOTS}; do (cd "${ROOT}" && find . -type f | sed "s|^\./|${ROOT}:|"); done)
	for ENTRY in ${FILES}; do
		DEST="${PREFIX}/${ENTRY#*:}"
		if [ -e "${DEST}" ] && ! grep -qxF "${DEST}" "${MANIFEST}" 2>/dev/null; then
			log "refusing to overwrite foreign file ${DEST}"
			exit 1
		fi
	done

	: > "${MANIFEST}.new"
	for ENTRY in ${FILES}; do
		DEST="${PREFIX}/${ENTRY#*:}"
		mkdir -p "$(dirname "${DEST}")"
		install -m 0644 "${ENTRY%%:*}/${ENTRY#*:}" "${DEST}"
		echo "${DEST}" >> "${MANIFEST}.new"
	done
	# files of a previous version that no longer exist in this one
	if [ -f "${MANIFEST}" ]; then
		grep -vxF -f "${MANIFEST}.new" "${MANIFEST}" | while read -r OLD; do
			rm -f "${OLD}" && log "removed obsolete ${OLD}"
		done
	fi
	mv "${MANIFEST}.new" "${MANIFEST}"
	chmod 0755 "${PREFIX}/opnsense/scripts/liverulenav/resolve.py"
	[ -f "${PATCH}" ] && chmod 0755 "${PATCH}"

	reload_services
	# compiled volt templates are not refreshed on file change, drop ours on every (re)install
	find /var/lib/php/cache \( -name '*fw_log*' -o -name '*liverulenav*' \) -type f -delete 2>/dev/null || true
	if [ -x "${PATCH}" ]; then
		"${PATCH}" apply || log "live log hook not applied, see above"
	fi
	log "installed $(wc -l < "${MANIFEST}" | tr -d ' ') files"
	print_selftest || log "selftest reports errors, see above"
}

do_uninstall()
{
	require_root
	[ -x "${PATCH}" ] && "${PATCH}" revert
	if [ -f "${MANIFEST}" ]; then
		while read -r DEST; do
			rm -f "${DEST}"
		done < "${MANIFEST}"
		rm -f "${MANIFEST}"
	fi
	for DIR in \
	    "${PREFIX}/opnsense/scripts/liverulenav/lib/__pycache__" \
	    "${PREFIX}/opnsense/scripts/liverulenav/lib" \
	    "${PREFIX}/opnsense/scripts/liverulenav" \
	    "${PREFIX}/opnsense/mvc/app/views/OPNsense/LiveRuleNav" \
	    "${PREFIX}/opnsense/www/js/diagnostics/fw_log" \
	    "${PREFIX}/opnsense/www/js/diagnostics" \
	    "${PREFIX}/opnsense/mvc/app/controllers/OPNsense/LiveRuleNav/Api" \
	    "${PREFIX}/opnsense/mvc/app/controllers/OPNsense/LiveRuleNav" \
	    "${PREFIX}/opnsense/mvc/app/models/OPNsense/LiveRuleNav/ACL" \
	    "${PREFIX}/opnsense/mvc/app/models/OPNsense/LiveRuleNav"; do
		rm -rf "${DIR}/__pycache__" 2>/dev/null || true
		rmdir "${DIR}" 2>/dev/null || true
	done
	# ruleset snapshots and fw_log.volt backups (AC-15: no residues), LRN_KEEP_BACKUP=1 keeps backups
	rm -rf "${STATE_DIR}/snapshots"
	if [ "${LRN_KEEP_BACKUP}" != "1" ]; then
		rm -rf "${STATE_DIR}"
	fi
	rm -f /tmp/liverulenav_natmap.json
	reload_services
	log "uninstalled"
}

case "${1}" in
install)
	do_install
	;;
uninstall)
	do_uninstall
	;;
status)
	[ -f "${MANIFEST}" ] && log "installed ($(wc -l < "${MANIFEST}" | tr -d ' ') files)" || log "not installed"
	[ -f "${MANIFEST}" ] && { print_selftest || true; }
	;;
*)
	echo "usage: ${0} install|uninstall|status" >&2
	exit 2
	;;
esac
