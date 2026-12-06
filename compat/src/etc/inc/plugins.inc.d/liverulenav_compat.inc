<?php

/*
 * Copyright (C) 2026 Stephan Brauny
 * All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 * 1. Redistributions of source code must retain the above copyright notice,
 *    this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in the
 *    documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
 * INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
 * AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
 * AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
 * OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 * SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 * INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 * CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
 * ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
 * POSSIBILITY OF SUCH DAMAGE.
 */

/**
 * Live Rule Navigator, compatibility with OPNsense versions without the live log extension point:
 * at boot, put the one-line include back into fw_log.volt when an update replaced it (fallback for
 * the pkg trigger share/pkg/triggers/liverulenav.ucl). Idempotent, the result goes to syslog.
 * Installed by install/dev-install.sh only when the core lacks the extension point.
 */

function liverulenav_compat_configure()
{
    return [
        'bootup' => ['liverulenav_compat_ensure_hook'],
    ];
}

function liverulenav_compat_ensure_hook($verbose = false)
{
    $script = '/usr/local/opnsense/scripts/liverulenav/patch_fwlog.sh';
    if (is_executable($script)) {
        mwexec($script . ' ensure');
    }
}
