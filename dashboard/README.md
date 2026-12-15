# Panda-Dashboard

Eine lokale Übersicht über alle Factory-Läufe: welche Issues in welchem `panda:*`-Zustand sind,
wo du am Zug bist, welche Läufe gescheitert sind und welche Workflows gerade laufen. Über alle
Repos aus [`repos.yml`](../repos.yml). Das Dashboard liest nur, es ändert nichts auf GitHub.

## Starten

```bash
cd dashboard
npm install
npm run dev          # http://localhost:5180
```

Für den Dauerbetrieb geht auch `npm run build && npm start` (Port 3000, über `PORT` änderbar).
Die Seite lädt sich jede Minute selbst neu, solange der Tab sichtbar ist.

## Token

Das Dashboard braucht einen GitHub-Token mit Leserechten. Es nimmt ihn in dieser Reihenfolge:

1. `GITHUB_TOKEN` aus der Umgebung oder aus `dashboard/.env` (Vorlage: `.env.example`).
   Ein fein granulierter PAT reicht: Issues, Pull requests, Actions und Metadata, jeweils *read*.
2. Sonst vom angemeldeten GitHub-CLI über `gh auth token`. Bist du mit `gh` angemeldet, musst du
   also gar nichts einrichten.

Der Token bleibt auf dem Server: Alle GitHub-Abfragen laufen in `+page.server.ts` bzw.
`src/lib/server/`. Der Browser bekommt nur die fertigen Board-Daten.

## Was du siehst

| Bereich | Bedeutung |
| ------- | --------- |
| Kopfzeile | Wie viele Issues auf dich warten (auch im Tab-Titel, z. B. „(2) Panda Factory“) |
| Laufende Workflows | Alle Läufe mit Status `in_progress` oder `queued`, mit Startzeit |
| Spalten | Eine Spalte pro Zustand, von `panda:analyze` bis `panda:failed` |
| Gelb markiert | Die Gates `panda:needs-info`, `panda:spec-review` und `panda:pr-open`: hier bist du am Zug |
| Rot markiert | `panda:failed`, mit Link auf den gescheiterten Lauf (aus dem Fehlerkommentar des Workers) |
| Karte | Link aufs Issue, auf den PR (Branch `panda/issue-<n>` oder „Closes #n“) und ein grüner Punkt, wenn gerade ein Lauf für das Issue läuft |

## Aufbau

```
src/lib/board.ts             reine Logik: Zustand, PR-Zuordnung, Lauf-Link, Spalten (mit Tests)
src/lib/format.ts            Zeitangaben („vor 5 Min.“)
src/lib/server/github.ts     Lese-Client für die GitHub-REST-API, Token-Auflösung
src/lib/server/repos.ts      liest ../repos.yml (Pfad über PANDA_REPOS_FILE änderbar)
src/lib/server/overview.ts   holt pro Repo Issues, PRs und Läufe und baut das Board
src/routes/+page.server.ts   lädt die Übersicht auf dem Server
src/routes/+page.svelte      die Seite
src/lib/components/          Spalte, Karte, Lauf-Liste
```

Ein Repo, das nicht geladen werden kann (z. B. fehlende Rechte), erscheint als rote Meldung;
die anderen Repos werden trotzdem angezeigt.

## Befehle

- `npm test`: Unit-Tests (Vitest) für die reine Logik
- `npm run check`: Typprüfung (`svelte-check`)
- `npm run build`: Produktions-Build
