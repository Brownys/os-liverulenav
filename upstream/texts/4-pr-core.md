<!--
Open with (from the opnsense-core clone, after the issue exists and the core team agreed):
  gh pr create --repo opnsense/core --base master --head Brownys:live-log-extension-point --title "..." --body-file ..\opnsense\upstream\texts\4-pr-core.md
Remove this comment block and replace CORE_ISSUE first.
Title: Firewall: Log Files: Live View - add an extension point to the details dialog
-->

Closes #CORE_ISSUE

### What

A minimal extension point for the details dialog of *Firewall → Log Files → Live View*:

- `fw_log.volt`: the BootstrapDialog's `onshown` triggers
  `$(document).trigger('firewall_log_details', [Object.assign({}, sender_details), dialogRef.getModalBody()])`.
  Handlers get a copy of the log record, so they cannot change the row's data.
- `FirewallController::logAction()` collects `/usr/local/opnsense/www/js/diagnostics/fw_log/*.js`
  into `log_extensions` (with `?v=<mtime>`), and the template includes them at the end of the page.

### Why

Lets plugins add information about a log entry without patching `fw_log.volt`. First user:
[os-liverulenav](https://github.com/Brownys/os-liverulenav), which resolves an entry to its
configured rule, including NAT entries (opnsense/plugins#PLUGIN_ISSUE).

### Impact

Without scripts in that directory nothing changes: no extra requests, no markup change. The event
fires once per opened dialog.

### How to test

- [ ] Open *Firewall → Log Files → Live View*, open the details of an entry: dialog unchanged, no
      errors in the browser console.
- [ ] Create `/usr/local/opnsense/www/js/diagnostics/fw_log/test.js`:
      ```js
      $(document).on('firewall_log_details', function (event, record, $body) {
          $body.append($('<p/>').text('rule: ' + (record.label || record.rid || '-')));
      });
      ```
      Reload the page: the script is loaded with `?v=…`; every opened dialog shows the line, for
      entries with and without rule id.
- [ ] Change a value in `record` inside the handler, reopen the dialog: the table is unaffected.
- [ ] Remove `test.js`, reload: no script tag, dialog as before.

### Disclosure

Written with the help of Claude Code (model Claude Opus 5.5, Anthropic); reviewed and tested by me
on OPNsense 26.7.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
