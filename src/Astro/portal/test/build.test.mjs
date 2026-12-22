// 原稿に違反があると astro build が 0 以外で終わる試験。出力は一時フォルダに出す（dist/ に触れない）。
// .astro/ と読み込みの保存先を共有するので、astro build を回す試験はこのファイルに集めて直列にする。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const portal = fileURLToPath(new URL('..', import.meta.url));
// 章の原稿と app.toml も fixtures にする（実際の章が挙げる用語は、用語の fixtures には無いので）
const content = (p) => join(portal, 'test/fixtures/content', p);
function build(fixture, inspect, env = {}) {
  const out = mkdtempSync(join(tmpdir(), 'portal-build-'));
  try {
    const r = spawnSync(process.execPath, ['node_modules/astro/bin/astro.mjs', 'build', '--outDir', out], {
      cwd: portal,
      encoding: 'utf8',
      env: {
        ...process.env,
        GLOSSARY_DIR: join(portal, 'test/fixtures/glossary', fixture),
        CHAPTERS_DIR: content('ok/chapters'),
        APPS_DIR: content('ok/apps'),
        ...env,
      },
    });
    inspect?.(out);
    return { status: r.status, log: r.stdout + r.stderr };
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
}

test('通る原稿ではビルドが 0 で終わる', () => {
  const r = build('ok', (out) => {
    // fixtures の実装にはサムネイルが無い
    assert.match(readFileSync(join(out, 'index.html'), 'utf8'), /<li id="app-x-app"[\s\S]*画像はまだ無い/);
  });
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

// 詳細ページの試験（画面 2.3）。本文（Markdown）は、実際の原稿は本文が空なので、fixtures の tls.md で確かめる
test('原稿に本文（Markdown）があれば、詳細ページの「解説」に描かれ、空なら節を出さない', () => {
  const r = build('ok', (out) => {
    const html = (slug) => readFileSync(join(out, `glossary/${slug}/index.html`), 'utf8');
    assert.match(html('tls'), /<section aria-label="解説">[\s\S]*<h1[^>]*>試験用の本文<\/h1>[\s\S]*Markdown の本文は/);
    assert.doesNotMatch(html('http'), /aria-label="解説"/);
  });
  assert.equal(r.status, 0, r.log);
});

// 引用符なしの YAML の日付は、パーサーが 2026-02-31 を 03-03 に繰り上げて Date にする。読み込みが生の文字列を渡すので、ビルドでも落ちる
test('引用符なしの存在しない日付（checked: 2026-02-31）でビルドが落ちる', () => {
  const r = build('bad-date-unquoted');
  assert.notEqual(r.status, 0);
  assert.match(r.log, /a\.md: \[schema\] sources\.0\.checked: YYYY-MM-DD の、実在する日で書く/);
});

// 詳細ページの JSON-LD は <script> の中に生で埋める。値に </script> があっても、タグが閉じず、JSON として元に戻る
test('定義に </script><img …> があっても、詳細ページの JSON-LD は閉じず、JSON.parse で元の文字列に戻る', () => {
  const evil = '</script><img src=x onerror=alert(1)>';
  const r = build('xss-script-close', (out) => {
    const html = readFileSync(join(out, 'glossary/xss/index.html'), 'utf8');
    // <meta name="description" content="…"> の属性値の中の < は、タグとして読まれない。属性値を除いて、生のタグが無いことを見る
    const outsideAttrs = html.replace(/="[^"]*"/g, '=""');
    assert.doesNotMatch(outsideAttrs, /<img src=x/);
    assert.doesNotMatch(outsideAttrs, /<b>/);
    const ld = JSON.parse(html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1]);
    assert.ok(ld.description['@value'].includes(evil));
    assert.deepEqual(ld.alternateName, ['別名</script><b>']);
    assert.ok(ld['skos:note'][0].startsWith('テスト用の出典</script>'));
  });
  assert.equal(r.status, 0, r.log);
});

test('fixtures の章と app.toml でビルドでき、件数が合う（transcripts/ は数えない）', () => {
  const r = build('ok', (out) => {
    const html = readFileSync(join(out, 'index.html'), 'utf8');
    for (const [name, n] of [['glossary', 6], ['chapters', 1], ['showcase', 1]]) assert.match(html, new RegExp(`data-count="${name}">${n}<`));
  });
  assert.equal(r.status, 0, r.log);
});

test('章の frontmatter の違反は全件を出してから落ちる', () => {
  const r = build('ok', undefined, { CHAPTERS_DIR: content('bad-schema/chapters') });
  assert.notEqual(r.status, 0);
  assert.match(r.log, /章の原稿に違反が 3 件/);
  assert.match(r.log, /1-1-a\.md: \[schema\] name/);
  assert.match(r.log, /1-2-b\.md: \[schema\].*titel/);
});

test('app.toml の違反は全件を出してから落ちる', () => {
  const r = build('ok', undefined, { APPS_DIR: content('bad-schema/apps') });
  assert.notEqual(r.status, 0);
  assert.match(r.log, /app\.toml に違反が 3 件/);
  assert.match(r.log, /x-app\/app\.toml: \[schema\] kind/);
  assert.match(r.log, /x-app\/app\.toml: \[schema\] start/);
  assert.match(r.log, /y-app\/app\.toml: \[id\]/); // スキーマに落ちた x-app は id の検査に進まない
});

test('章が無い実装と用語を挙げると、ビルドが落ちる', () => {
  const r = build('ok', undefined, { CHAPTERS_DIR: content('bad-ref/chapters') });
  assert.notEqual(r.status, 0);
  assert.match(r.log, /\[unknown-app\] apps の「missing-app」/);
  assert.match(r.log, /\[unknown-term\] terms の「missing-term」/);
});
