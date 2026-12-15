<!--
  +layout.svelte
  Globale Styles (dunkles Thema). Alles andere ist in den Komponenten gekapselt.
-->
<script lang="ts">
  import '../app.css';
  import type { Snippet } from 'svelte';

  type Props = { children: Snippet };
  let { children }: Props = $props();
</script>

{@render children()}
