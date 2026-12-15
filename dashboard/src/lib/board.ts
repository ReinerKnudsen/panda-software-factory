// board.ts
// Reine Funktionen, die rohe GitHub-Daten in das Board übersetzen: welches Issue
// in welche Spalte gehört, welcher PR dazugehört und wo ein gescheiterter Lauf liegt.
// Bewusst ohne Netzwerk und ohne Svelte, damit alles mit Vitest testbar bleibt.

/** Eine Spalte des Boards, also ein `panda:*`-Zustand. */
export type ColumnDef = {
  label: string;
  title: string;
  /** Gate: hier ist Reiner am Zug. */
  gate?: boolean;
  /** Fehlerzustand: wird rot dargestellt. */
  failed?: boolean;
};

/** Die Zustände in der Reihenfolge des Ablaufs (siehe README der Factory). */
export const COLUMNS: ColumnDef[] = [
  { label: 'panda:analyze', title: 'Analyse angefragt' },
  { label: 'panda:analyzing', title: 'Analyst läuft' },
  { label: 'panda:needs-info', title: 'Rückfragen', gate: true },
  { label: 'panda:spec-review', title: 'Spec prüfen', gate: true },
  { label: 'panda:approved', title: 'Freigegeben' },
  { label: 'panda:building', title: 'Builder läuft' },
  { label: 'panda:pr-open', title: 'PR prüfen', gate: true },
  { label: 'panda:failed', title: 'Fehlgeschlagen', failed: true }
];

/** Steuer-Label, das kein Zustand ist und deshalb keine eigene Spalte bekommt. */
export const AUTO_LABEL = 'panda:auto';

// Teilmengen der GitHub-REST-Antworten, nur die Felder, die wir lesen.
export type GhLabel = { name: string };
export type GhIssue = {
  number: number;
  title: string;
  html_url: string;
  updated_at: string;
  labels: (GhLabel | string)[];
  pull_request?: unknown;
};
export type GhPull = { number: number; title: string; html_url: string; body: string | null; head: { ref: string } };
export type GhRun = {
  id: number;
  name: string | null;
  display_title: string;
  html_url: string;
  status: string | null;
  run_started_at?: string | null;
  created_at: string;
};
export type GhComment = { body?: string | null; created_at: string };

export type PullRef = { number: number; url: string };

export type RunInfo = {
  repo: string;
  workflow: string;
  title: string;
  url: string;
  status: string;
  startedAt: string;
};

export type Card = {
  repo: string;
  number: number;
  title: string;
  url: string;
  state: string;
  auto: boolean;
  updatedAt: string;
  pr?: PullRef;
  failedRunUrl?: string;
  running?: RunInfo;
};

export type Column = ColumnDef & { cards: Card[] };

/** Label-Namen eines Issues, egal ob GitHub Objekte oder Strings liefert. */
export function labelNames(issue: Pick<GhIssue, 'labels'>): string[] {
  return issue.labels.map((l) => (typeof l === 'string' ? l : l.name));
}

/**
 * Der Zustand eines Issues. Normalerweise trägt ein Issue genau ein Zustands-Label.
 * Hängen doch mehrere dran, gewinnt das, das im Ablauf am weitesten ist.
 */
export function pandaState(labels: string[]): string | undefined {
  let state: string | undefined;
  for (const column of COLUMNS) {
    if (labels.includes(column.label)) state = column.label;
  }
  return state;
}

/**
 * Der offene PR zu einem Issue: der Builder pusht auf `panda/issue-<n>` und schreibt
 * `Closes #<n>` in den PR. Beides zählt, damit auch von Hand geöffnete PRs passen.
 */
export function findPullRequest(issueNumber: number, pulls: GhPull[]): PullRef | undefined {
  const closes = new RegExp(`\\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\\s+#${issueNumber}\\b`, 'i');
  const pull = pulls.find(
    (p) => p.head.ref === `panda/issue-${issueNumber}` || closes.test(p.body ?? '')
  );
  return pull ? { number: pull.number, url: pull.html_url } : undefined;
}

/** Link auf einen Workflow-Lauf, wie ihn die Worker in ihren Fehlerkommentar schreiben. */
const RUN_URL = /https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/actions\/runs\/\d+/;

/** Der neueste Lauf-Link aus den Kommentaren eines Issues (Fehlerkommentar der Worker). */
export function extractRunUrl(comments: GhComment[]): string | undefined {
  const newestFirst = [...comments].sort((a, b) => b.created_at.localeCompare(a.created_at));
  for (const comment of newestFirst) {
    const match = comment.body?.match(RUN_URL);
    if (match) return match[0];
  }
  return undefined;
}

/** Vereinfacht einen Workflow-Lauf für die Anzeige. */
export function toRunInfo(repo: string, run: GhRun): RunInfo {
  return {
    repo,
    workflow: run.name ?? 'Workflow',
    title: run.display_title,
    url: run.html_url,
    status: run.status ?? 'unknown',
    startedAt: run.run_started_at ?? run.created_at
  };
}

/**
 * Ordnet einen laufenden Workflow einem Issue zu. Läufe, die ein Issue-Ereignis
 * auslöst, tragen den Issue-Titel als `display_title`; das ist die einzige Brücke,
 * die die API ohne Logs hergibt.
 */
export function findRunningRun(issueTitle: string, runs: RunInfo[]): RunInfo | undefined {
  return runs.find((run) => run.title === issueTitle);
}

/** Baut die Karte eines Issues; `undefined`, wenn es kein Panda-Issue ist. */
export function toCard(repo: string, issue: GhIssue, pulls: GhPull[], runs: RunInfo[]): Card | undefined {
  if (issue.pull_request) return undefined;
  const labels = labelNames(issue);
  const state = pandaState(labels);
  if (!state) return undefined;
  return {
    repo,
    number: issue.number,
    title: issue.title,
    url: issue.html_url,
    state,
    auto: labels.includes(AUTO_LABEL),
    updatedAt: issue.updated_at,
    pr: findPullRequest(issue.number, pulls),
    running: findRunningRun(issue.title, runs)
  };
}

/** Verteilt Karten auf die Spalten, innerhalb einer Spalte die zuletzt geänderten oben. */
export function groupIntoColumns(cards: Card[]): Column[] {
  return COLUMNS.map((column) => ({
    ...column,
    cards: cards
      .filter((card) => card.state === column.label)
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
  }));
}

/** Wie viele Issues gerade auf Reiner warten (alle Gate-Spalten zusammen). */
export function countWaitingOnHuman(columns: Column[]): number {
  return columns.filter((c) => c.gate).reduce((sum, c) => sum + c.cards.length, 0);
}
