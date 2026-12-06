# Schritt 2: Git- und GitHub-Ablauf

Drei Repositories:

| Repository | Inhalt | Branch |
|---|---|---|
| `Brownys/os-liverulenav` (neu, eigenes) | gesamtes Projekt inkl. Tests, Doku, compat | `main` |
| `Brownys/core` (Fork von `opnsense/core`) | Einhängepunkt im Live-Log-Dialog | `live-log-extension-point` |
| `Brownys/plugins` (Fork von `opnsense/plugins`) | Plugin `net/liverulenav` | `net/liverulenav` |

Alle Befehle für PowerShell auf dem Entwicklungsrechner. Die Klone liegen neben diesem Projekt
unter `F:\Entwicklungs-Projekte\vs-code-workspace\`.

**Reihenfolge:** Die Branches können sofort gepusht werden. Die Pull Requests öffnest du aber
erst nach den Issues und dem Forum-Post (Schritt 4): `opnsense/plugins` verlangt für neue Plugins
vorab ein Issue mit Zeit für die Diskussion.

**Zeilenenden:** OPNsense-Dateien und Shell-Skripte brauchen LF. Deshalb klonen alle Befehle mit
`core.autocrlf=false`. Das eigene Repository erzwingt LF über `.gitattributes`.

**Ausführungsrechte:** Git unter Windows speichert keine Ausführungsrechte. configd ruft
`resolve.py` direkt auf, deshalb setzen die Befehle unten den Modus 755 per
`git update-index --chmod=+x` im Repository.

**KI-Offenlegung:** `opnsense/plugins` verlangt, den Einsatz von KI-Werkzeugen mit Name und Modell
offenzulegen. Die Commits tragen deshalb die Zeile
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, die PR-Texte (Schritt 4) nennen es
ausdrücklich.

## 0. Einmalig: GitHub CLI anmelden

```powershell
gh auth login
gh auth status
```

`gh auth status` muss `Logged in to github.com account Brownys` zeigen.

## 1. Eigenes Repository (Showcase)

Vorher prüfen, was veröffentlicht wird: `git status` nach `git add` muss genau die Projektdateien
zeigen, ohne `__pycache__` und `work/`. Persönliche Daten (WAN-Adresse, private Gmail-Adresse) sind
entfernt; die Testdaten enthalten nur private RFC1918-Adressen und Dokumentationsadressen.

```powershell
cd F:\Entwicklungs-Projekte\vs-code-workspace\opnsense
git init -b main
git config user.name "Stephan Brauny"
git config user.email "development@die-braunys.de"
git config core.autocrlf false
git add -A
git update-index --chmod=+x src/opnsense/scripts/liverulenav/resolve.py compat/src/opnsense/scripts/liverulenav/patch_fwlog.sh install/dev-install.sh lang/compile.py
git status
git commit -m "Live Rule Navigator 1.0: resolve firewall live log entries to their rules" `
           -m "OPNsense extension adding the configured rule, its state and actions to the details dialog of Firewall: Log Files: Live View, including NAT entries that carry no rule id." `
           -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
gh repo create Brownys/os-liverulenav --public --source . --remote origin --push `
   --description "OPNsense: jump from a firewall live log entry to the rule that produced it"
```

Mit `--private` statt `--public` bleibt es zunächst privat, bis die README (Schritt 3) fertig ist.

## 2. Core: Einhängepunkt (`opnsense/core`)

```powershell
cd F:\Entwicklungs-Projekte\vs-code-workspace
gh repo fork opnsense/core --clone=false
git clone -c core.autocrlf=false https://github.com/Brownys/core.git opnsense-core
cd opnsense-core
git remote add upstream https://github.com/opnsense/core.git
git fetch upstream
git config user.name "Stephan Brauny"
git config user.email "development@die-braunys.de"
git switch -c live-log-extension-point upstream/master

git apply --check ..\opnsense\upstream\core\0001-live-log-details-extension-point.patch
git apply ..\opnsense\upstream\core\0001-live-log-details-extension-point.patch
git diff --stat

git commit -am "Firewall: Log Files: Live View - add an extension point to the details dialog" `
           -m "The details dialog triggers the jQuery event firewall_log_details with a copy of the log record and the dialog body once shown, and the page loads scripts installed in www/js/diagnostics/fw_log/. Plugins can add information about a log entry this way without changing fw_log.volt; without such scripts nothing changes." `
           -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push -u origin live-log-extension-point
```

