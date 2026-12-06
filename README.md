# os-liverulenav – OPNsense Live Rule Navigator

Erweitert **Firewall → Log Files → Live View → Detailed rule info** um den Bereich
**Associated Rule**: die verantwortliche Konfigurationsregel, ihr Status und ein Absprung
zur Regel. Dies gilt auch für NAT-Einträge, die im Log keine Rule ID tragen.

Stand: **1.0**. Die Abschlussprüfung gegen alle Akzeptanzkriterien steht in
[docs/ABNAHME.md](docs/ABNAHME.md), dort auch die noch offenen Tests auf dem System.

Das Logging lässt sich nur bei eindeutiger Zuordnung umschalten (FR-04): nach Bestätigung,
mit erneuter serverseitiger Prüfung (`POST /api/liverulenav/resolve/set_log`), Audit-Eintrag
und Konfigurationsrevision. Danach zeigt der Dialog „gespeichert, nicht angewendet“ mit einer
Apply-Schaltfläche, die den Apply-Endpunkt der jeweiligen Regelseite nutzt.

## Funktionsweise

| Logeintrag | Weg zur Regel |
|---|---|
| `pass` / `block` mit UUID als `rid` | Filter-Modell → Details; Absprung über den Core-Mechanismus `rule_lookup` |
| `pass` / `block` mit UUID, die nicht im Filter-Modell steht | Legacy-Regel aus `filter list non_mvc_rules`, nur lesend |
| `pass` / `block` mit Hash als `rid` | `filter list non_mvc_rules`, als automatisch generiert gekennzeichnet, Absprung zur erzeugenden Seite (`ref`) |
| `nat` / `rdr` / `binat` (ohne `rid`) | siehe unten |
| Eintrag mit `anchorname` und ohne `rid` (z. B. miniupnpd) | PF-Regel aus dem Anchor (`pfctl -a`), als dynamisch gekennzeichnet |

**Automatische Regeln** (FR-06) bleiben nur lesend und verweisen auf die Stelle, an der sie
entstehen („Open Configuration“):

| Herkunft | Absprung |
|---|---|
| Automatische Outbound-NAT-Regel | `/ui/firewall/source_nat` (Outbound-NAT-Modus) |
| Anti-Lockout | `/system_advanced_firewall.php` |
| Von einem Plugin erzeugt (z. B. Captive Portal) | die im Regelobjekt hinterlegte Seite (`#ref`), nur lokale Pfade |
| NAT-Reflection einer Port-Forward-/1:1-Regel | die erzeugende Regel selbst, mit Hinweis |

Alle Absprünge werden gegen die ACL des Benutzers geprüft.

**UPnP / PCP** (FR-07, Plugin os-upnp): Regeln im Anchor `miniupnpd` werden aus
`pfctl -a miniupnpd` gelesen und mit den Leases (`/var/run/miniupnpd.leases`) verknüpft.
Angezeigt werden interner Client (mit Hostname per Reverse-Lookup), interner und externer
Port, Protokoll, Beschreibung und Ablauf („Permanent“ bei Lease-Dauer 0). Die Absprünge
führen zu „Active Maps“ (`/status_upnp.php`) und zu den Einstellungen (`/services_upnp.php`).
Damit UPnP-Pakete überhaupt im Live-Log erscheinen, muss in den UPnP-Einstellungen das
Paket-Logging aktiv sein.

**NAT-Zuordnung** (`scripts/liverulenav/resolve.py`, `lib/pfnat.py`):

1. pf nummeriert `nat`-, `rdr`- und `binat`-Regeln jeweils getrennt ab 0. Aus
   `pfctl -vv -s nat` wird die aktive Regel `@rulenr` der passenden Art gelesen.
2. Diese Regel wird gegen das geloggte Paket geprüft: Interface, IP-Version, Protokoll,
   Adressen (Tabellen über `pfctl -T test`) und Ports.
