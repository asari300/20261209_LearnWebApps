// 文字列が ASCII の印字だけなら 'en'（読み上げの言語の切り替え用）。日本語が混じれば指定しない（ページの lang="ja" のまま）
export const langOf = (s: string) => (/^[\x20-\x7E]+$/.test(s) ? 'en' : undefined);
