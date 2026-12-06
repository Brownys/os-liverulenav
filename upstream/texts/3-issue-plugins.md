<!--
Repository: https://github.com/opnsense/plugins/issues/new/choose  →  Feature request
Title: net/liverulenav: new plugin, resolve firewall live log entries to their rules
Replace https://forum.opnsense.org/index.php?topic=53515.0 and CORE_ISSUE. Remove this comment block before submitting.
-->
**Important notices**
Before you add a new report, we ask you kindly to acknowledge the following:

- [x] I have read the contributing guide lines at https://github.com/opnsense/plugins/blob/master/CONTRIBUTING.md
- [x] I have searched the existing issues, open and closed, and I'm convinced that mine is new.
- [x] When the request is meant for an existing plugin, I've added its name to the title.

**Is your feature request related to a problem? Please describe.**
The live log shows *that* a rule matched but, for NAT entries, not *which* configured rule: there
is no rule id, only `nat rule` and a pf rule number that changes with every reload. Finding the
outbound NAT rule or port forward behind an entry means comparing interfaces, addresses and
aliases by hand. Automatic rules and UPnP mappings have the same problem.

**Describe the solution you'd like**
I'd like to contribute the plugin **os-liverulenav** (*Live Rule Navigator*). It adds an
"Associated Rule" section to the details dialog of *Firewall → Log Files → Live View*:

- identifies the rule: filter rules by rule id; source, destination, one-to-one NAT and NPTv6
  through the active ruleset (`pfctl -vv -s nat`, structural check against the packet, alignment
  with `/tmp/rules.debug`, verbatim match against the text the configured rules generate);
  automatic rules with a link to the setting that creates them; UPnP mappings with client and
  lease expiry;
- shows the rule's key settings and offers *Open Rule* / *Open Rule List* in a new tab;
- toggles logging after confirmation, saved through the rule's model and applied with the page's
  own Apply, only for unambiguous matches and users with the rule page's privilege;
- keeps per-reload snapshots so older entries resolve against the ruleset active at their time;
  ambiguous or unverifiable results are flagged and read-only.

It integrates no external service; it is a GUI/API extension of the firewall log. Repository
with README, screenshots and tests: https://github.com/Brownys/os-liverulenav
Prepared branch: https://github.com/Brownys/plugins/compare/master...net/liverulenav

It needs a small extension point in the live log details dialog, proposed in opnsense/core#CORE_ISSUE.

**Describe alternatives you've considered**
- Asking for this in core instead of a plugin: the NAT resolution (about 1,600 lines) seemed too
  specialised for core; I'm open to moving parts there if you prefer.
- A standalone page instead of the dialog extension: loses the context of the log entry.

**Additional context**
Size: the initial code is about 3,000 lines (PHP controller and rule map, Python resolver,
JavaScript). As CONTRIBUTING notes that large initial codebases are hard to review, I can submit
it in stages:

1. filter rules, links and logging toggle (controller, ACL, JavaScript);
2. NAT resolution (resolver, rule map, configd actions);
3. ruleset snapshots and UPnP details.

I intend to maintain it (`PLUGIN_MAINTAINER=development@die-braunys.de`). Unit tests with
fixtures from real rulesets and a `configctl liverulenav selftest` are in the repository above.

Forum thread: https://forum.opnsense.org/index.php?topic=53515.0

AI disclosure: the code was written with the help of Claude Code (model Claude Opus 5.5,
Anthropic). I specified the behaviour, reviewed the changes and tested them on my own OPNsense 26.7
installation.