3. Die NAT-Zeilen in `/tmp/rules.debug` werden mit Makro- und Listen-Expansion
   (wie pfctl) auf die pf-Nummern abgebildet. Jedes Paar aus pf-Regel und Zeile wird zusätzlich
   strukturell geprüft: Art, Interface, Adressfamilie, Protokoll, Übersetzungsziel und Anchor.
   Passt die Gesamtzahl nicht oder weicht ein Paar ab, wird die Zuordnung als inkonsistent
   markiert. Diagnose für alle Regeln: `configctl liverulenav verify nat`.
4. `nat_rule_map.php` erzeugt mit **den Regelgeneratoren von OPNsense selbst**
   (`SNatRule`, `ForwardRule`, `DNatRule`, `NptRule`) den Text jeder konfigurierten Regel,
   jeweils mit Modell und UUID. Die Zuordnung erfolgt über exakten Textvergleich, nicht nur
   über die Beschreibung (siehe Anforderung 6.3). Identische Zeilen werden in der
   Reihenfolge ihres Auftretens zugeordnet. NAT-Reflection-Zeilen werden der erzeugenden
   Port-Forward- bzw. 1:1-Regel zugeordnet und als „abgeleitet“ markiert.

**Historische Logeinträge** (0.5, Anforderung 6.5): Nach jedem erfolgreichen Laden des
Regelsatzes speichert das Plugin die Zuordnung „pf-Nummer → Regel“ als Schnappschuss unter
`/var/db/liverulenav/snapshots`. Identische Regelsätze teilen sich eine Datei, aufbewahrt
werden 14 Tage bzw. höchstens 200 Ladevorgänge. Ein älterer Logeintrag wird gegen den
Regelsatz aufgelöst, der zu seinem Zeitpunkt aktiv war (Kennzeichnung `historical`).
Unsicher bleiben und als `log_predates_reload` gesperrt werden:

- Einträge innerhalb von 5 s um einen Reload.
- Einträge aus Zeiträumen ohne Schnappschuss, z. B. vor der Installation des Plugins.
- Ladevorgänge, deren Schnappschuss ausgefallen ist. Dafür schreibt der Hook bei jedem
  Laden synchron eine Markierung.

Auslöser ist der Plugin-Hook `rules_source_nat` (`src/etc/inc/plugins.inc.d/liverulenav.inc`).
Ihn ruft `filter_configure_sync()` nur nach erfolgreichem `pfctl -f` auf. Einen eigenen Hook
„Regelsatz geladen“ bietet der Core nicht. Der Schnappschuss läuft im Hintergrund über
configd und verzögert den Reload nicht. Fehlt der Schnappschuss des aktuellen Regelsatzes,
erzeugt ihn die erste Abfrage, aber nur, wenn er nachweislich zum aktiven pf-Regelsatz passt.

**Kennzeichnungen** (FR-05, 6.5):

- `historical`: Aufgelöst gegen den Regelsatz zum Zeitpunkt des Logeintrags.
- `log_predates_reload`: Der Logeintrag ist älter als der letzte Reload, und für seinen Zeitraum gibt es keinen sicheren Schnappschuss.
- `config_changed_since_reload`: Die aktuelle Konfiguration erzeugt für genau diese Regel eine andere Zeile als die geladene (z. B. Logging umgeschaltet, nicht angewendet). Andere gespeicherte Änderungen lösen sie nicht aus.
- `last_load_failed`: Der letzte Ladevorgang ist fehlgeschlagen, der aktive Regelsatz kann abweichen.
- `alignment_inconsistent`: Erzeugter und aktiver Regelsatz passen nicht zusammen.
- `packet_mismatch`: Die Regel kann das geloggte Paket nicht getroffen haben.
- `rule_removed`: Die Regel existiert nicht mehr.
- `auto_generated`, `dynamic`: automatisch erzeugte bzw. dynamische Regel (z. B. UPnP).
- `no_privilege`: Der Benutzer darf die Regelseite nicht sehen.

Die API liefert zusätzlich `writable`. Das ist nur `true` bei eindeutiger, validierter und
aktueller Zuordnung einer bearbeitbaren Regel. Spätere schreibende Aktionen sind daran
gebunden (FR-08, AC-09, AC-12).