Meldet `git apply --check` einen Fehler, hat sich `fw_log.volt` auf `master` inzwischen geändert:
Bescheid geben, dann erstelle ich den Patch neu. Vor dem Öffnen des PR den Branch aktuell halten:

```powershell
git fetch upstream
git rebase upstream/master
git push --force-with-lease
```

## 3. Plugins: `net/liverulenav` (`opnsense/plugins`)

Kategorie `net`, wie `net/firewall-legacy` und `net/upnp`. Die Paketdateien bereinige ich in
Schritt 3, erst danach exportieren und committen.

```powershell
cd F:\Entwicklungs-Projekte\vs-code-workspace
gh repo fork opnsense/plugins --clone=false
git clone -c core.autocrlf=false https://github.com/Brownys/plugins.git opnsense-plugins
cd opnsense-plugins
git remote add upstream https://github.com/opnsense/plugins.git
git fetch upstream
git config user.name "Stephan Brauny"
git config user.email "development@die-braunys.de"
git switch -c net/liverulenav upstream/master

..\opnsense\upstream\export-plugin.ps1 -PluginsRepo .
```

In `README.md` des plugins-Repositories die Liste alphabetisch ergänzen (zwischen
`net/isc-dhcp` und `net/mdns-repeater`):

```
net/liverulenav -- Resolve firewall live log entries to their rules
```

```powershell
git add net/liverulenav README.md
git update-index --chmod=+x net/liverulenav/src/opnsense/scripts/liverulenav/resolve.py
git status
git commit -m "net/liverulenav: new plugin, resolve firewall live log entries to their rules" `
           -m "Adds the configured rule (firewall, NAT, automatic and UPnP rules), its state and a logging toggle to the details dialog of Firewall: Log Files: Live View. Requires the live log extension point of opnsense/core (firewall_log_details)." `
           -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push -u origin net/liverulenav
```

## Commit-Konventionen (aus den Repositories abgeleitet)

- **Core:** `Bereich: Menüpfad - was geändert wird`, z. B.
  `Firewall: NAT: Port Forward - leave the legacy created/updated stamps out of the rule export`.
  Kleinere Backend-Änderungen auch klein geschrieben: `firewall: ...`, `mvc: ...`.
- **Plugins:** `kategorie/name: was geändert wird`, ein neues Plugin z. B.
  `dns/opendns: new plugin, moved from core with an MVC/API page`.
- Englisch, Präsens, ohne Punkt am Ende. Issue-Bezug im Text: `closes #1234`.

## Schritt 4: Issues, Forum, Pull Requests

Die Texte liegen auf Englisch in `upstream/texts/`, jeweils mit Ziel und Titel im Kommentar oben.
Platzhalter (`FORUM_LINK`, `CORE_ISSUE`, `PLUGIN_ISSUE`, `CORE_PR`) vor dem Absenden ersetzen.

1. **Forum-Post** (`1-forum-post.md`) unter *Development* auf forum.opnsense.org. Link merken.
2. **Issue Core** (`2-issue-core.md`): `FORUM_LINK` ersetzen. Nummer merken.
3. **PR Core** (`4-pr-core.md`) direkt danach: Laut CONTRIBUTING von `opnsense/core` haben
   Feature-Wünsche ohne begleitenden PR kaum Chancen. Vorher den Branch auf `upstream/master`
   rebasen (siehe oben).
4. **Issue Plugins** (`3-issue-plugins.md`): `FORUM_LINK` und `CORE_ISSUE` ersetzen. Nummer merken.
5. Rückmeldungen abwarten (einige Tage bis Wochen). Wünsche einarbeiten, ich helfe dabei.
6. **PR Plugins** (`5-pr-plugins.md`), erst wenn der Core-PR gemerged ist und das Issue
   besprochen wurde; ggf. in Etappen.

Issues und PRs lassen sich auch mit `gh issue create --repo opnsense/core --title "..." --body-file ...`
anlegen; der Kommentarblock oben in den Dateien muss vorher entfernt werden.
