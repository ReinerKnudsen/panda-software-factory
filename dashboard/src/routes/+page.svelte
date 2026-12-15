<!--
  +page.svelte
  Die Übersicht: wer wartet auf Reiner, was läuft, und das Board aller Panda-Issues.
  Lädt sich jede Minute neu, solange der Tab sichtbar ist.
-->
<script lang="ts">
  import { invalidateAll } from '$app/navigation';
  import BoardColumn from '$lib/components/BoardColumn.svelte';
  import RunList from '$lib/components/RunList.svelte';
  import { countWaitingOnHuman } from '$lib/board';
  import { formatClock } from '$lib/format';
  import type { PageProps } from './$types';

  /** Abstand zwischen zwei automatischen Aktualisierungen. */
  const REFRESH_MS = 60_000;

  let { data }: PageProps = $props();
  let refreshing = $state(false);
  let now = $state(new Date());

  let waiting = $derived(countWaitingOnHuman(data.columns));

  async function refresh() {
    refreshing = true;
    await invalidateAll();
    now = new Date();
    refreshing = false;
  }

  $effect(() => {
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') refresh();
    }, REFRESH_MS);
    return () => clearInterval(timer);
  });
</script>

<svelte:head>
  <title>{waiting > 0 ? `(${waiting}) ` : ''}Panda Factory</title>
</svelte:head>

<main>
  <header>
    <div>
      <h1>Panda Factory</h1>
      <p class="repos">{data.repos.join(' · ')}</p>
    </div>
    <div class="status">
      <span class="waiting" class:none={waiting === 0}>
        {waiting === 0 ? 'Nichts wartet auf dich' : `${waiting} ${waiting === 1 ? 'Issue wartet' : 'Issues warten'} auf dich`}
      </span>
      <button onclick={refresh} disabled={refreshing}>
        {refreshing ? 'Lädt …' : 'Aktualisieren'}
      </button>
      <span class="stamp">Stand {formatClock(data.fetchedAt)}</span>
    </div>
  </header>

  {#each data.errors as err (err.repo)}
    <p class="error">{err.repo}: {err.message}</p>
  {/each}

  <RunList runs={data.runs} {now} />

  <div class="board">
    {#each data.columns as column (column.label)}
      <BoardColumn {column} {now} />
    {/each}
  </div>
</main>

<style>
  main {
    padding: 20px 24px 40px;
    display: grid;
    gap: 16px;
  }
  header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 12px;
  }
  h1 {
    margin: 0;
    font-size: 22px;
  }
  .repos,
  .stamp {
    margin: 0;
    color: var(--muted);
    font-size: 12px;
  }
  .status {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .waiting {
    color: var(--accent);
    font-weight: 600;
  }
  .waiting.none {
    color: var(--ok);
  }
  button {
    background: var(--surface-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 12px;
    font: inherit;
    cursor: pointer;
  }
  button:disabled {
    opacity: 0.6;
    cursor: default;
  }
  .error {
    margin: 0;
    padding: 8px 12px;
    border: 1px solid var(--danger);
    border-radius: 8px;
    color: var(--danger);
  }
  .board {
    display: grid;
    grid-auto-flow: column;
    grid-auto-columns: minmax(180px, 1fr);
    gap: 12px;
    overflow-x: auto;
    align-items: start;
    padding-bottom: 8px;
  }
</style>
