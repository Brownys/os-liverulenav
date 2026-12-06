# Development history

Versions before the first upstream submission (developed and tested on OPNsense 26.7).

## 1.0

* German translation (own gettext catalog, falls back to the core catalog)
* PF rule number shown for every resolved entry
* Acceptance check against the requirements (docs/ABNAHME.md)

## 0.9

* Live log hook restored automatically after core updates (pkg trigger,
  boot time fallback), result logged to syslog
* Compatibility decided by the live log dialog layout; untested OPNsense
  series are accepted with a warning (LRN_STRICT=1 refuses them)
* Selftest: configctl liverulenav selftest
* "Configuration changed since last apply" only when the change concerns
  the resolved rule
* Log entries without rule (e.g. invalid fragments) explained instead of
  reported as error

## 0.6

* Automatically generated rules (automatic outbound NAT, anti-lockout,
  plugin rules, NAT reflection) are marked read-only and link to the
  configuration that generates them
* UPnP / PCP port mappings (miniupnpd anchor): internal client, ports,
  description and lease expiry, links to UPnP status and settings
* Legacy filter rules are shown read-only instead of "removed"

## 0.5

* Ruleset snapshots on every firewall reload: log entries written before a
  reload are resolved against the ruleset active at that time
* Structural check of every pf rule against its generated rule
* Diagnostics: configctl liverulenav verify nat

## 0.3

* Enable / disable logging of an unambiguously resolved rule (with confirmation,
  server side re-validation, audit trail and config revision)
* Apply from the dialog, saved and applied state shown separately

## 0.2

* "Associated Rule" section in the live log detail dialog
* Open Rule / Open Rule List / Refresh

## 0.1

* Resolver for nat, rdr and binat log entries
