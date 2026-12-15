# Panda Software Factory

Eine Software-Factory direkt in GitHub, angetrieben von Claude. Die Idee stammt von den
[Warp Factories](https://docs.warp.dev/factories/), gebaut ist sie aber mit Werkzeugen, die du
schon hast: GitHub-Issues, Labels und Actions, dazu die offizielle
[Claude Code GitHub Action](https://code.claude.com/docs/en/github-actions), die über dein
Claude-Abo oder einen API-Key läuft.

Architektur-Dokument: [Panda Software Factory: Architekturvorschlag](https://claude.ai/artifact/GYKyGw4BadkYYMuPNpEbuC)

## So funktioniert es

Das `panda:*`-Label eines Issues ist sein Zustand. Zwei Worker schieben das Issue weiter,
und an zwei Stellen (Gates) entscheidest du.

```
panda:analyze ──► Analyst ──► panda:spec-review ──(du)──► panda:approved ──► Builder ──► panda:pr-open ──(du mergst)──► fertig
                     │
                     └──► panda:needs-info  (Rückfragen; beantworten, dann panda:analyze neu setzen)
```

| Worker  | Startet bei      | Macht                                                     | Endet mit                                  |
| ------- | ---------------- | --------------------------------------------------------- | ------------------------------------------ |
| Analyst | `panda:analyze`  | Liest Issue und Code, schreibt eine Spec als Kommentar (ändert keinen Code) | `panda:spec-review` oder `panda:needs-info` |
| Builder | `panda:approved` | Setzt die neueste Spec auf einem `panda/...`-Branch um und öffnet einen PR mit `Closes #n` | `panda:pr-open` |

Bricht ein Lauf ab oder erreicht sein Turn-Limit, landet das Issue in `panda:failed`, mit einem
Link zum Workflow-Lauf. Zum Wiederholen setzt du das Start-Label einfach erneut.

**Immer nur ein Zustand.** Startet ein Worker, entfernt er alle anderen `panda:*`-Labels vom
Issue. Setzt du also `panda:approved`, während noch `panda:spec-review` dranhängt, bleibt danach
nur `panda:building` übrig. Dasselbe gilt für ein altes `panda:failed` oder `panda:needs-info`.
Wird ein Issue geschlossen (meist durch den Merge des Builder-PRs), entfernt der Workflow
`cleanup-labels.yml` alle `panda:*`-Labels. Geschlossene Issues tragen also kein Panda-Label mehr.

**Beispiel.** Du legst Issue #12 „Berichte als CSV exportieren" an und setzt `panda:analyze`.
Der Analyst kommentiert eine Spec (Ziel, Akzeptanzkriterien, Umfang, technischer Plan, Testplan),
das Label wechselt auf `panda:spec-review`. Du änderst ein Kriterium direkt im Kommentar und
setzt `panda:approved`. Der Builder öffnet PR #13 mit „Closes #12", die CI läuft darauf.
Du prüfst und mergst, Issue #12 schließt sich selbst.

**Nachbessern.** Schreib als Kommentar, was sich ändern soll, und setz `panda:analyze`
(neue Spec-Version) oder `panda:approved` (neu bauen) erneut. Für kleine Korrekturen am PR
reicht auch `@claude` in einem PR-Kommentar.

## Aufbau dieses Repos

```
.github/workflows/worker-analyst.yml   wiederverwendbarer Workflow: der Analyst
.github/workflows/worker-builder.yml   wiederverwendbarer Workflow: der Builder
.github/workflows/cleanup-labels.yml   wiederverwendbarer Workflow: räumt Labels geschlossener Issues ab
.github/workflows/sync-projects.yml    verteilt Factory-Änderungen per Sync-PR an alle Projekte
workers/<name>/SKILL.md                Anweisungen der Worker (werden in jedes Repo kopiert)
templates/repo/                        Dateien, die in angebundene Repos kopiert werden
panda/                                 das `panda`-CLI (Python)
tests/                                 Tests für das CLI
repos.yml                              Liste der angebundenen Projekte (für Sync und Dashboard)
dashboard/                             lokale Übersicht über alle Factory-Läufe (SvelteKit)
```

Ein angebundenes Repo bekommt:

```
.github/workflows/panda.yml              schlanker Workflow, ruft die Worker hier auf
.github/ISSUE_TEMPLATE/panda-requirement.yml
.claude/skills/panda-analyst/SKILL.md    wird von `panda sync` gepflegt
.claude/skills/panda-builder/SKILL.md    wird von `panda sync` gepflegt
.panda/config.yml                        gehört dem Repo: Stack, Befehle, Modelle, Auth
```

Vergleich: Das Factory-Repo ist wie eine Komponenten-Bibliothek, jedes Produkt-Repo bindet sie
mit ein paar Einstellungen ein. Die Logik liegt nur einmal hier.

## Einmalige Einrichtung

1. **Produkt-Repos die Worker nutzen lassen.** In diesem Repo: Settings › Actions › General ›
   Access › „Accessible from repositories owned by the user".
2. **CLI installieren** (Python 3.11+, `gh` muss angemeldet sein):

   ```bash
   pip install -e .          # oder: uv tool install --editable .
   panda --help
   ```

## Ein Repo anbinden

```bash
panda onboard ReinerKnudsen/my-app
```

Das legt die `panda:*`-Labels an, errät Stack und Befehle und öffnet einen Pull Request mit den
Dateien oben. Hat das Repo noch keine `CLAUDE.md`, legt es zusätzlich das Issue
„Panda: learn this repo" an. Nach dem Merge des Onboarding-PRs setzt du dort `panda:analyze`,
und die Factory schreibt ihre eigene `CLAUDE.md` über den normalen Ablauf.

Danach pro Repo:

1. Der [Claude GitHub App](https://github.com/apps/claude/installations/select_target) Zugriff auf das Repo geben.
2. Das Auth-Secret hinterlegen:
   ```bash
   claude setup-token                                   # gibt ein langlebiges Token aus
   gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo ReinerKnudsen/my-app
   ```
3. Die erratenen Befehle in `.panda/config.yml` prüfen, den PR mergen und kontrollieren:
   ```bash
   panda doctor ReinerKnudsen/my-app
   ```

`panda onboard` trägt das Repo außerdem in [`repos.yml`](repos.yml) ein. Committe diese
Änderung, dann erreichen Factory-Änderungen auch das neue Repo (siehe nächster Abschnitt).

## Factory-Änderungen verteilen

Jede Änderung an der Factory kommt automatisch in allen Projekten an. Es gibt zwei Wege,
je nachdem, wo die Datei liegt:

| Was du änderst | Wie es ins Projekt kommt |
| --- | --- |
| Worker-Workflows (`.github/workflows/worker-*.yml`) | Sofort. Die Projekte rufen sie direkt von `main` auf. |
| Worker-Anweisungen (`workers/`), Vorlagen (`templates/`), CLI (`panda/`) | Über einen Sync-PR im Projekt, den der Workflow `sync-projects.yml` öffnet. |

**Ablauf.** Du mergst einen Factory-PR, der `workers/`, `templates/`, `panda/` oder `repos.yml`
berührt. Der Workflow **Panda · Sync projects** führt `panda sync --all` aus. Jedes Repo aus
`repos.yml` bekommt einen PR „Update Panda Software Factory files" vom Branch `panda/sync`.
Ist dort noch ein Sync-PR offen, wird er aktualisiert statt doppelt angelegt. Hat sich für
ein Repo nichts geändert, passiert dort nichts. Mergen tust du, wie immer.

**Beispiel.** Du schärfst in `workers/builder/SKILL.md` eine Regel nach und mergst. Eine Minute
später liegt in saxo-trainer ein Sync-PR mit genau dieser einen Datei, die CI läuft darauf.

Von Hand geht es auch: `panda sync ReinerKnudsen/my-app` für ein Repo, `panda sync --all`
für alle. Den Workflow kannst du unter Actions › Panda · Sync projects › „Run workflow"
auch ohne Merge starten.

### Einmalig: das Token `PANDA_SYNC_TOKEN`

Das Standard-`GITHUB_TOKEN` eines Workflows reicht nur ins eigene Repo. Für PRs in den
Projekten braucht der Workflow ein eigenes Token:

1. [Fine-grained Token anlegen](https://github.com/settings/personal-access-tokens/new):
   Name „Panda Sync", Ablaufdatum z. B. in einem Jahr, Resource owner `ReinerKnudsen`,
   Repository access „Only select repositories" mit allen Projekten aus `repos.yml`.
2. Repository permissions, jeweils **Read and write**: Contents, Pull requests, Issues
   (für die `panda:*`-Labels) und Workflows (der Sync ändert `.github/workflows/panda.yml`).
   Metadata (read) kommt automatisch dazu.
3. Im Factory-Repo hinterlegen:
   ```bash
   gh secret set PANDA_SYNC_TOKEN --repo ReinerKnudsen/panda-software-factory
   ```

Bei jedem neuen Projekt das Repo zusätzlich zum Token hinzufügen (Token bearbeiten,
Repository access). Fehlt das Token, bricht der Workflow mit einem klaren Hinweis ab.

Gut zu wissen: Die Sync-PRs erscheinen unter deinem Namen, weil das Token dir gehört. Darum
läuft die CI auf ihnen, aber GitHub lässt dich deinen eigenen PR nicht „approven"; mergen
kannst du ihn trotzdem. Soll das später sauber getrennt sein, ersetzt eine eigene GitHub App
das Token.

## Konfiguration

`.panda/config.yml` in jedem Repo (alle Schlüssel optional, Standardwerte gezeigt):

```yaml
version: 1
auth: subscription      # subscription -> CLAUDE_CODE_OAUTH_TOKEN, api-key -> ANTHROPIC_API_KEY
stack: "SvelteKit + TypeScript"
commands:
  install: "npm ci"
  test: "npm test"
  lint: "npm run lint"
workers:
  analyst: { model: opus, max_turns: 30 }
  builder: { model: sonnet, max_turns: 80 }
limits:
  timeout_minutes: 45
```

Ein Tippfehler wie `max_turn:` fällt bei `panda doctor` auf, nicht erst mitten im Lauf
(die Datei wird mit einem Pydantic-Modell geprüft).

### Abo oder API-Key?

| | Abo (`CLAUDE_CODE_OAUTH_TOKEN`) | API-Key (`ANTHROPIC_API_KEY`) |
| --- | --- | --- |
| Kosten | Im Claude-Abo enthalten | Bezahlung pro Token |
| Limits | Teilt sich die Nutzungslimits mit deiner eigenen Claude-Nutzung | Eigene Rate-Limits in der Console |
| Gut für | Allein, ein paar Issues am Tag | Viele Läufe, geteilte Repos |

Umschalten mit einer Zeile: `auth: api-key`. GitHub-Actions-Minuten rechnet GitHub in beiden
Fällen separat ab.

## Rückmeldungen an die Factory

Die Factory soll aus ihren Läufen lernen. Dafür sammeln die Projekte Rückmeldungen,
die sich später in einer Retrospektive auswerten lassen.

- **Von den Workern:** Analyst und Builder können am Ende eines Laufs notieren, was sie an
  der Factory selbst gebremst hat (Anleitung, Vorlage, erlaubte Tools, Konfiguration). Der
  Workflow postet das als eingeklappten Kommentar mit dem Marker `<!-- panda:feedback -->`.
  Meist bleibt das Feld leer, dann erscheint auch kein Kommentar.
- **Von dir:** Ein Kommentar auf einem Issue oder PR, der mit `/panda-feedback` beginnt.
  Beispiel: `/panda-feedback Die Spec war für eine Textänderung zu lang.` Er löst nichts aus,
  er wird nur später mit eingesammelt.

Wissen, das nur ein Projekt betrifft (Stack, Fachregeln), gehört nicht hierher, sondern in
dessen `CLAUDE.md`.

## Übersicht (Dashboard)

Im Ordner [`dashboard/`](dashboard/README.md) liegt eine kleine SvelteKit-App, die alle Panda-Issues
der Repos aus `repos.yml` als Board zeigt: eine Spalte pro Zustand, Gates hervorgehoben,
gescheiterte Läufe mit Link, laufende Workflows mit Startzeit. Sie läuft lokal
(`cd dashboard && npm install && npm run dev`) und nutzt deinen `gh`-Login oder einen
Lese-Token; der Token bleibt auf dem Server.

## Gut zu wissen

- **Panda mergt nie.** Was in `main` landet, entscheiden Branch Protection und dein Review.
- **Labels wechseln ohne Endlosschleifen.** Die Workflows setzen Labels mit dem Standard-`GITHUB_TOKEN`,
  und das löst nie einen weiteren Workflow aus. Nur Labels, die *du* setzt, starten einen Worker.
- **Die CI läuft auf Factory-PRs**, weil Claude als Claude GitHub App pusht und PRs öffnet.
- **Ein Lauf pro Issue gleichzeitig** (Concurrency-Gruppe pro Issue). Läufe auf verschiedenen
  Issues können sich überschneiden; das zählt beim Abo-Limit mit.
- **Die Stack-Erkennung** schaut nur ins Wurzelverzeichnis (`package.json`, `pyproject.toml`,
  `requirements.txt`). Bei Monorepos die Befehle von Hand eintragen.
- **Sprache:** Diese Doku ist deutsch. Worker-Anweisungen (`SKILL.md`) und Code bleiben englisch.
  Specs schreibt der Analyst in der Sprache des Issues.

## Entwicklung

```bash
pip install -e '.[dev]'
pytest
```
