// overview.ts
// Sammelt pro Repo Issues, offene PRs und laufende Workflows und baut daraus das Board.
// Fällt ein Repo aus (z. B. fehlende Rechte), zeigt das Board die anderen trotzdem.
import {
  extractRunUrl,
  groupIntoColumns,
  toCard,
  toRunInfo,
  type Card,
  type Column,
  type GhComment,
  type GhIssue,
  type GhPull,
  type GhRun,
  type RunInfo
} from '$lib/board';
import { getList, getObject } from './github';
import { loadRepos } from './repos';

export type Overview = {
  repos: string[];
  columns: Column[];
  runs: RunInfo[];
  errors: { repo: string; message: string }[];
  fetchedAt: string;
};

/** Workflow-Zustände, die als „läuft gerade“ zählen. */
const ACTIVE_RUN_STATES = ['in_progress', 'queued'] as const;

async function loadActiveRuns(repo: string): Promise<RunInfo[]> {
  const responses = await Promise.all(
    ACTIVE_RUN_STATES.map((status) =>
      getObject<{ workflow_runs: GhRun[] }>(`/repos/${repo}/actions/runs?status=${status}&per_page=50`)
    )
  );
  return responses.flatMap((r) => r.workflow_runs.map((run) => toRunInfo(repo, run)));
}

async function loadRepo(repo: string): Promise<{ cards: Card[]; runs: RunInfo[] }> {
  const [issues, pulls, runs] = await Promise.all([
    getList<GhIssue>(`/repos/${repo}/issues?state=open&per_page=100`),
    getList<GhPull>(`/repos/${repo}/pulls?state=open&per_page=100`),
    loadActiveRuns(repo)
  ]);

  const cards = issues
    .map((issue) => toCard(repo, issue, pulls, runs))
    .filter((card): card is Card => card !== undefined);

  // Nur für fehlgeschlagene Issues die Kommentare laden: dort steht der Lauf-Link.
  await Promise.all(
    cards
      .filter((card) => card.state === 'panda:failed')
      .map(async (card) => {
        const comments = await getList<GhComment>(`/repos/${repo}/issues/${card.number}/comments?per_page=100`);
        card.failedRunUrl = extractRunUrl(comments);
      })
  );

  return { cards, runs };
}

export async function loadOverview(): Promise<Overview> {
  const repos = await loadRepos();
  const results = await Promise.allSettled(repos.map(loadRepo));

  const cards: Card[] = [];
  const runs: RunInfo[] = [];
  const errors: Overview['errors'] = [];
  results.forEach((result, i) => {
    if (result.status === 'fulfilled') {
      cards.push(...result.value.cards);
      runs.push(...result.value.runs);
    } else {
      errors.push({ repo: repos[i], message: String(result.reason?.message ?? result.reason) });
    }
  });

  runs.sort((a, b) => b.startedAt.localeCompare(a.startedAt));
  return { repos, columns: groupIntoColumns(cards), runs, errors, fetchedAt: new Date().toISOString() };
}
