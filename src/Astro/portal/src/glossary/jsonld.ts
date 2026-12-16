// seed.json の中身から JSON-LD（terms.jsonld）を作る純粋な関数。@context は文書の中に書く（網から取らない）。
// 関係の語彙の対応づけと出典は content/chapters/02-glossary-ontology/2-4-export.md。
import type { Seed } from './seed.ts';

// 保存する 5 種の関係 → プロパティ。lwa: は自前の語彙（下の vocab で SKOS・OWL の語との関係を宣言する）
const PROPERTY: Record<string, string> = {
  broader: 'skos:broader', related: 'skos:related', requires: 'lwa:requires',
  alternative: 'lwa:alternative', implements: 'lwa:implements',
};

const ja = (v: string) => ({ '@language': 'ja', '@value': v });
const en = (v: string) => ({ '@language': 'en', '@value': v });
const ref = (id: string) => ({ '@id': id });

export function buildJsonLd(seed: Seed, site: string) {
  const base = `${site.replace(/\/+$/, '')}/glossary`;
  const setId = `${base}/`, termId = (slug: string) => `${base}/${slug}/`, categoryId = (id: string) => `${base}/#category-${id}`; // 索引（/glossary/）の見出しの id。引くと索引が開く
  const relations = new Map<string, Record<string, { '@id': string }[]>>();
  for (const r of seed.relations) {
    const props = relations.get(r.from) ?? {};
    (props[PROPERTY[r.type]] ??= []).push(ref(termId(r.to)));
    relations.set(r.from, props);
  }
  const vocab = (id: string, label: string, comment: string, extra: object = {}) =>
    ({ '@id': id, '@type': 'rdf:Property', 'rdfs:label': label, 'rdfs:comment': comment, ...extra });

  return {
    '@context': {
      '@vocab': 'https://schema.org/',
      skos: 'http://www.w3.org/2004/02/skos/core#',
      owl: 'http://www.w3.org/2002/07/owl#',
      rdf: 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
      rdfs: 'http://www.w3.org/2000/01/rdf-schema#',
      lwa: `${base}/vocab#`,
    },
    '@graph': [
      {
        '@id': setId, '@type': ['DefinedTermSet', 'skos:ConceptScheme'],
        name: [ja('LearnWebApps 用語集'), en('LearnWebApps Glossary')],
        hasDefinedTerm: seed.terms.map((t) => ref(termId(t.slug))),
      },
      ...seed.categories.map((c) => ({
        '@id': categoryId(c.id), '@type': ['DefinedTermSet', 'skos:ConceptScheme'],
        name: [ja(c.ja), en(c.en)], isPartOf: ref(setId),
      })),
      ...seed.terms.map((t) => ({
        '@id': termId(t.slug), '@type': ['DefinedTerm', 'skos:Concept'],
        termCode: t.slug,
        name: [ja(t.ja), en(t.en)],
        'skos:prefLabel': [ja(t.ja), en(t.en)],
        ...(t.aliases.length && { alternateName: t.aliases, 'skos:altLabel': t.aliases }),
        description: ja(t.definition),
        'skos:definition': ja(t.definition),
        inDefinedTermSet: ref(setId),
        'skos:inScheme': ref(categoryId(t.category)),
        'lwa:chapter': t.chapters,
        'skos:note': t.sources.map((s) => `${s.title} <${s.url}> (checked ${s.checked})`),
        ...relations.get(t.slug),
      })),
      vocab('lwa:requires', 'requires', '前提。この語を学ぶ前に知っておく語。学習の順序', { 'rdfs:subPropertyOf': ref('skos:semanticRelation') }),
      vocab('lwa:alternative', 'alternative', '代替。同じ目的に使える別の選択肢。対称（出力は from < to の 1 行）', {
        '@type': ['rdf:Property', 'owl:SymmetricProperty'], 'rdfs:subPropertyOf': ref('skos:related'),
      }),
      vocab('lwa:implements', 'implements', '仕様。この語は、挙げた仕様を実装したもの', { 'owl:inverseOf': ref('lwa:implementedBy') }),
      vocab('lwa:implementedBy', 'implementedBy', '実装。lwa:implements の逆向き', { 'owl:inverseOf': ref('lwa:implements') }),
      vocab('lwa:chapter', 'chapter', 'この語が出てくる章の番号（0〜26）'),
    ],
  };
}

// 詳細ページに埋める 1 語分。terms.jsonld の @graph にある、その語の節に同じ @context をつけただけ（食い違わない）
export function termJsonLd(doc: ReturnType<typeof buildJsonLd>, slug: string) {
  const node = doc['@graph'].find((n) => 'termCode' in n && n.termCode === slug);
  if (!node) throw new Error(`JSON-LD に ${slug} が無い`);
  return { '@context': doc['@context'], ...node };
}
