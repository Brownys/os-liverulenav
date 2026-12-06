<!--
Repository: https://github.com/opnsense/core/issues/new/choose  →  Feature request
Title: Firewall: Log Files: Live View - extension point for the details dialog
-->

**Important notices**

- [x] I have read the contributing guide lines at https://github.com/opnsense/core/blob/master/CONTRIBUTING.md
- [x] I have searched the existing issues and I'm convinced that mine is new.

**Is your feature request related to a problem? Please describe.**

Plugins cannot add information to the details dialog of *Firewall → Log Files → Live View*
without changing `fw_log.volt`. I built a plugin that resolves a log entry to its configured rule,
including NAT entries, which carry no rule id
([os-liverulenav](https://github.com/Brownys/os-liverulenav), discussed in the forum: LINK).
Today it can only hook into the dialog by patching the core template.

**Describe the solution you'd like**

A minimal, opt-in extension point:

- When the details dialog is shown, `fw_log.volt` triggers the jQuery event
  `firewall_log_details` with a copy of the log record and the dialog body:
  `$(document).on('firewall_log_details', function (event, record, $body) { ... })`.
- `FirewallController::logAction()` collects the scripts in
  `/usr/local/opnsense/www/js/diagnostics/fw_log/*.js` (with an mtime cache buster) and the page
  includes them at the end.

Without scripts in that directory the page behaves exactly as before. 17 lines in total, branch:
https://github.com/Brownys/core/compare/master...live-log-extension-point

**Describe alternatives you've considered**

- Patching `fw_log.volt` from the plugin: breaks on every core update, needs a pkg trigger to
  re-apply, not acceptable for an official plugin.
- Observing the BootstrapDialog via `shown.bs.modal` and reading the table cells: works without
  core changes, but depends on the dialog's markup and still needs a way to load the script.

**Additional context**

Happy to adapt naming, the directory or the event arguments to whatever fits OPNsense best.
The code was written with the help of Claude Code (Claude Opus 5.5); I reviewed and tested it on
OPNsense 26.7.
