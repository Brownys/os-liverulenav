#!/bin/sh

# Copyright (C) 2026 Stephan Brauny
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice,
#    this list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright
#    notice, this list of conditions and the following disclaimer in the
#    documentation and/or other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
# INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
# AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
# AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
# OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

# Compatibility for OPNsense versions without the live log extension point (event
# "firewall_log_details", scripts from /ui/js/diagnostics/fw_log/): reversible one-line hook
# into the core live log view (NFR-04, NFR-05). Does nothing when the core has the extension point.
#
#   patch_fwlog.sh apply   add the include line (compatibility check, backup, verification)
#   patch_fwlog.sh ensure  same, quiet and idempotent; used at boot and by the pkg trigger that
#                          fires when a core update replaced fw_log.volt (result goes to syslog)
#   patch_fwlog.sh revert  remove exactly that line again
#   patch_fwlog.sh check   compatibility check only, exit 0 when the hook can be applied
#   patch_fwlog.sh status  key=value report, exit 0 when applied
#
# Compatibility is decided by the layout of the live log dialog, which the extension depends on.
# A series not yet tested is accepted with a warning when the layout matches (so the extension
# survives updates); set LRN_STRICT=1 to refuse untested series instead.

TARGET="/usr/local/opnsense/mvc/app/views/OPNsense/Diagnostics/fw_log.volt"
PARTIAL="/usr/local/opnsense/mvc/app/views/OPNsense/LiveRuleNav/fw_log_extension.volt"
BACKUP_DIR="/var/db/liverulenav"
BACKUP_KEEP=5
MARKER="{# liverulenav #}"
HOOK="{{ partial('OPNsense/LiveRuleNav/fw_log_extension') }}${MARKER}"
TESTED_SERIES="26.7"
NATIVE_MARKER="firewall_log_details"
QUIET=0

log()
{
	if [ "${QUIET}" = "1" ]; then
		logger -t liverulenav -p user.notice "$*"
	else
		echo "liverulenav: $*"
	fi
}

flush_view_cache()
{
	# compiled volt templates (live log view and our partial), recompiled on next request
	find /var/lib/php/cache \( -name '*fw_log*' -o -name '*liverulenav*' \) -type f -delete 2>/dev/null
	return 0
}

is_native()
{
	# the core loads extension scripts itself, no change of fw_log.volt needed
	grep -qF "${NATIVE_MARKER}" "${TARGET}" 2>/dev/null
}

is_applied()
{
	grep -qF "${MARKER}" "${TARGET}" 2>/dev/null
}

opnsense_version()
{
	opnsense-version -v 2>/dev/null
}

series_tested()
{
	SERIES=$(opnsense_version | cut -d. -f1-2)
	for TESTED in ${TESTED_SERIES}; do
		[ "${SERIES}" = "${TESTED}" ] && return 0
	done
	return 1
}

layout_ok()
{
	# the extension reads the field cells of the core dialog and hooks into its modal
	grep -q 'act_info_fld_' "${TARGET}" 2>/dev/null && grep -q 'BootstrapDialog.show' "${TARGET}" 2>/dev/null
}

check_compat()
{
	if [ ! -f "${TARGET}" ]; then
		log "${TARGET} not found"
		return 1
	fi
	if [ ! -f "${PARTIAL}" ]; then
		log "${PARTIAL} not installed"
		return 1
	fi
	if ! layout_ok; then
		log "live log dialog layout of OPNsense $(opnsense_version) changed, refusing to hook in"
		return 1
	fi
	if ! series_tested; then
		if [ "${LRN_STRICT}" = "1" ]; then
			log "OPNsense $(opnsense_version) is not a tested version (${TESTED_SERIES}), LRN_STRICT=1: refusing"
			return 1
		fi
		log "warning: OPNsense $(opnsense_version) is not a tested version (${TESTED_SERIES}), layout matches"
	fi
	return 0
}

prune_backups()
{
	# backups are named by checksum, keep the most recent ones
	ls -t "${BACKUP_DIR}"/fw_log.volt.* 2>/dev/null | tail -n +$((BACKUP_KEEP + 1)) | while read -r OLD; do
		rm -f "${OLD}"
	done
}

do_apply()
{
	if is_native; then
		[ "${QUIET}" = "1" ] || log "core provides the live log extension point, nothing to do"
		return 0
	fi
	if is_applied; then
		[ "${QUIET}" = "1" ] || log "already applied"
		# templates may have been updated by a reinstall: recompile
		[ "${QUIET}" = "1" ] || flush_view_cache
		return 0
	fi
	check_compat || return 1

	mkdir -p "${BACKUP_DIR}" && chmod 700 "${BACKUP_DIR}"
	SUM=$(sha256 -q "${TARGET}")
	cp -p "${TARGET}" "${BACKUP_DIR}/fw_log.volt.${SUM}" || return 1

	MODE=$(stat -f %Lp "${TARGET}")
	TMP=$(mktemp "${TARGET}.XXXXXX") || return 1
	cat "${TARGET}" > "${TMP}"
	printf '%s\n' "${HOOK}" >> "${TMP}"
	chmod "${MODE}" "${TMP}"
	mv "${TMP}" "${TARGET}"

	if ! is_applied; then
		log "verification failed, restoring backup"
		cp -p "${BACKUP_DIR}/fw_log.volt.${SUM}" "${TARGET}"
		return 1
	fi
	prune_backups
	flush_view_cache
	log "live log hook applied on OPNsense $(opnsense_version) (backup: ${BACKUP_DIR}/fw_log.volt.${SUM})"
	return 0
}

do_revert()
{
	if ! is_applied; then
		log "not applied"
		flush_view_cache
		return 0
	fi
	# remove our line only, so a core file updated meanwhile is left intact otherwise
	MODE=$(stat -f %Lp "${TARGET}")
	TMP=$(mktemp "${TARGET}.XXXXXX") || return 1
	grep -vF "${MARKER}" "${TARGET}" > "${TMP}"
	chmod "${MODE}" "${TMP}"
	mv "${TMP}" "${TARGET}"
	if is_applied; then
		log "revert failed"
		return 1
	fi
	flush_view_cache
	log "reverted"
	return 0
}

do_status()
{
	echo "version=$(opnsense_version)"
	echo "tested_series=${TESTED_SERIES}"
	series_tested && echo "series_tested=yes" || echo "series_tested=no"
	[ -f "${PARTIAL}" ] && echo "partial=present" || echo "partial=missing"
	layout_ok && echo "layout=ok" || echo "layout=changed"
	if is_native; then
		echo "hook=native"
		return 0
	fi
	if is_applied; then
		echo "hook=applied"
		return 0
	fi
	echo "hook=missing"
	return 1
}

case "${1}" in
apply)
	do_apply
	;;
ensure)
	QUIET=1
	do_apply
	;;
revert)
	do_revert
	;;
check)
	check_compat
	;;
status)
	do_status
	;;
*)
	echo "usage: ${0} apply|ensure|revert|check|status" >&2
	exit 2
	;;
esac
