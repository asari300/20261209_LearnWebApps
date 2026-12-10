// 原稿に違反があると astro build が 0 以外で終わる試験。出力は一時フォルダに出す（dist/ に触れない）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const portal = fileURLToPath(new URL('..', import.meta.url));
function build(fixture, inspect) {
  const out = mkdtempSync(join(tmpdir(), 'portal-build-'));
  try {
    const r = spawnSync(process.execPath, ['node_modules/astro/bin/astro.mjs', 'build', '--outDir', out], {
      cwd: portal,
      encoding: 'utf8',
      env: { ...process.env, GLOSSARY_DIR: join(portal, 'test/fixtures/glossary', fixture) },
    });
    inspect?.(out);
    return { status: r.status, log: r.stdout + r.stderr };
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
}

test('通る原稿ではビルドが 0 で終わる', () => {
  const r = build('ok');
  assert.equal(r.status, 0, r.log);
});

test('壊れた参照があるとビルドが 0 以外で終わり、原因を出す', () => {
  const r = build('bad-unknown-term');
  assert.notEqual(r.status, 0);
  assert.match(r.log, /a\.md: \[unknown-term\] .*missing/);
});

test('違反は全件を出してから落ちる（スキーマ違反も含めて 6 件）', () => {
  const r = build('bad-definition');
  assert.notEqual(r.status, 0);
  assert.match(r.log, /違反が 6 件/);
});

// 詳細ページの試験（画面 2.3）。本文（Markdown）は、実際の原稿が 63 語とも空なので、fixtures の tls.md で確かめる
test('原稿に本文（Markdown）があれば、詳細ページの「解説」に描かれ、空なら節を出さない', () => {
  const r = build('ok', (out) => {
    const html = (slug) => readFileSync(join(out, `glossary/${slug}/index.html`), 'utf8');
    assert.match(html('tls'), /<section aria-label="解説">[\s\S]*<h1[^>]*>試験用の本文<\/h1>[\s\S]*Markdown の本文は/);
    assert.doesNotMatch(html('http'), /aria-label="解説"/);
  });
  assert.equal(r.status, 0, r.log);
});
