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
workers/<name>/SKILL.md                Anweisungen der Worker (werden in jedes Repo kopiert)
templates/repo/                        Dateien, die in angebundene Repos kopiert werden
panda/                                 das `panda`-CLI (Python)
tests/                                 Tests für das CLI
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

Wenn du hier Worker oder Templates änderst, verteilst du sie mit `panda sync <owner/repo>`.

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
