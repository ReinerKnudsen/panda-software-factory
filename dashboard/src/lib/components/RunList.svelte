<!--
  RunList.svelte
  Alle Workflow-Läufe, die gerade laufen oder warten, über alle Repos.
-->
<script lang="ts">
  import type { RunInfo } from '$lib/board';
  import { formatClock, formatRelative } from '$lib/format';

  type Props = { runs: RunInfo[]; now: Date };
  let { runs, now }: Props = $props();
</script>

<section>
  <h2>Laufende Workflows <span class="count">{runs.length}</span></h2>
  {#if runs.length === 0}
    <p class="empty">Gerade läuft nichts.</p>
  {:else}
    <ul>
      {#each runs as run (run.url)}
        <li>
          <span class="status" class:queued={run.status === 'queued'}>
            {run.status === 'queued' ? 'wartet' : 'läuft'}
          </span>
          <span class="repo">{run.repo.split('/')[1]}</span>
          <a href={run.url} target="_blank" rel="noreferrer">{run.title}</a>
          <span class="workflow">{run.workflow}</span>
          <time datetime={run.startedAt}>seit {formatClock(run.startedAt)} ({formatRelative(run.startedAt, now)})</time>
        </li>
      {/each}
    </ul>
  {/if}
</section>

<style>
  section {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 16px;
  }
  h2 {
    margin: 0 0 8px;
    font-size: 14px;
  }
  .count {
    color: var(--muted);
    font-weight: 400;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 6px;
  }
  li {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: baseline;
  }
  .status {
    color: var(--ok);
    font-size: 12px;
    font-weight: 600;
    min-width: 40px;
  }
  .status.queued {
    color: var(--muted);
  }
  .repo {
    font-weight: 600;
  }
  .workflow,
  time,
  .empty {
    color: var(--muted);
    font-size: 12px;
  }
  .empty {
    margin: 0;
  }
</style>
