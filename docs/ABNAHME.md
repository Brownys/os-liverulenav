# Abschlussprüfung os-liverulenav 1.0

Prüfung gegen die Akzeptanzkriterien (Abschnitt 8) und die Anforderungen der Spezifikation
„OPNsense Live Rule Navigator“. Testsystem: OPNsense 26.7.10p2, pkg 2.8.4.

Legende: **bestanden** = auf dem Testsystem nachgewiesen · **Test offen** = umgesetzt, der
Nachweis auf dem System steht aus (Ablauf unten) · **Einschränkung** = bewusst abweichend, mit
Begründung.

## Akzeptanzkriterien

| ID | Kriterium | Ergebnis | Nachweis |
|---|---|---|---|
| AC-01 | Firewall-Regel mit Rule ID direkt öffnen | bestanden | Floating-Regel „Block auto DoH resolver IPs“: zugeordnet, „Open Rule“ über den Core-Mechanismus `rule_lookup` |
| AC-02 | Source-NAT ohne Rule ID identifizieren | bestanden | „PS5 Outbound“ (Beispiel 6.4) und „SNAT SIP Telekom“, Status „Matched“ mit UUID |
| AC-03 | Destination-NAT identifizieren | Test offen | Zuordnung aller 58 `rdr`-Regeln per `verify nat` konsistent; Dialog mit einem geloggten Port-Forward noch nicht geöffnet (T-1) |
| AC-04 | Beschreibung im Detaildialog | bestanden | Titel des Bereichs „Associated Rule“ |
| AC-05 | Absprung zur Regelverwaltung | bestanden | „Open Rule List“ öffnet die zuständige Seite |
| AC-06 | Regel öffnen oder eindeutig hervorheben | bestanden, Einschränkung | NAT: Liste auf die UUID gefiltert (`#search=`); Filterregeln: Core-`rule_lookup`. Direkt in den Bearbeitungsdialog springen unterstützen die NAT-Seiten von 26.7 nicht (Core-Änderung nötig); die Spezifikation lässt die Filterung ausdrücklich zu |
| AC-07 | Logging nach Bestätigung umschalten | bestanden | Bestätigungsdialog, Umschalten von „PS5 Outbound“ |
| AC-08 | Änderungen korrekt gespeichert und angewendet | bestanden | Zustand „gespeichert, nicht angewendet“, Apply, Konfigurationshistorie mit Beschreibung und Audit-Eintrag |
| AC-09 | Nicht eindeutige Zuordnung verhindert Änderungen | bestanden (Code + Tests) | `writable` nur bei Status „Matched“ ohne sperrende Kennzeichnung; `set_log` löst serverseitig erneut auf und vergleicht die UUID. Unit-Tests für identische Zeilen und Mehrdeutigkeit. Auf dem System trat keine mehrdeutige Zuordnung auf |
| AC-10 | Automatisch generierte Regeln gekennzeichnet | Test offen | Umgesetzt für automatisches Outbound-NAT, Anti-Lockout, Plugin-Regeln, NAT-Reflection und Systemregeln. Auf dem System werden diese Regeln nicht geloggt (T-2) |
| AC-11 | UPnP-Regeln gekennzeichnet | Test offen | Parser mit den echten Regeln des Systems getestet (`nat`/`rdr` im Anchor `miniupnpd`); noch kein geloggtes UPnP-Paket (T-3) |
| AC-12 | Veraltete Regelnummern ändern keine falsche Regel | bestanden | Schnappschüsse je Reload, historische Auflösung auf dem System geprüft; ohne sicheren Schnappschuss `log_predates_reload` (sperrt Änderungen); Paarprüfung und Paketvalidierung; Unit-Test „stale rule number“ |
| AC-13 | Benutzerberechtigungen berücksichtigt | Test offen | Eigenes Privileg für die API, Absprünge nur bei Seitenberechtigung, Schreiben nur mit dem Privileg der Regelseite und ohne „read-only“-Benutzer (T-4) |
| AC-14 | Live-Log-Filter bleiben erhalten | bestanden | Alle Absprünge öffnen einen neuen Tab, die Live-Ansicht wird nicht neu geladen |
| AC-15 | Rückstandsfreie Deinstallation | bestanden | T-5 auf dem System durchgeführt (Rückmeldung 2026-12-06): `dev-install.sh uninstall` entfernt Hook, Dateien, Schnappschüsse, Caches und Sicherungen; anschließende Neuinstallation erfolgreich |
| AC-16 | Ohne Erweiterung ursprüngliche Funktionalität | bestanden | T-5 (Rückmeldung 2026-12-06): Hook-Zeile zeilengenau entfernt, Live-Ansicht ohne Erweiterung unverändert; mit Core-Einhängepunkt entfällt die Änderung an `fw_log.volt` ganz |
| AC-17 | Keine wesentliche Performance-Verschlechterung | bestanden | Auflösung nur beim Öffnen des Dialogs: 0,46 s kalt, 0,07 s mit Cache; Schnappschuss läuft im Hintergrund nach dem Reload |

