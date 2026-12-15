<!--
  IssueCard.svelte
  Eine Karte pro Issue: Titel, Repo, Links zu Issue, PR und ggf. gescheitertem Lauf.
-->
<script lang="ts">
  import type { Card } from '$lib/board';
  import { formatClock, formatRelative } from '$lib/format';

  type Props = { card: Card; now: Date };
  let { card, now }: Props = $props();

  /** Nur der Repo-Name, der Besitzer ist bei Reiner immer derselbe. */
  let repoName = $derived(card.repo.split('/')[1]);
</script>

<article class="card">
  <div class="meta">
    <span class="repo">{repoName}</span>
    <a href={card.url} target="_blank" rel="noreferrer">#{card.number}</a>
    {#if card.auto}<span class="tag">auto</span>{/if}
  </div>
  <a class="title" href={card.url} target="_blank" rel="noreferrer">{card.title || '(ohne Titel)'}</a>
  <div class="links">
    {#if card.pr}
      <a href={card.pr.url} target="_blank" rel="noreferrer">PR #{card.pr.number}</a>
    {/if}
    {#if card.failedRunUrl}
      <a class="failed" href={card.failedRunUrl} target="_blank" rel="noreferrer">Gescheiterter Lauf</a>
    {/if}
    {#if card.running}
      <a class="running" href={card.running.url} target="_blank" rel="noreferrer">
        <span class="dot"></span>läuft seit {formatClock(card.running.startedAt)}
      </a>
    {/if}
  </div>
  <time datetime={card.updatedAt}>geändert {formatRelative(card.updatedAt, now)}</time>
</article>

<style>
  .card {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 12px;
    display: grid;
    gap: 6px;
  }
  .meta {
    display: flex;
    gap: 8px;
    align-items: center;
    font-size: 12px;
    color: var(--muted);
  }
  .repo {
    font-weight: 600;
  }
  .tag {
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 0 5px;
    font-size: 11px;
  }
  .title {
    color: var(--text);
    font-weight: 500;
  }
  .links {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
  }
  .links:empty {
    display: none;
  }
  .failed {
    color: var(--danger);
  }
  .running {
    color: var(--ok);
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--ok);
    animation: pulse 1.6s ease-in-out infinite;
  }
  time {
    font-size: 11px;
    color: var(--muted);
  }
  @keyframes pulse {
    50% {
      opacity: 0.3;
    }
  }
</style>
