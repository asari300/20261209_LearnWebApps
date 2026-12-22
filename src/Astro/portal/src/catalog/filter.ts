// ギャラリーの絞り込み（Astro にも DOM にも依存しない純粋な関数）と、値の表示名。
// ブラウザの JS に入るので、ここから zod などを読み込まない。
export const AXES = [['language', '言語'], ['kind', '種類'], ['state', '状態'], ['level', '目標レベル']] as const;
export type Axis = (typeof AXES)[number][0];
export type Item = { id: string; language: string; kind: string; state: string; level?: string };
export type Selection = Record<Axis, string>; // 空文字は「すべて」

export const NO_SELECTION: Selection = { language: '', kind: '', state: '', level: '' };
export const KIND_LABEL = { server: 'サーバ', client: 'クライアント', static: '静的' };
export const STATE_LABEL = { planned: '予定', wip: '作成中', done: '完成' };

export const valueLabel = (axis: Axis, value: string): string =>
  ((axis === 'kind' ? KIND_LABEL : axis === 'state' ? STATE_LABEL : {}) as Record<string, string>)[value] ?? value;

// 選んだ軸のすべてに合うものだけ。level の無い実装は、level を選ぶと外れる
export const matches = (item: Item, selected: Selection) => AXES.every(([a]) => !selected[a] || item[a] === selected[a]);

// データに実際にある値だけを選択肢にする
export const options = (items: Item[], axis: Axis) => [...new Set(items.flatMap((i) => i[axis] ?? []))].sort();
