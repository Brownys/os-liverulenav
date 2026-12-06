<!--
Repository: https://github.com/opnsense/core/issues/new/choose  →  Feature request
Title: Firewall: Log Files: Live View - extension point for the details dialog
Replace https://forum.opnsense.org/index.php?topic=53515.0. Remove this comment block before submitting.
-->
**Important notices**

Before you add a new report, we ask you kindly to acknowledge the following:

- [x] I have read the contributing guidelines at https://github.com/opnsense/core/blob/master/CONTRIBUTING.md
- [x] I am convinced that my issue is new after having checked both open and closed issues at https://github.com/opnsense/core/issues?q=is%3Aissue
- [x] AI tools were used to create at least part of the text submitted herewith.

If AI was used, please disclose:

- Model used: Claude Opus 5.5 (Anthropic), via Claude Code
- Extent of AI involvement: code and text were drafted with the AI; I specified the behaviour, reviewed the result and tested it on OPNsense 26.7.

**Is your feature request related to a problem? Please describe.**

For the purpose of showing additional information about a log entry in the details dialog of
*Firewall → Log Files → Live View*, I am missing a way for plugins to extend that dialog without
changing `fw_log.volt`. My use case is a plugin that resolves a log entry to its configured rule,
including NAT entries, which carry no rule id
([os-liverulenav](https://github.com/Brownys/os-liverulenav)). Today it can only hook into the
dialog by patching the core template.

**Describe the solution you like**

A minimal, opt-in extension point:

- When the details dialog is shown, `fw_log.volt` triggers the jQuery event
  `firewall_log_details` with a copy of the log record and the dialog body:
  `$(document).on('firewall_log_details', function (event, record, $body) { ... })`.
- `FirewallController::logAction()` collects the scripts in
  `/usr/local/opnsense/www/js/diagnostics/fw_log/*.js` (with an mtime cache buster) and the page
  includes them at the end.

Without scripts in that directory the page behaves exactly as before. 17 lines in total; a pull
request follows with this issue.

**Describe alternatives you considered**

- Patching `fw_log.volt` from the plugin: breaks on every core update and needs a pkg trigger to
  re-apply it, not acceptable for an official plugin.
- Observing the BootstrapDialog via `shown.bs.modal` and reading the table cells: needs no core
  change for the dialog itself, but depends on its markup and still needs a way to load the script.

**Additional context**

Forum thread: https://forum.opnsense.org/index.php?topic=53515.0

Happy to adapt naming, the directory or the event arguments to whatever fits OPNsense best.
