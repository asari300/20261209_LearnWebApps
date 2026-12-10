// 原稿に違反があると astro build が 0 以外で終わる試験。出力は一時フォルダに出す（dist/ に触れない）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const portal = fileURLToPath(new URL('..', import.meta.url));
function build(fixture) {
  const out = mkdtempSync(join(tmpdir(), 'portal-build-'));
  try {
    const r = spawnSync(process.execPath, ['node_modules/astro/bin/astro.mjs', 'build', '--outDir', out], {
      cwd: portal,
      encoding: 'utf8',
      env: { ...process.env, GLOSSARY_DIR: join(portal, 'test/fixtures/glossary', fixture) },
    });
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