**Absprung** (FR-03): `/ui/firewall/{filter|source_nat|d_nat|one_to_one|npt}#search=<uuid>`
filtert die Regelliste auf genau diese Regel. Die Grid-Suche umfasst die UUID. Direkt in den
Bearbeitungsdialog (`#edit=`) zu springen unterstützt `nat_rule.volt` in 26.7 nicht, das
wäre eine Core-Änderung. Links öffnen in einem neuen Tab, die Live-Ansicht bleibt mit Filtern
und Puffer erhalten (FR-09).

## Aufbau (Konventionen gemäß docs.opnsense.org/development)

```
Makefile, pkg-descr, +POST_INSTALL.post, +PRE_DEINSTALL.pre    Plugin-Paket (opnsense/plugins)
src/opnsense/mvc/app/controllers/OPNsense/LiveRuleNav/Api/ResolveController.php
                                                  GET /api/liverulenav/resolve/lookup
src/opnsense/mvc/app/models/OPNsense/LiveRuleNav/ACL/ACL.xml    eigenes Privileg
src/opnsense/mvc/app/views/OPNsense/LiveRuleNav/fw_log_extension.volt
                                                  übersetzte Texte (lang._) + Script
src/opnsense/www/js/liverulenav.js                 Dialog-Erweiterung
src/opnsense/service/conf/actions.d/actions_liverulenav.conf    configd: resolve nat, map nat, verify nat, snapshot, selftest
src/etc/inc/plugins.inc.d/liverulenav.inc         Snapshot-Hook, Hook-Prüfung beim Booten
src/share/pkg/triggers/liverulenav.ucl            Hook nach Core-Update wiederherstellen
src/share/locale/<sprache>/LC_MESSAGES/liverulenav.mo   übersetzte Texte (aus lang/*.po)
lang/                                             Übersetzungsquellen und Compiler
docs/ABNAHME.md                                   Abschlussprüfung
src/opnsense/scripts/liverulenav/                  Resolver (Python), Konfig-Abbildung (PHP), Patch
tests/                                            Offline-Tests mit Fixtures
```

Die Erweiterung ist nicht-invasiv. Am Core ändert sich genau **eine Zeile** am Ende von
`fw_log.volt`:
`{{ partial('OPNsense/LiveRuleNav/fw_log_extension') }}{# liverulenav #}`.
`patch_fwlog.sh` setzt diese Zeile mit Kompatibilitätsprüfung, Sicherung (die letzten 5
unter `/var/db/liverulenav`) und Nachkontrolle und entfernt sie beim Deinstallieren wieder
(NFR-04).

## Updates und Kompatibilität (0.9)

Ein OPNsense-Update ersetzt `fw_log.volt` und damit die Hook-Zeile. Sie wird automatisch
wieder gesetzt (NFR-05):

1. **pkg-Trigger** `/usr/local/share/pkg/triggers/liverulenav.ucl` (Lua, pkg akzeptiert keine
   Shell-Trigger): pkg führt ihn am Ende jeder
   Paketaktion aus, die Dateien in `views/OPNsense/Diagnostics` installiert, also beim
   Core-Update. Er ruft `patch_fwlog.sh ensure`.
2. **Beim Booten** (`liverulenav_configure`, Stufe `bootup`) derselbe Aufruf als Rückfallebene.

`ensure` ist idempotent und schreibt sein Ergebnis ins Syslog (Tag `liverulenav`).

Ob die Zeile gesetzt wird, entscheidet das **Layout des Live-Log-Dialogs**, auf das die
Erweiterung angewiesen ist (`act_info_fld_*`-Zellen, `BootstrapDialog`). Fehlt es, bleibt
`fw_log.volt` unverändert. Eine noch nicht getestete OPNsense-Version mit passendem Layout wird
mit Warnung akzeptiert, damit die Erweiterung Updates übersteht. `LRN_STRICT=1` lehnt
ungetestete Versionen stattdessen ab. Der Resolver prüft sich bei jeder Abfrage ohnehin selbst
(Paarprüfung), ein geändertes Regelformat führt zu `alignment_inconsistent` statt zu falschen
Zuordnungen.

