// ビルド時の集計。Astro に依存しない純粋な関数。
export type State = 'planned' | 'wip' | 'done';

type ChapterEntry = { data: { chapter: number; state: State; apps: string[] } };

export const CHAPTER_COUNT = 27; // 第 0〜26 章（chapterSchema の chapter の範囲）

// 章ごとの状態。解説の原稿が無い章は none（着手していないとは限らないので planned と分ける）。
export function chapterProgress(chapters: ChapterEntry[], apps: { id: string; state: State }[]) {
  return Array.from({ length: CHAPTER_COUNT }, (_, chapter) => {
    const mine = chapters.filter((c) => c.data.chapter === chapter);
    const ids = [...new Set(mine.flatMap((c) => c.data.apps))].sort();
    const states = [...mine.map((c) => c.data.state), ...apps.filter((a) => ids.includes(a.id)).map((a) => a.state)];
    const state: State | 'none' = !mine.length ? 'none' : states.every((s) => s === 'done') ? 'done' : states.every((s) => s === 'planned') ? 'planned' : 'wip';
    return { chapter, sections: mine.length, apps: ids, state };
  });
}

export const countBy = <T extends string>(values: T[], keys: readonly T[]) => keys.map((k) => [k, values.filter((v) => v === k).length] as const);
