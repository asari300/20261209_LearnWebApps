// コレクションから seed を作る（Astro のビルドの中だけで動く。純粋な部分は seed.ts）。
import { getCollection } from 'astro:content';
import categories from '../../../../../content/glossary/categories.json' with { type: 'json' };
import { buildSeed } from './seed.ts';

export const loadSeed = async () =>
  buildSeed((await getCollection('glossary')).map((e) => ({ slug: e.id, data: e.data })), categories);
