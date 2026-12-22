<script lang="ts">
  // ギャラリーの絞り込み。カードは Astro が出した静的な HTML のままで、この島は li の hidden を切り替えるだけ
  import { flushSync, onMount } from 'svelte';
  import { AXES, NO_SELECTION, matches, options, valueLabel, type Item, type Selection } from '../catalog/filter.ts';
  import { COPIED } from './events.ts';

  let { items }: { items: Item[] } = $props();
  let ready = $state(false); // JS が動くまで操作部品を出さない
  let selected = $state<Selection>({ ...NO_SELECTION });
  let copied = $state('');
  const shown = $derived(items.filter((i) => matches(i, selected)));
  const reset = () => (selected = { ...NO_SELECTION });

  $effect(() => {
    const ids = new Set(shown.map((i) => i.id));
    for (const { id } of items) document.getElementById(`app-${id}`)?.toggleAttribute('hidden', !ids.has(id));
  });

  onMount(() => {
    ready = true;
    const onCopied = (e: Event) => (copied = (e as CustomEvent<string>).detail);
    // 章のマスのリンク先が絞り込みで隠れていたら、解除してから移動させる
    const onClick = (e: Event) => {
      const id = (e.target as Element).closest('a[href^="#app-"]')?.getAttribute('href')?.slice('#app-'.length);
      if (id && !shown.some((i) => i.id === id)) flushSync(reset);
    };
    document.addEventListener(COPIED, onCopied);
    document.addEventListener('click', onClick);
    return () => {
      document.removeEventListener(COPIED, onCopied);
      document.removeEventListener('click', onClick);
    };
  });
</script>

<form class="filter" aria-label="作ったものの絞り込み" hidden={!ready} onsubmit={(e) => e.preventDefault()}>
  {#each AXES as [axis, label] (axis)}
    <label>{label}
      <select bind:value={selected[axis]} autocomplete="off">
        <option value="">すべて</option>
        {#each options(items, axis) as value (value)}
          <option {value}>{valueLabel(axis, value)}</option>
        {/each}
      </select>
    </label>
  {/each}
  <button type="button" onclick={reset}>絞り込みを解除</button>
</form>
<p role="status" aria-live="polite" hidden={!ready}>{items.length} 件中 {shown.length} 件を表示</p>
{#if copied}<p class="sub">クリップボードに入れた起動コマンド: {copied}</p>{/if}
