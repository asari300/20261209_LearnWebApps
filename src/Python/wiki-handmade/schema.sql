-- 用語集 Wiki の SQLite のスキーマ（契約 1.1.0。README の 9）。
-- ORM のマイグレーションで同じ構造を作ってよい。契約テストは HTTP だけを見る。
-- 外部キーは接続ごとの設定なので、実装は接続のたびに PRAGMA foreign_keys = ON を実行する。
PRAGMA foreign_keys = ON;

CREATE TABLE terms (
  slug       TEXT NOT NULL PRIMARY KEY,
  ja         TEXT NOT NULL,
  en         TEXT NOT NULL,
  yomi       TEXT NOT NULL,
  definition TEXT NOT NULL,
  -- 分類は 11 個で固定。足すときは契約の版を上げる（README の 12）
  category   TEXT NOT NULL CHECK (category IN (
    'protocol', 'rendering', 'data-api', 'framework', 'security', 'ui-ux',
    'dev-process', 'infrastructure', 'hardware', 'ai', 'semantics'))
) STRICT;

-- 別名。重複は持たない。応答では昇順に並べる
CREATE TABLE aliases (
  slug  TEXT NOT NULL REFERENCES terms (slug) ON DELETE CASCADE,
  alias TEXT NOT NULL,
  PRIMARY KEY (slug, alias)
) STRICT;

-- 関係は 5 種の向きのまま 1 行ずつ保存する。逆向き（narrower など）は保存せず、応答で導く。
-- related と alternative は対称なので、source < target の向きに揃えた 1 行だけを持つ。
CREATE TABLE relations (
  source TEXT NOT NULL REFERENCES terms (slug) ON DELETE CASCADE,
  type   TEXT NOT NULL CHECK (type IN ('broader', 'related', 'requires', 'alternative', 'implements')),
  target TEXT NOT NULL REFERENCES terms (slug) ON DELETE CASCADE,
  PRIMARY KEY (source, type, target),
  CHECK (source <> target),
  CHECK (type NOT IN ('related', 'alternative') OR source < target)
) STRICT;

CREATE INDEX relations_target ON relations (target, type);