## Funktionale Anforderungen

| ID | Ergebnis | Bemerkung |
|---|---|---|
| FR-01 | erfüllt | Interface-, Floating-, Legacy-Filterregeln, Source/Destination/One-to-One NAT, NPTv6, automatische Regeln, UPnP, Anchor-Regeln. Rule ID wird bevorzugt |
| FR-02 | erfüllt | Beschreibung, Regeltyp, UUID, PF-Regelnummer, Felder der Regel inkl. Aliasnamen, Logging- und Aktivierungsstatus, Herkunft, Zuordnungsstatus. Der Core-Dialog bleibt unverändert |
| FR-03 | erfüllt, Einschränkung wie AC-06 | UPnP → Active Maps / Einstellungen; Systemregeln → Seite aus der Regelherkunft, sofern vorhanden |
| FR-04 | erfüllt | Gespeichert und angewendet werden getrennt angezeigt |
| FR-05 | erfüllt | Kennzeichnungen und Status; „nicht bearbeitbar“ als deaktivierte Schaltfläche mit Hinweis |
| FR-06 | erfüllt | „Open Configuration“ zur erzeugenden Einstellung |
| FR-07 | erfüllt | Client mit Hostname, Ports, Protokoll, Beschreibung, Ablauf, Anchor |
| FR-08 | erfüllt | Kandidatenliste bei „Nicht eindeutig“/„Wahrscheinlich“, keine Schreibaktion |
| FR-09 | erfüllt | neue Tabs |
| FR-10 | erfüllt | Aktualisieren-Schaltfläche, Zustand bleibt erhalten |

## Nicht-funktionale Anforderungen

| ID | Ergebnis | Bemerkung |
|---|---|---|
| NFR-01 | erfüllt | OPNsense-Anmeldung und ACL, CSRF über `ajaxCall`, strikte Parameterprüfung vor configd, keine Bearbeitung aktiver PF-Regeln |
| NFR-02 | erfüllt | siehe AC-17; Cache der Konfigurationsabbildung, ungültig bei Änderung von `config.xml` oder Regelsatz |
| NFR-03 | erfüllt | Eine Zeile Core-Änderung, Plugin-Struktur nach docs.opnsense.org, 38 Unit-Tests |
| NFR-04 | erfüllt | Installer mit Versions-/Komponentenprüfung, Sicherung, Selbsttest, Deinstallation (siehe T-5) |
| NFR-05 | erfüllt | pkg-Trigger nach Core-Update auf dem System nachgewiesen; Boot-Rückfallebene; inkompatibles Dialog-Layout bricht kontrolliert ab |
| NFR-06 | erfüllt | Konfigurationsrevision mit Beschreibung, Audit-Feld der Regel |
| NFR-07 | erfüllt | Fehler bleiben im Bereich „Associated Rule“; der Snapshot-Hook fängt alle Fehler ab |

## Bekannte Einschränkungen

