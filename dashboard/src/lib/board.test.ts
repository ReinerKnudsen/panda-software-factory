// board.test.ts
// Prüft die Übersetzung von GitHub-Daten ins Board, ohne Netzwerk.
import { describe, expect, it } from 'vitest';
import {
  countWaitingOnHuman,
  extractRunUrl,
  findPullRequest,
  groupIntoColumns,
  pandaState,
  toCard,
  type GhIssue,
  type GhPull,
  type RunInfo
} from './board';

const issue = (over: Partial<GhIssue> = {}): GhIssue => ({
  number: 12,
  title: 'Berichte als CSV exportieren',
  html_url: 'https://github.com/o/r/issues/12',
  updated_at: '2026-12-15T10:00:00Z',
  labels: [{ name: 'panda:spec-review' }],
  ...over
});

const pull = (over: Partial<GhPull> = {}): GhPull => ({
  number: 13,
  title: 'CSV-Export',
  html_url: 'https://github.com/o/r/pull/13',
  body: null,
  head: { ref: 'feature' },
  ...over
});

describe('pandaState', () => {
  it('liefert das Zustands-Label und ignoriert andere Labels', () => {
    expect(pandaState(['bug', 'panda:building'])).toBe('panda:building');
  });

  it('ignoriert panda:auto, weil es kein Zustand ist', () => {
    expect(pandaState(['panda:auto'])).toBeUndefined();
  });

  it('nimmt bei mehreren Zuständen den, der im Ablauf am weitesten ist', () => {
    expect(pandaState(['panda:spec-review', 'panda:analyze'])).toBe('panda:spec-review');
  });
});

describe('findPullRequest', () => {
  it('findet den PR über den Branch des Builders', () => {
    const pr = findPullRequest(12, [pull({ head: { ref: 'panda/issue-12' } })]);
    expect(pr).toEqual({ number: 13, url: 'https://github.com/o/r/pull/13' });
  });

  it('findet den PR über "Closes #12" im Text', () => {
    expect(findPullRequest(12, [pull({ body: 'Fertig.\n\nCloses #12' })])?.number).toBe(13);
  });

  it('verwechselt #12 nicht mit #123', () => {
    expect(findPullRequest(12, [pull({ body: 'Closes #123' })])).toBeUndefined();
  });
});

describe('extractRunUrl', () => {
  it('nimmt den Lauf-Link aus dem neuesten Fehlerkommentar', () => {
    const url = extractRunUrl([
      { created_at: '2026-12-14T10:00:00Z', body: 'See https://github.com/o/r/actions/runs/1' },
      { created_at: '2026-12-15T10:00:00Z', body: 'See the [run](https://github.com/o/r/actions/runs/2).' },
      { created_at: '2026-12-13T10:00:00Z', body: 'Kein Link' }
    ]);
    expect(url).toBe('https://github.com/o/r/actions/runs/2');
  });

  it('liefert nichts, wenn kein Kommentar einen Link enthält', () => {
    expect(extractRunUrl([{ created_at: '2026-12-15T10:00:00Z', body: null }])).toBeUndefined();
  });
});

describe('toCard', () => {
  const run: RunInfo = {
    repo: 'o/r',
    workflow: 'Panda',
    title: 'Berichte als CSV exportieren',
    url: 'https://github.com/o/r/actions/runs/9',
    status: 'in_progress',
    startedAt: '2026-12-15T10:05:00Z'
  };

  it('überspringt Pull Requests, die die Issues-API mitliefert', () => {
    expect(toCard('o/r', issue({ pull_request: {} }), [], [])).toBeUndefined();
  });

  it('überspringt Issues ohne Panda-Zustand', () => {
    expect(toCard('o/r', issue({ labels: ['bug'] }), [], [])).toBeUndefined();
  });

  it('verknüpft Auto-Label und laufenden Workflow', () => {
    const card = toCard('o/r', issue({ labels: ['panda:analyzing', 'panda:auto'] }), [], [run]);
    expect(card).toMatchObject({ state: 'panda:analyzing', auto: true, running: run });
  });
});

describe('groupIntoColumns', () => {
  it('verteilt Karten auf Spalten und zählt die Gates', () => {
    const cards = [
      toCard('o/r', issue({ number: 1 }), [], [])!,
      toCard('o/r', issue({ number: 2, labels: ['panda:pr-open'] }), [], [])!,
      toCard('o/r', issue({ number: 3, labels: ['panda:building'] }), [], [])!
    ];
    const columns = groupIntoColumns(cards);
    expect(columns.find((c) => c.label === 'panda:building')?.cards.map((c) => c.number)).toEqual([3]);
    expect(countWaitingOnHuman(columns)).toBe(2);
  });

  it('zeigt die zuletzt geänderten Issues oben', () => {
    const cards = [
      toCard('o/r', issue({ number: 1, updated_at: '2026-12-01T00:00:00Z' }), [], [])!,
      toCard('o/r', issue({ number: 2, updated_at: '2026-12-10T00:00:00Z' }), [], [])!
    ];
    const review = groupIntoColumns(cards).find((c) => c.label === 'panda:spec-review');
    expect(review?.cards.map((c) => c.number)).toEqual([2, 1]);
  });
});
