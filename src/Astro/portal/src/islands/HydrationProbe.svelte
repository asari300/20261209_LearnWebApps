<script lang="ts">
  // /lab/directives/ の観察用。同じ島を client ディレクティブだけ変えて置く
  import { onMount } from 'svelte';

  let { name }: { name: string } = $props();
  let at = $state<number>();
  let clicks = $state(0);
  onMount(() => { at = Math.round(performance.now()); });
</script>

<p>{at === undefined ? 'まだ hydrate していない（サーバが出した HTML だけ）' : `hydrate した（ページを開いてから ${at} ms）`}</p>
<button type="button" disabled={at === undefined} onclick={() => clicks++}>{name} の島を押す（{clicks} 回）</button>
