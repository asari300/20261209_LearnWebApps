// 1 段の近傍（この語と、関係でつながる語）を楕円の上に置く座標の計算。SVG の文字列は作らず、座標と文だけを返す。
import { KEYS, LABELS, type Derived, type RelationKey } from './relations.ts';

export const W = 800;
const RX = 190, RY = 170, CX = W / 2, CY = RY + 70, MAX_LABEL = 10.5; // MAX_LABEL は図の中の名前の幅の上限（全角 1、半角 0.55 で数える）
export const H = CY + RY + 70;

type Node = {
  slug: string; name: string; label: string; // label は図の中に書く短縮形（全文は name）
  kinds: RelationKey[]; // 同じ語が複数の関係でつながるとき、全部。線の見た目は先頭の種類
  x: number; y: number; anchor: 'start' | 'middle' | 'end'; dy: number; // 文字の位置（anchor は text-anchor、dy は点からの縦のずれ）
};

// 楕円の上に置ける数の上限。これを超える語では図を出さない（点と文字が重なって読めない。文字の一覧は残る）
export const MAX_NEIGHBORS = 24;
export const canDraw = (derived: Derived) => {
  const n = new Set(KEYS.flatMap((k) => derived[k])).size;
  return n > 0 && n <= MAX_NEIGHBORS;
};

function clip(s: string) {
  let w = 0, out = '';
  for (const c of s) {
    w += c.charCodeAt(0) < 0x80 ? 0.55 : 1;
    if (w > MAX_LABEL) return `${out}…`;
    out += c;
  }
  return s;
}
const round = (n: number) => Math.round(n * 10) / 10;

export function layoutNeighborhood(derived: Derived, nameOf: (slug: string) => string) {
  const kinds = new Map<string, RelationKey[]>();
  for (const k of KEYS) for (const s of derived[k]) kinds.set(s, [...(kinds.get(s) ?? []), k]);
  const slugs = [...kinds.keys()];
  const nodes: Node[] = slugs.map((slug, i) => {
    const a = (2 * Math.PI * i) / slugs.length - Math.PI / 2; // 真上から時計回り
    const cos = Math.cos(a), sin = Math.sin(a);
    return {
      slug, name: nameOf(slug), label: clip(nameOf(slug)), kinds: kinds.get(slug)!,
      x: round(CX + RX * cos), y: round(CY + RY * sin),
      anchor: cos > 0.15 ? 'start' : cos < -0.15 ? 'end' : 'middle',
      dy: Math.abs(cos) <= 0.15 ? (sin < 0 ? -26 : 22) : 4 + Math.round(18 * sin), // 真上・真下は点の上下に、ほかは外側へ文字を逃がす（隣の点と重ねない）
    };
  });
  return { nodes, center: { x: CX, y: CY } };
}

// 図の代わりの文（SVG の <desc>）。関係の種類ごとに、語の名前を並べる
export function describeNeighborhood(center: string, derived: Derived, nameOf: (slug: string) => string) {
  const parts = KEYS.filter((k) => derived[k].length).map((k) => `${LABELS[k].label}: ${derived[k].map(nameOf).join('、')}`);
  return parts.length ? `「${center}」とつながる語。${parts.join('。')}。` : `「${center}」とつながる語はない。`;
}
