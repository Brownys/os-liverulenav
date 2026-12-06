<!--
Repository: https://github.com/opnsense/plugins/issues/new/choose  →  Feature request / new plugin
Title: net/liverulenav: new plugin, resolve firewall live log entries to their rules
-->

**Important notices**

- [x] I have read the contributing guide lines at https://github.com/opnsense/plugins/blob/master/CONTRIBUTING.md
- [x] I have searched the existing issues and I'm convinced that mine is new.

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

Repository with README, screenshots and tests: https://github.com/Brownys/os-liverulenav
Prepared branch: https://github.com/Brownys/plugins/compare/master...net/liverulenav

**Dependencies**

The plugin needs a small extension point in the live log details dialog, proposed in
opnsense/core#CORE_ISSUE. It should only be merged after that.

**Size and review**

The initial code is about 3,000 lines (PHP controller and rule map, Python resolver, JavaScript),
which is more than CONTRIBUTING recommends. If it helps the review, I can submit it in stages:

1. filter rules, links and logging toggle (controller, ACL, JavaScript);
2. NAT resolution (resolver, rule map, configd actions);
3. ruleset snapshots and UPnP details.

**Maintenance**

I intend to maintain it (`PLUGIN_MAINTAINER=development@die-braunys.de`). Unit tests with fixtures
from real rulesets and a `configctl liverulenav selftest` are in the repository above.

**AI disclosure**

The code was written with the help of Claude Code (model Claude Opus 5.5, Anthropic). I specified
the behaviour, reviewed the changes and tested them on my own OPNsense 26.7 installation.
