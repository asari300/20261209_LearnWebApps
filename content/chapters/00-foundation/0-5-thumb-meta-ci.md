---
chapter: 0
section: 5
name: サムネイル・メタ情報・CI
state: wip
---

# 0.5 サムネイル・メタ情報・CI（下書き）

状態: 下書き（S041、2026-12-23）。用語とカードは、まだ足していない。

## この節で学ぶこと

- 実装のメタ情報を 1 か所に置き、中間の生成物を作らない
- 生成した画像を、CI で作らずにコミットする判断
- 変わったファイルから、回すべき検査を決める
- CI の権限を絞り、外部のアクションを版で固定する

## メタ情報の一本化

各実装のメタ情報は、そのフォルダの `app.toml` だけに書く（[契約の 13](../../../spec/wiki/README.md)）。読むものは 3 つある。

| 読むもの | 使う鍵 |
| --- | --- |
| [run.py](../../../spec/wiki/run.py)（契約テスト） | `id`・`framework`・`kind`・`start`・`build`・`level` |
| [shoot.py](../../../src/Astro/portal/scripts/shoot.py)（サムネイル） | `id`・`kind`・`start`・`build` |
| ポータルの `showcase` コレクション（[content.config.ts](../../../src/Astro/portal/src/content.config.ts)） | 全部。ビルドのときに検査する |

当初の案は、`app.toml` を `apps.json` にまとめる命令（`run.py index`）を足すものだった。ポータルがビルドのたびに `app.toml` を直接読むので、まとめたファイルは要らない。写しが無ければ、作り直し忘れも起きない。

契約テストの結果を JSON に残すこともしない。`mise run check` は、`server` の実装が `level` に届かなければ落ちる。全部の `server` の実装が `check` に入っていることは、[test_ci_plan.py](../../../.github/scripts/test_ci_plan.py) が確かめる。

## サムネイルを CI で撮らない

`mise run portal:thumbs` が各実装を起動し、トップを 1280×800・倍率 0.5 で撮って、640×400 の PNG を書く。画像はコミットする（今は 3 枚、7〜32 KB）。

CI で撮らない理由は次のとおり。

- ブラウザ（Playwright の Chromium）の導入が、毎回の検査の時間と、落ちる原因を増やす。
- 撮った画像をリポジトリに戻すには、CI に書き込みの権限（`contents: write`）が要る。
- 描画はフォントなどの環境で変わりうるので、中身が同じでも差分が出る恐れがある（未測定）。

代わりに、画面を変えても画像は古いままになる。これを機械で見つける仕組みは無い。画面を変えたセッションで撮り直す。

## 変わったファイルから検査を決める

[ci_plan.py](../../../.github/scripts/ci_plan.py) は、差分のパスの一覧から `mise` のタスクの一覧を返す純関数を持つ。`mise run ci:plan`（比べる相手は省略すると `main`）で使う。

考え方は「迷ったら全部」。規則に書いたパスだけを絞り、知らないパスが 1 つでもあれば `check` を返す。新しい実装のフォルダは、規則を足すまで「全部」になる。

| 変わったもの | 回すもの |
| --- | --- |
| `spec/`、`mise.toml`、ロックファイル、`.github/`、`.claude/hooks/`、規則に無いもの | `check`（全部） |
| 1 つの実装のフォルダ | その実装の試験と `spec:check`。`app.toml` なら `portal:check` も |
| `content/glossary/` | `spec:check`・`portal:check`・`glossary:test`・`cards:check`・`cards:test` |
| `content/chapters/`、ポータル | `portal:check`・`glossary:test` |
| `doc/`、`log/` などの文書 | `md:lint` |

`*.md` が変われば、上に加えて `md:lint` を回す。

絞る規則の危険は、依存を書き忘れて検査が抜けること。試験は次を確かめる。

- 規則に出るタスクと、`check` のタスクが一致する（`check` にタスクを足して規則を忘れると落ちる）
- `check` の素のコマンドは、入力が変われば全部になる
- `server` の実装は、すべて `check` に `wiki:test` がある

パスと検査の対応そのもの（例: ポータルが `content/chapters/` を読む）は、人が書いた規則で、試験では証明できない。

### CI では絞らない

main への push では、今も `mise run check` を全部回す。理由は次のとおり。

- 手元の全部の検査は 72〜146 秒（2026-12-23、`mise run check` を 2 回）。そのうち `portal:check` が 62〜131 秒で、用語・章・ポータルの変更はどうせこれを回す。
- 公開リポジトリの標準のランナーは無料（[Billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)）。
- PR を使わないので、絞って抜けた検査は、次に全部を回すまで main に残る。
- 差分を CI で取るには、履歴の取得と、比べる相手（push の前のコミット）の扱いが要る。

## 言語ごとのツールチェーンに備える