- **Bearbeitungsdialog:** Die NAT-Seiten von 26.7 öffnen keinen Bearbeitungsdialog per URL (`#edit=`). Die Liste wird auf die Regel gefiltert.
- **NAT ohne Rule ID:** Die Zuordnung erfolgt über den Regelsatz, weil die klassische NAT-Syntax weder `label` noch `ridentifier` erlaubt. Vorschlag an OPNsense: NAT als `match … nat-to … label` erzeugen.
- **Firmware-Integritätsprüfung:** Solange das Plugin installiert ist, meldet die Prüfung (System → Firmware → Status → Integritätsprüfung, `pkg check -s opnsense`) `fw_log.volt` als verändert. Das ist die eine Hook-Zeile. Nach der Deinstallation ist die Datei wieder original.
- **Übersetzungen:** Das Plugin bringt einen eigenen Katalog mit (`liverulenav.mo`, derzeit Deutsch, auf dem System geprüft). Fachliche Meldungen des Resolvers (z. B. „no active nat rule @4“) bleiben Englisch.
- **Beschreibungen in Konfigurationshistorie und Audit** sind wie im Core englisch.

## Offene Tests (Befehle für die root-Shell, csh)

**T-1 Destination NAT (AC-03):** In der Live-Ansicht einen `rdr`-Eintrag eines Port-Forwards mit aktivem Logging öffnen. Erwartet: Regeltyp „Destination NAT“, Status „Zugeordnet“, „Regel öffnen“ filtert die Destination-NAT-Liste.

**T-2 Automatische Regel (AC-10):** Im Live-Log nach Label `Default deny` filtern und einen Eintrag öffnen. Erwartet: „Vom System erzeugte Regel“, Kennzeichnung „Automatisch erzeugt“, keine Schaltfläche zum Umschalten. Gibt es keine solchen Einträge, entfällt der Test.

**T-3 UPnP (AC-11):** während eines Online-Spiels nach Port `9308` filtern und einen Eintrag mit Anchor `miniupnpd` öffnen. Erwartet: „UPnP (dynamisch)“, interner Client mit Hostname, Ports, Ablauf, Absprung zu Active Maps.

**T-4 Berechtigungen (AC-13):** Unter System → Zugang → Benutzer einen Testbenutzer anlegen und schrittweise berechtigen. Nach jedem Schritt mit diesem Benutzer anmelden und einen NAT-Eintrag im Live-Log öffnen:

1. **Nur „Firewall: Log Files: Live View“ (bzw. die Live-View-Seite):** „Regelinformationen sind nicht verfügbar.“
2. **Zusätzlich „Diagnostics: Firewall Live View: Rule Navigator“:** Die Regel wird zugeordnet, mit der Kennzeichnung „Keine Berechtigung, diese Regel anzuzeigen“. Es gibt keinen Absprung, die Schaltfläche für die Protokollierung ist deaktiviert.
3. **Zusätzlich „Firewall: NAT: Source NAT“:** Die Absprünge erscheinen, und die Protokollierung lässt sich umschalten.
4. **Mit gesetztem Privileg „User - Config - Deny Config Write“:** Die Schaltfläche ist wieder deaktiviert.

**T-5 Deinstallation (AC-15, AC-16)**, bestanden:

```
sh /root/liverulenav/install/dev-install.sh uninstall
pkg check -s opnsense
grep -c liverulenav /usr/local/opnsense/mvc/app/views/OPNsense/Diagnostics/fw_log.volt
ls /var/db/liverulenav /usr/local/opnsense/scripts/liverulenav /usr/local/share/pkg/triggers/liverulenav.ucl
```

Erwartet:
- `pkg check -s opnsense` meldet keine Abweichung.
- `grep -c` gibt `0` aus.
- `ls` meldet für alle drei Pfade „No such file or directory“.
- Die Live-Ansicht zeigt den Dialog ohne „Associated Rule“ und funktioniert sonst unverändert.

Danach mit `sh /root/liverulenav/install/dev-install.sh install` wieder installieren.
