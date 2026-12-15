<!--
  BoardColumn.svelte
  Eine Spalte pro panda:*-Zustand. Gates (Reiner ist am Zug) und Fehler sind farbig markiert.
-->
<script lang="ts">
  import type { Column } from '$lib/board';
  import IssueCard from './IssueCard.svelte';

  type Props = { column: Column; now: Date };
  let { column, now }: Props = $props();
</script>

<section class="column" class:gate={column.gate} class:failed={column.failed}>
  <header>
    <h2>{column.title}</h2>
    <span class="count">{column.cards.length}</span>
  </header>
  <code>{column.label}</code>
  {#if column.gate && column.cards.length > 0}
    <p class="hint">Du bist am Zug</p>
  {/if}
  <div class="cards">
    {#each column.cards as card (card.repo + card.number)}
      <IssueCard {card} {now} />
    {:else}
      <p class="empty">leer</p>
    {/each}
  </div>
</section>

<style>
  .column {
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 3px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .gate {
    border-top-color: var(--accent);
  }
  .gate:has(.hint) {
    background: color-mix(in srgb, var(--accent) 7%, var(--surface));
  }
  .failed {
    border-top-color: var(--danger);
  }
  header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }
  h2 {
    margin: 0;
    font-size: 14px;
  }
  .count {
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }
  code {
    color: var(--muted);
    font-size: 11px;
  }
  .hint {
    margin: 0;
    color: var(--accent);
    font-size: 12px;
    font-weight: 600;
  }
  .cards {
    display: grid;
    gap: 8px;
    margin-top: 4px;
  }
  .empty {
    color: var(--muted);
    font-size: 12px;
    margin: 0;
  }
</style>