**Selbsttest**: `configctl liverulenav selftest` (auch `dev-install.sh status`) prüft
OPNsense-Version, Dialog-Layout, Hook-Zeile, Snapshot-Hook, Update-Trigger, pf-Zugriff, den
erzeugten Regelsatz, die Konfigurationsabbildung, die Ausrichtung aller NAT-Regeln und den
Schnappschuss des aktiven Regelsatzes.

## Übersetzungen

Die Texte stehen auf Englisch im Code: im Controller als `ResolveController::STRINGS` bzw.
`$this->t()`. Das JS lädt sie übersetzt über `GET /api/liverulenav/resolve/strings`. Übersetzt
wird mit dem eigenen gettext-Katalog `liverulenav` (`/usr/local/share/locale/<sprache>/LC_MESSAGES/liverulenav.mo`),
sonst mit dem Core-Katalog. Neue Texte des Plugins sind damit sofort übersetzt, ohne auf
`opnsense/lang` zu warten. Es gilt die Sprache, die unter System → Einstellungen → Allgemein
eingestellt ist.

```
python lang/compile.py           .po -> .mo (ohne gettext-Werkzeuge)
python lang/compile.py --check   fehlende, überzählige oder unübersetzte Texte melden
```

Weitere Sprache: `lang/de_DE.po` nach `lang/<sprache>.po` kopieren (z. B. `fr_FR`), die
`msgstr`-Zeilen übersetzen und `compile.py` ausführen. Der Test `tests/test_lang.py` prüft die
Vollständigkeit aller Kataloge. Nach einer Änderung an einer vorhandenen `.mo`-Datei muss die
Weboberfläche neu gestartet werden (`configctl webgui restart`), weil PHP geladene Kataloge
zwischenspeichert.

## Tests

```
python -m unittest discover -s tests -v
```

Der Store-Test braucht POSIX-Dateisperren und läuft nur unter Unix, z. B. direkt auf der
Firewall: `cd /root/liverulenav && python3 -B -m unittest discover -s tests`.

Die Fixtures bilden das PS5-Beispiel aus Abschnitt 6.4 nach, außerdem Listen-Expansion,
doppelte identische Regeln, NAT Reflection und veraltete Regelnummern.

## Auf einer Test-Firewall installieren

```
scp -r . root@firewall:/root/liverulenav
ssh root@firewall sh /root/liverulenav/install/dev-install.sh install
# prüfen
configctl liverulenav resolve nat nat 4 -1 - pppoe0 4 udp 172.16.10.60 198.51.100.20 52929 22222 -
# entfernen
ssh root@firewall sh /root/liverulenav/install/dev-install.sh uninstall
```

Als Paket: Verzeichnis nach `opnsense/plugins` unter `misc/liverulenav` legen,
dann `make package`.

## Offene Punkte

- Vorschlag an OPNsense: Die klassische NAT-Syntax (`nat`/`rdr`/`binat`) akzeptiert auf
  26.7 weder `label` noch `ridentifier`, getestet mit `pfctl -nvf -`. `match … nat-to … label`
  wird dagegen akzeptiert. Erzeugt OPNsense NAT künftig in dieser Form, bekommen auch
  NAT-Logeinträge eine UUID als `rid`, und die Zuordnung über den Regelsatz entfällt.

- Auf einer echten 26.7-Installation verifizieren: pflog-Nummerierung bei `nat`/`rdr`
  und die Ausgabe von `pfctl -vv -s nat`.
- Ausnahmen der Listen-Expansion von pfctl, z. B. gemischte Adressfamilien ohne `inet`/`inet6`.
  Eine falsche Zählung wird als `alignment_inconsistent` erkannt, nicht stillschweigend übernommen.
- Auf dem System prüfen: UPnP-Anzeige mit einem geloggten `rdr`-Eintrag aus dem Anchor
  `miniupnpd`.
- Offene Tests der Abschlussprüfung, siehe [docs/ABNAHME.md](docs/ABNAHME.md).