実装は 20 以上に増え、Go・Rust・PHP・Ruby・Elixir・.NET・JVM などが要る。今の CI は 1 つのジョブで、`timeout-minutes: 20`。

所要は「共通の検査 + 実装ごとの（道具の導入 + 依存の取得 + ビルド + 試験）の和」で増える。仮に 1 実装 1 分なら、20 実装で今より 20 分増え、時間切れを超える。言語ごとの実際の時間は【未確認】で、各章の最初のセッションで測る。今の実装の契約テストは、手元で 1 実装 1〜3 秒。

失敗の切り分けは、今はログの行頭のタスク名（`[wiki:test]` など）で足りる。実装が増えると、1 つの失敗で残りの結果が見えず、道具の導入の失敗と試験の失敗が同じジョブに混じる。

### ジョブを分ける設計（まだ入れない）

| ジョブ | 中身 |
| --- | --- |
| `plan` | `ci_plan.py` を広げ、回す実装のフォルダの一覧を JSON で出す |
| `base` | 実装に依らない検査（文書、契約、ポータル、道具の試験） |
| `wiki` | 実装ごとの matrix。そのフォルダの単体試験と `wiki:test` |

- matrix の値は `kind = "server"` の実装のフォルダ。`strategy.fail-fast: false` で、ほかの実装の結果も出す。
- 道具は `jdx/mise-action` の `install_args` で、その実装に要るものだけを入れる。
- キャッシュは 2 段。道具は mise-action が既定で保存する（入力 `cache` の既定は `true`）。言語の依存とビルドは、ロックファイルのハッシュを鍵にして `actions/cache` に保存する。
- 時間切れはジョブごとに付ける（書かないと 360 分）。値は測ってから決める。
- 手元の `mise run check` と CI のジョブがずれないように、`check` の全タスクがどれかのジョブに入ることを試験で確かめる。

上限は次のとおり。matrix は 1 回の実行で 256 ジョブまで、Free プランの同時実行は 20 ジョブまで（[Actions limits](https://docs.github.com/en/actions/reference/limits)）。キャッシュは既定でリポジトリあたり 10 GB で、7 日を超えて使われないものは消え、上限に達すると古く使われた順に消える（[Dependency caching](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching)）。

### 今 matrix を入れない

| 得 | 損 |
| --- | --- |
| 失敗が実装ごとに分かれる。実装ごとの時間が見える | ジョブごとに checkout と道具の導入が重なる |
| 実装の検査が並列になる | 時間の大半はポータルで、実装 2 つの並列化では縮まない |
| | `plan` と `fromJSON` の YAML が増え、手元で試せない。CI と `check` がずれうる |

入れる目安は、Python と Node 以外の道具が要る最初の実装を足すとき、または CI が 10 分（時間切れの半分）を超えたとき。workflow の仕上げは[第 17 章のプラン](../../../doc/plan/chapters/17-testing-cicd.md)が受け持つ。

## CI の権限と版の固定

### 権限

[ci.yml](../../../.github/workflows/ci.yml) は `permissions: contents: read` だけを与える。GitHub の文書には "If you specify the access for any of these permissions, all of those that are not specified are set to `none`." とある（[Workflow syntax の permissions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions)）。`actions/checkout` には `persist-credentials: false` を付け、トークンを git の設定に残さない。

### アクションの版

タグは付け替えられる。文書は、ロックファイルを使えないリポジトリに "Pin actions to a full-length commit SHA" を勧める。悪意のある差し替えには "a SHA-1 collision" が要る、というのが理由（[Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)）。

| アクション | タグ | コミットの SHA |
| --- | --- | --- |
| `actions/checkout` | `v7.0.1` | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `jdx/mise-action` | `v5.6.2` | `409a78585f16b1cb5a75497118d8054c35839b01` |

SHA は GitHub の API（`https://api.github.com/repos/<owner>/<repo>/git/matching-refs/tags/<tag>`）で 2026-12-23 に確かめた。上げるときも同じ API で調べ、SHA とコメントのタグを一緒に直す。自動では上がらないので、依存の更新の道具（第 17 章）を入れるまでは手で見る。

残ること。

- SHA が固定するのはアクションのコードだけ。`mise-action` が入れる mise 本体は、`version` を書いていないので固定していない（[action.yml](https://github.com/jdx/mise-action/blob/409a78585f16b1cb5a75497118d8054c35839b01/action.yml)）。
- 同じ文書は、今はワークフローの依存のロックファイル（[Workflow dependency lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles)）を一番強い守りとし、SHA の固定に代わるとしている。`gh` の拡張が要るので、ここでは使っていない。

## 出典

確認日はすべて 2026-12-23。本文のリンクの GitHub の文書と、`jdx/mise-action` の `action.yml`。
