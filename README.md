# Live Rule Navigator for OPNsense

**Jump from a firewall live log entry to the rule that produced it, including NAT rules.**

Live Rule Navigator adds an *Associated Rule* section to the details dialog of
**Firewall → Log Files → Live View**: the configured rule behind a log entry, its settings and
state, a direct jump to it and a logging toggle. It works for firewall rules, source, destination
and one-to-one NAT, automatically generated rules and UPnP port mappings.

![Associated Rule section in the live log details dialog](docs/images/dialog-firewall-rule.png)
<!-- screenshot: details dialog of a firewall rule with the Associated Rule section -->

## The problem

The live log tells *that* a rule matched, not always *which* configured rule it was.

- Firewall rules carry a rule id, which already links to the rule.
- **NAT entries carry no rule id at all.** The dialog shows the internal pf rule number and the
  generic label `nat rule`. Finding the responsible source NAT or port forward means comparing
  addresses, ports, interfaces and aliases by hand against the NAT pages.
- pf rule numbers change with every ruleset reload, so an older log entry may point to a rule that
  has since moved.
- Turning logging of a noisy rule off means: find the rule, edit, save, apply.

## What it does

| | |
|---|---|
| **Identify the rule** | Firewall rules (interface, floating, legacy) by their rule id. Source NAT, destination NAT (port forwards), one-to-one NAT and NPTv6 entries without rule id are resolved through the active pf ruleset, see [How NAT entries are resolved](#how-nat-entries-are-resolved). |
| **Show it** | Description, rule type, UUID, pf rule number, interface, protocol, source and destination with aliases, translation target, logging and enabled state, and how certain the match is. |
| **Jump to it** | *Open Rule* opens the rule page filtered to exactly this rule, *Open Rule List* the page itself, both in a new tab, so filters and buffered entries of the live view stay as they are. |
| **Toggle logging** | *Enable / Disable Logging* with a confirmation, for unambiguously identified rules only. The change is saved like an edit in the rule dialog (configuration history, audit field) and applied with the page's own *Apply*; saved and applied state are shown separately. |
| **Automatic rules** | Automatic outbound NAT, anti-lockout, NAT reflection and rules created by plugins are marked as generated, stay read-only and link to the setting that creates them (*Open Configuration*). |
| **UPnP** | Port mappings of the UPnP plugin (anchor `miniupnpd`) show internal client with host name, internal and external port, protocol, description and lease expiry, with links to *Active Maps* and the UPnP settings. |
| **Older entries** | The rule number → rule mapping is recorded on every ruleset reload, so an entry written before a reload is resolved against the ruleset that was active at its time. |
| **Honest about doubt** | Ambiguous or unverifiable matches are flagged (e.g. *Not unique*, *Log entry is older than the last ruleset reload*), list possible candidates and never allow a change. |

![NAT entry resolved to its source NAT rule](docs/images/dialog-nat-rule.png)
<!-- screenshot: details dialog of a "nat rule" entry resolved to e.g. a source NAT rule -->

![Confirmation before logging is disabled](docs/images/confirm-logging.png)
<!-- screenshot: confirmation dialog of Disable Logging -->

## How NAT entries are resolved

pf's classic translation rules (`nat`, `rdr`, `binat`) can carry neither a `label` nor a rule
identifier, so a log entry only says "translation rule number *n* matched". Live Rule Navigator
turns that number into a configuration item in four checked steps:

1. **Active rule.** pf numbers each translation kind separately; `pfctl -vv -s nat` gives the
   active rule `@n` of the logged kind.
2. **Packet check.** That rule must be able to match the logged packet: interface, address family,
   protocol, addresses (tables are tested with `pfctl -t … -T test`) and ports.
3. **Generated ruleset.** The translation lines of `/tmp/rules.debug` are expanded like pfctl does
   (macros, lists, address families) and aligned with the active rules. Every pair is compared
   structurally; a count or pair mismatch marks the result as inconsistent instead of guessing.
4. **Configuration item.** The rule text every configured item generates is rendered with
   OPNsense's own rule generators and compared verbatim with the line from step 3, so rules with
   identical descriptions are still told apart. Identical lines are attributed by order.

A ruleset snapshot (number → item) is stored after every successful reload (content-addressed,
14 days, at most 200 reloads). Entries close to a reload, or from a period without snapshot, are
flagged instead of being attributed to a ruleset they may not belong to.

## Requirements

- OPNsense 26.7 or later.
- The live log extension point of OPNsense core: the details dialog triggers the event
  `firewall_log_details` and the page loads scripts from `/ui/js/diagnostics/fw_log/`
  (proposed to [opnsense/core](https://github.com/opnsense/core), patch in
  [upstream/core/](upstream/core/)). On versions without it, the developer installer adds a
  one-line include to the live log template instead (see [Compatibility mode](#compatibility-mode)).
- Optional: the UPnP plugin (`os-upnp`) with *Log packets* enabled for UPnP details.

## Installation

### As a plugin

Once accepted upstream: **System → Firmware → Plugins**, install `os-liverulenav`.

### On a test firewall (from this repository)

Copy the repository to the firewall and run the installer as root:

```sh
scp -r . root@firewall:/root/liverulenav
ssh root@firewall
sh /root/liverulenav/install/dev-install.sh install
```

The installer checks the system, copies the files (recording them for a clean uninstall), restarts
configd and finishes with a selftest:

```
  [  ok  ] opnsense_version     26.7.10p2 (tested: 26.7)
  [  ok  ] live_log_hook        compatibility include applied
  [  ok  ] alignment            binat 0/0, nat 32/32, rdr 58/58
  [  ok  ] snapshots            9 periods stored, current ruleset recorded
  ...
liverulenav: selftest ok
```

To remove everything again, including snapshots and backups:

```sh
sh /root/liverulenav/install/dev-install.sh uninstall
```

Remove the old copy before copying a new version (`rm -rf /root/liverulenav`), `scp -r` does not
delete files.

## Usage

1. Open **Firewall → Log Files → Live View** and click the info icon of an entry.
2. The *Associated Rule* section below the log fields shows the rule and how it was identified.
3. Use *Open Rule*, *Open Rule List*, *Open Configuration* (generated rules) or the logging button.
   After changing logging, *Apply* activates the change.
4. The refresh button resolves the entry again, e.g. after a configuration change.

## Testing

Unit tests (run anywhere with Python 3; the snapshot store tests need POSIX file locking and run
on the firewall):

```sh
python3 -B -m unittest discover -s tests -v
```

On the firewall:

```sh
configctl liverulenav selftest
configctl liverulenav verify nat
configctl liverulenav resolve nat nat 4 -1 - pppoe0 4 udp 172.16.10.60 198.51.100.20 52929 22222 -
```

`verify nat` aligns and pair-checks all translation rules of the active ruleset; `resolve nat`
takes action, rule number, subrule number, anchor, interface, IP version, protocol, source,
destination, ports and timestamp (`-` for empty values) as shown in the log entry.

Manual test checklist:

- [ ] Firewall rule with rule id: matched, *Open Rule* opens the rule.
- [ ] Source NAT entry (`nat rule`): matched to the right rule, *Open Rule* filters the list to it.
- [ ] Port forward entry: matched to the destination NAT rule.
- [ ] Logging toggle: confirmation, "saved, not yet applied", *Apply*, configuration history entry.
- [ ] Entry from before a ruleset reload: resolved against the ruleset of its time (*historical*).
- [ ] Entry without rule (e.g. reason `fragment`): explained, no error.
- [ ] User without the rule page privilege: no links, logging button disabled.
- [ ] Live view filters and buffered entries unchanged after using the links.

The acceptance test against the original requirements is documented in German in
[docs/ABNAHME.md](docs/ABNAHME.md).

## Security

- Uses the OPNsense session and ACLs: the API has its own privilege
  (*Diagnostics: Firewall Live View: Rule Navigator*); links are only offered for pages the user may
  open; changing logging additionally requires the privilege of the rule's page and is refused for
  read-only users.
- POST requests use the GUI's CSRF protection; all parameters passed to the backend are validated
  against strict patterns (rule numbers, UUIDs, IP addresses, interface names).
- The logging change is made through the rule's model like an edit in its dialog. The log entry is
  resolved again on the server and the change is refused unless that yields the same,
  unambiguous rule.
- Active pf rules are never modified; nothing leaves the firewall.

## Limitations

- The NAT pages of 26.7 cannot open a rule's edit dialog from a URL; *Open Rule* filters the list
  to the rule instead.
- NAT resolution depends on the active and the generated ruleset being consistent; when they are
  not (e.g. after a failed reload), the result is flagged and read-only.
- Plugin-generated NAT rules are attributed with help of a private property of the core rule
  generator (read via reflection, with a text-only fallback).

## Compatibility mode

On OPNsense versions without the live log extension point, `install/dev-install.sh` also installs
the files under [compat/](compat/): a one-line include appended to `fw_log.volt` (with
compatibility check, backup and verification), a pkg trigger and a boot hook that restore it after
a core update replaced the template. The include is removed on uninstall. These files are not part
of the upstream plugin.

## Translations

All texts are English `gettext()` literals, so they are collected by
[opnsense/lang](https://github.com/opnsense/lang) like any other plugin text. Until a text is
translated there, the optional catalog of this repository is used (currently German,
[lang/de_DE.po](lang/de_DE.po), compiled with `python lang/compile.py`).

## Repository layout

```
Makefile, pkg-descr, +POST_INSTALL.post, +PRE_DEINSTALL.pre   plugin package (opnsense/plugins)
src/opnsense/mvc/app/controllers/OPNsense/LiveRuleNav/        API: /api/liverulenav/resolve/*
src/opnsense/mvc/app/models/OPNsense/LiveRuleNav/ACL/          privilege
src/opnsense/www/js/diagnostics/fw_log/liverulenav.js          dialog extension
src/opnsense/scripts/liverulenav/                              resolver (Python), configuration map (PHP)
src/opnsense/service/conf/actions.d/                           configd actions
src/etc/inc/plugins.inc.d/liverulenav.inc                      ruleset snapshot after reloads
compat/                                                        hook for versions without extension point
install/dev-install.sh                                         installer for test firewalls
tests/                                                         unit tests with fixtures
lang/                                                          translations
upstream/                                                      core patch and submission helpers
docs/                                                          acceptance test, development history
```

## Contributing

This project is being proposed to OPNsense: a small core change (the live log extension point)
and the plugin `net/liverulenav`. Feedback is welcome in the issues of this repository or in the
OPNsense forum.

Parts of this project were developed with the help of an AI assistant (Claude Opus 5.5 by
Anthropic); all changes were reviewed and tested on a real OPNsense installation.

## License

BSD 2-Clause, see [LICENSE](LICENSE). Copyright (C) 2026 Stephan Brauny.
