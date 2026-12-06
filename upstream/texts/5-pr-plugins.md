<!--
Open with (from the opnsense-plugins clone, only after the core PR is merged and the issue agreed):
  gh pr create --repo opnsense/plugins --base master --head Brownys:net/liverulenav --title "..." --body-file ..\opnsense\upstream\texts\5-pr-plugins.md
Remove this comment block and replace PLUGIN_ISSUE / CORE_PR first.
Title: net/liverulenav: new plugin, resolve firewall live log entries to their rules
-->

Closes: #PLUGIN_ISSUE

### What

New plugin **os-liverulenav** (*Live Rule Navigator*): an "Associated Rule" section in the details
dialog of *Firewall → Log Files → Live View* with the configured rule behind a log entry, its key
settings, *Open Rule* / *Open Rule List* and a logging toggle. Covers filter rules,
source/destination/one-to-one NAT, NPTv6, automatic rules and UPnP mappings.

Requires the live log extension point from opnsense/core#CORE_PR (event `firewall_log_details`).

### How it works

| Part | File |
|---|---|
| API `/api/liverulenav/resolve/{lookup,setLog,strings}`, ACL checks, logging change via the rule's model | `Api/ResolveController.php`, `ACL/ACL.xml` |
| Dialog extension | `www/js/diagnostics/fw_log/liverulenav.js` |
| NAT resolution: active rule (`pfctl -vv -s nat`) → packet check → alignment with `/tmp/rules.debug` → verbatim match against the generated rule text | `scripts/liverulenav/resolve.py`, `lib/pfnat.py`, `nat_rule_map.php` |
| Per-reload snapshots (rule number → item) for older entries, 14 days / 200 reloads | `lib/snapshots.py`, `plugins.inc.d/liverulenav.inc` |
| configd actions `resolve`, `map`, `verify`, `snapshot`, `selftest` | `actions_liverulenav.conf` |

Design rules: nothing is guessed (ambiguous or inconsistent results are flagged and read-only),
writes only after a server-side re-resolution yields the same unambiguous rule and only with the
rule page's privilege, active pf rules are never touched.

Points I'd like your opinion on:
- `nat_rule_map.php` reads `\OPNsense\Firewall\Plugin::$natRules` via reflection to keep the
  `#ref` of plugin rules (falls back to text-only matching).
- The snapshot is triggered from the `rules_source_nat` hook, which runs after a successful load.

### How to test

Setup: OPNsense with the core extension point, a few outbound NAT rules and port forwards with
logging enabled; optionally os-upnp with *Log packets*.

- [ ] `configctl liverulenav selftest` → all checks ok.
- [ ] `configctl liverulenav verify nat` → counts of active and generated translation rules match.
- [ ] Filter rule entry: *Associated Rule* shows the rule, *Open Rule* opens it.
- [ ] Outbound NAT entry (`nat rule`): resolved to the right rule, also with two rules sharing a
      description; *Open Rule* filters the NAT list to it.
- [ ] Port forward entry: resolved to the destination NAT rule.
- [ ] Automatic outbound NAT / anti-lockout entry: marked as generated, read-only, *Open
      Configuration* opens the setting.
- [ ] UPnP mapping entry: client, ports, description and expiry shown.
- [ ] *Disable Logging*: confirmation → "saved, not yet applied" → Apply on the rule page →
      config history entry; the dialog then shows the applied state.
- [ ] Reload the filter, open an entry from before the reload: resolved against the earlier
      ruleset or flagged as such.
- [ ] Entry without rule (reason `fragment`/`state-mismatch`): explained, no error.
- [ ] User with only the live log and plugin privilege: no links, logging toggle disabled; API
      `setLog` returns a permission error.
- [ ] Uninstall: `/var/db/liverulenav` and `/tmp/liverulenav_natmap.json` are gone.

Unit tests with fixtures from real rulesets: https://github.com/Brownys/os-liverulenav/tree/main/tests

### Disclosure

Written with the help of Claude Code (model Claude Opus 5.5, Anthropic); I specified the
behaviour, reviewed the changes and tested them on OPNsense 26.7.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
