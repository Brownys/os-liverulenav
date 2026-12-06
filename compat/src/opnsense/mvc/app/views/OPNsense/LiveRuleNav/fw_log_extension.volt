{#
 # Live Rule Navigator - compatibility include for OPNsense versions without the live log
 # extension point (event "firewall_log_details", scripts from /ui/js/diagnostics/fw_log/).
 #
 # Appended to OPNsense/Diagnostics/fw_log.volt as one line by patch_fwlog.sh; loads the
 # same script the extension point would load. Failing here never affects the live log.
 #}
<script src="/ui/js/diagnostics/fw_log/liverulenav.js?v=1.0.0"></script>
