# 第 13 章 セキュリティ — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（`wiki-stdlib`、`spec/wiki/run.py`、Hurl、Playwright）、第 2・3 章（用語とカードの置き場）。13.7 だけは第 7〜12 章の実装が 3 個以上あること
- 見積もり: 節 7 個、セッション 7 回

## 1. ねらい

- OWASP Top 10:2025 の 10 分類を、用語集 Wiki のどこに当てはまるかで説明できる。
- XSS・SQL インジェクション・CSRF・IDOR・パストラバーサル・SSRF・安全でないデシリアライズを、自作アプリで「突けた → 直した → 突けない」を機械で確かめて説明できる。
- CSP とセキュリティヘッダ、Cookie の属性、CORS、レート制限、パスワードの保存、秘密情報、ログを、多層の守りとして組み合わせられる。
- lockfile・依存の監査・SBOM・署名と来歴で、サプライチェーンのどこを守っているかが分かる。
- CVE・CVSS・CWE・KEV・EPSS を読み、勧告を一次情報で追える。重大な CVE 12 件の根本原因と教訓を、自作アプリの欠陥と対応づけて言える。
- STRIDE で小さな脅威モデルを作り、フレームワークの既定の守りの差を表で比べられる。

## 2. 範囲

- やること: 脅威モデリング（STRIDE）、わざと弱い用語集 Wiki `src/Python/wiki-broken/` と攻撃・修正の差分、守り（ヘッダ・Cookie・CORS・レート制限・パスワード・秘密・ログ）、サプライチェーンの道具、CVE の読み方と事例 12 件、フレームワークの既定の守りの比較表。
- やらないこと: ログイン・セッション・OIDC・パスキーの実装（第 14 章。ここは攻撃と守りの一般論まで）、プロンプトインジェクションなど LLM のセキュリティ（第 23 章へリンクだけ）、TLS の証明書の運用と HSTS をプロキシで付ける設定（第 18 章）、CI への監査の組み込み（第 17 章に依頼）、情報処理安全確保支援士のシラバスとの対応づけ（README 6.2。用語の frontmatter に `exam_hint` を置く余地を残すだけ）。
- **守る側の学習の線引き（全セッションが従う）**:
  1. 攻撃を当てる相手は、手元で動かす自作の `wiki-broken` と、同じ章で作る補助のサーバ（どちらも `127.0.0.1` で待つ）だけ。外部のホスト・他人のサービス・公開の CTF にも当てない。
  2. `wiki-broken` は `HOST` が loopback 以外なら起動を拒む。SSRF の演習の取得先も、名前を解決した結果が loopback のときだけ通す「演習の柵」を入れる（柵は欠陥の外側に置き、修正の差分には含めない）。
  3. CVE の事例は、仕組み・根本原因・修正・教訓を説明する。**実在の製品を狙う攻撃コード（PoC）は書かない・取ってこない・動かさない。** 手を動かすのは「同じ種類の欠陥を自作アプリに作り、突いて、直す」形だけ。
  4. デシリアライズの演習の悪性の入力は、一時ディレクトリに目印のファイルを 1 個作るだけにする。シェルを開く・外へ通信する入力は作らない。
  5. `wiki-broken` はデプロイしない。ポータルにはカードと解説だけを載せ、アプリそのものは公開しない。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 13.1 地図と脅威モデル | `content/chapters/13-security/{index,owasp-top10,threat-model}.md`（DFD は Mermaid） | OWASP Top 10:2025、STRIDE、信頼の境界、CWE Top 25 | OWASP Top 10:2025、CWE Top 25 2025 |
| 13.2 壊して直す 1: 注入と CSRF | `src/Python/wiki-broken/`（`wiki-stdlib` の写し＋欠陥 V01〜V04）、`lab.py`、`attacks/`、`fixes/` | SQLi、蓄積型と反射型の XSS、CSRF、CSP | Python 標準、Hurl 8.1.0、Playwright 1.65.3（第 0 章の版） |
| 13.3 壊して直す 2: アクセス制御と境界 | 欠陥 V05〜V10、補助サーバ `lab/internal_server.py` | 一括代入、内部ヘッダの信用、IDOR、パストラバーサル、SSRF、安全でないデシリアライズ | Python 標準（`pickle`・`urllib`・`ipaddress`） |
| 13.4 壊して直す 3: 設定と運用 | 欠陥 V11〜V15、`lab/passwords.py` | エラーの露出、セキュリティヘッダ、Cookie、CORS、レート制限、秘密、ログ、パスワードの保存 | `hashlib.scrypt`（標準）、argon2-cffi（uv で固定）、gitleaks 8.30.1 |
| 13.5 サプライチェーン | `src/Python/wiki-broken/supply-chain/`（古い版を固定した lockfile の標本）、`content/chapters/13-security/supply-chain.md` | lockfile、監査、SBOM、署名と来歴、xz の教訓 | osv-scanner 2.7.1、syft 1.57.2、cosign 3.1.6、pip-audit 2.10.1、cargo-audit 0.23.0、`pnpm audit` |
| 13.6 CVE の読み方と事例 | `content/chapters/13-security/{reading-advisories,cves}.md`、`cves.yaml`（下の表の機械可読版）、`tools/check_cves.py` | CVE・CVSS（v3.1 と v4.0）・CWE・KEV・EPSS、NVD と CNA の値の違い | NVD API 2.0、CISA KEV（catalogVersion 2026.12.08）、EPSS API |
| 13.7 既定の守りの比較 | `src/Python/wiki-broken/probe/security.hurl`、`probe.py`、`content/chapters/13-security/defaults.{json,md}` | フレームワークの自動エスケープ・CSRF・ヘッダ・Cookie の既定 | 第 7〜12 章の各実装の版 |

### 3.1 `wiki-broken` の作り方（13.2〜13.4）

- 第 0 章の `src/Python/wiki-stdlib/` を写し、欠陥を 1 個ずつ入れる。欠陥の行には `# VULN-Vnn` の注釈を付ける。依存は標準ライブラリだけ（13.4 の argon2 は `lab/passwords.py` だけが使う）。
- `attacks/Vnn-<slug>.hurl` は**安全なときの振る舞い**を表明する（例: `q=' OR 1=1 --` で 0 件、`body` が `&lt;script&gt;` で出る）。弱い版では落ち、直した版では通る。
- `fixes/Vnn-<slug>.patch` は `wiki-broken` から直した版への `git diff`。解説はこの差分を主役にする。
- `lab.py check` は欠陥ごとに「① 弱い版で `attacks/Vnn` が**落ちる**」「② 一時ディレクトリに写して `fixes/Vnn` を当て、同じ Hurl が**通る**」を確かめ、最後に全部の修正を当てた版で `spec/wiki/run.py test` が L2 を出すことを確かめる。起動と停止は `spec/wiki/run.py` の関数を import して使う（12 の依頼）。
- XSS は文字列だけでなく、Playwright で実行されたかを見る（`window.__xss` が立つか）。V02 の修正は「エスケープ」と「CSP」を別の差分にし、片方だけでも止まることと、両方を持つ理由を書く。
- `app.toml` は `state = "wip"`、`kind = "lab"` とし、`wiki:all` と契約の達成表から外す（12 の依頼）。

| 欠陥 | 中身（弱い版） | OWASP 2025・CWE | 対応する事例（13.6） |
| --- | --- | --- | --- |
| V01 | 検索の SQL を f-string で組む | A05・CWE-89 | Django CVE-2022-34265（補欠） |
| V02 | `body` をエスケープせずに出す（蓄積型 XSS） | A05・CWE-79 | — |
| V03 | 検索語を見出しにそのまま出す（反射型 XSS） | A05・CWE-79 | — |
| V04 | HTML のフォームに CSRF のトークンが無い、API が `text/plain` も受ける | A01・CWE-352 | — |
| V05 | `PUT` の JSON の鍵をそのまま列に書く（隠し列 `locked` を書き換えられる） | A06・CWE-915 | Spring4Shell、Livewire |
| V06 | `/admin/*` の前段の検査が、内部用ヘッダ `X-Lab-Internal: 1` で飛ばされる | A01・CWE-863 | Next.js CVE-2025-29927 |
| V07 | 演習用の「メモ」`/api/notes/{id}` が持ち主を見ない（利用者は `X-Lab-User` の仮の印。本物の認証は第 14 章） | A01・CWE-639 | — |
| V08 | `GET /export?name=` が `../` を通す | A01・CWE-22 | Rails CVE-2019-5418 |
| V09 | 仕様の URL の題を取りに行く機能が内部のアドレスを拒まない | A01・CWE-918 | — |
| V10 | `POST /api/import` が `pickle` を読む | A08・CWE-502 | React2Shell、Log4Shell |
| V11 | 既定で `DEBUG=1`、500 で例外と環境変数を出す | A10・A02・CWE-209 | Laravel Ignition、Struts |
| V12 | セキュリティヘッダが無い、Cookie に `HttpOnly`・`SameSite` が無い、CORS が `Origin` を反射して資格情報も許す | A02・CWE-942・CWE-1004 | — |
| V13 | 書き込みにレート制限が無い | A06・CWE-770 | HTTP/2 Rapid Reset |
| V14 | 秘密の鍵をソースに直書き（偽の値。gitleaks の許可リストは `wiki-broken/` だけ） | A04・CWE-798 | — |
| V15 | 利用者の入力を改行ごとログに書く、書き込みの監査ログが無い | A09・CWE-117・CWE-778 | Log4Shell |

### 3.2 守りの到達点（13.4 の修正後に表明する値）

- ヘッダ: `Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: same-origin`、`Cross-Origin-Opener-Policy: same-origin`。HSTS は TLS が要るので第 18 章に回し、解説だけ書く。
- Cookie: `HttpOnly; SameSite=Lax; Path=/`（`Secure` は TLS の下でだけ付ける、と解説）。CORS は既定で付けず、許すなら固定の許可リスト。
- レート制限: `POST`・`PUT`・`DELETE` を送り元ごとに 1 分 30 回（トークンバケット）、超えたら 429 と `Retry-After`。
- パスワード: OWASP の推奨（Argon2id、m=19 MiB・t=2・p=1 以上。bcrypt は作業係数 10 以上と 72 バイトの上限）を `lab/passwords.py` で MD5・SHA-256・scrypt と並べ、手元の小さな単語表で MD5 だけが一瞬で割れることを見せる。
- ログ: JSON Lines で 1 行 1 件、利用者の値は JSON の文字列として書く（改行で偽の行を作れない）。

### 3.3 サプライチェーン（13.5）

- 標本: `supply-chain/fixtures/` に、既知の脆弱性がある古い版を固定した `package-lock.json`・`uv.lock`（または `requirements.txt`）・`Cargo.lock` を置く。**インストールも実行もしない。** 走査の入力にするだけ。
- 手順: `osv-scanner scan source -r supply-chain/fixtures`（3 言語を 1 本で）、比較に `uv tool run pip-audit==2.10.1 -r …`、`pnpm audit`、`cargo audit -f …/Cargo.lock`。SBOM は `syft dir:src/Python/wiki-broken -o cyclonedx-json`。署名は `cosign generate-key-pair` → `sign-blob` → `verify-blob` を手元の鍵だけで回す（keyless と GitHub の来歴は第 14・17 章）。
- 解説: lockfile とハッシュの固定（`uv.lock`、`pnpm-lock.yaml` の `integrity`）、`npm audit signatures` の意味、SLSA の段階、xz（CVE-2024-3094）がなぜ lockfile でも防げないか。

## 4. 共通お題との関係

- L2 まで（L0〜L2）を、わざと弱くした版 `wiki-broken` として作る。修正をすべて当てた版は契約テストの L2 を通す。L3 以上は作らない。V07 の「利用者」は演習用の仮の印で、ログインの代わりではないと解説の冒頭に書く。
- 13.7 は各フレームワークの実装（第 7〜12 章）に `probe/security.hurl` を当てるだけで、実装は変えない。問題を見つけたら、その章への依頼として作業記録に残す。

## 5. ポータルへの載せ方

- カード 1「セキュリティ — 壊して直す」: 概要「用語集 Wiki に 15 個の欠陥をわざと入れ、攻撃と修正の差分で守りを学ぶ演習。手元だけで動かす」。サムネイルは V02 の修正前後（XSS が走った画面と CSP で止まった画面）を左右に並べたもの。
- カード 2「重大な CVE の事例 12 件」: 概要「Heartbleed から React2Shell まで、番号・深刻度・根本原因・教訓を一次情報で整理した年表」。サムネイルは年表の画面。
- 島の案: `cves.yaml` から作る年表（年・欠陥の種類・KEV の有無で絞り込む）と、`defaults.json` から作る実装 × 守りの表。作るのは第 1 章。

## 6. 用語の候補

`owasp-top-10`、`threat-modeling`（脅威モデリング）、`stride`、`trust-boundary`（信頼の境界）、`attack-surface`（攻撃面）、`defense-in-depth`（多層防御）、`sql-injection`、`xss`（既存）、`stored-xss`、`reflected-xss`、`csrf`（既存）、`content-security-policy`（既存）、`csp-nonce`、`security-headers`、`cookie-attributes`、`samesite`、`cors-misconfiguration`、`idor`、`mass-assignment`（一括代入）、`path-traversal`、`ssrf`、`insecure-deserialization`、`rate-limiting`、`password-hashing`、`argon2id`、`bcrypt`、`secret-management`（秘密情報の管理）、`log-injection`、`security-logging`、`software-supply-chain`、`lockfile`（第 0 章）、`dependency-audit`、`sbom`、`cyclonedx`、`slsa`、`sigstore`、`cve`、`cvss`、`cwe`、`kev`、`epss`、`nvd`、`security-advisory`（勧告）

関係の例:

- `stored-xss` 上位 `xss`
- `csp-nonce` 上位 `content-security-policy`
- `idor` 上位 `broken-access-control`（無ければ `owasp-top-10` 関連）
- `sbom` 関連 `cyclonedx`
- `cvss` 関連 `cve`、`epss` 代替 `cvss`（優先度づけの別の物差し）

## 7. Anki のカードの例

目標 60 枚（穴埋め 42、穴埋め選択 18）。うち CVE の事例が 12〜16 枚（1 件 1 枚＋数件で 2 枚目）。CVE のカードは「通称・欠陥の種類・教訓」を答えにし、番号・年・点数は本文に書くが答えにしない（README の「版や日付を答えにしない」に合わせる）。

`content/cards/13-security/cloze.yaml`:

```yaml
cards:
  - id: W13-Z-001
    importance: A
    topics: [content-security-policy]
    text: インラインの script を止めつつ特定のものだけ許すには、CSP の script-src に応答ごとに変わる [[nonce]] を書く。
  - id: W13-Z-002
    importance: A
    topics: [idor]
    text: URL の ID を変えるだけで他人のデータが読める欠陥を [[IDOR]] という。
  - id: W13-Z-003
    importance: A
    topics: [cve, insecure-deserialization]
    text: 2021 年 12 月の CVE-2021-44228 は、Log4j がログの文字列の中の JNDI の lookup を展開したことによる RCE で、通称を [[Log4Shell]] という。
    note: CVSS 10.0（NVD）。KEV 登録は 2021-12-10。教訓はログに書く値も信用しないこと。
```

`content/cards/13-security/select.yaml`:

```yaml
cards:
  - id: W13-S-001
    importance: A
    topics: [cve, idor]
    question: Next.js の CVE-2025-29927 で、ミドルウェアでの認可を飛ばすのに使われたのは[[]]である。
    choices: [内部用の要求ヘッダ, Cookie の SameSite, CSP の nonce, CORS の事前要求]
    answer: 1
    explanation: x-middleware-subrequest を外から付けるとミドルウェアが動かなかった。教訓は「認可をミドルウェアだけに置かない」。
  - id: W13-S-002
    importance: B
    topics: [kev]
    question: 実際に悪用が確認された脆弱性を CISA がまとめた一覧は[[]]である。
    choices: [KEV, EPSS, CWE, NVD]
    answer: 1
    explanation: EPSS は悪用の確率の予測、CWE は弱点の分類、NVD は CVE に点数などを付けるデータベース。
```

## 8. 小演習の案

1. V01 の修正を、プレースホルダではなく「`'` を二重にする」自作のエスケープで書き、`attacks/V01` のどの入力で破れるかを探してから、プレースホルダに戻す。
2. V02 の CSP を `'unsafe-inline'` に緩めると Playwright の検査が落ちることを確かめ、nonce 方式に書き換えて通す。
3. V09 の修正（loopback・プライベート・リンクローカルの拒否）を、`http://127.1/`、`http://[::ffff:127.0.0.1]/`、30x の転送先で破れないか試し、`ipaddress` で名前解決の**後**に判定する形に直す。
4. V13 のレート制限を、送り元ごとから「送り元 × 経路ごと」に変え、`GET` は制限しないことを Hurl で表明する。
5. `cves.yaml` に補欠の Vite CVE-2025-31125 を足し、`check_cves.py` で NVD・KEV の値と照合して通す。NVD と CNA で点数が違う理由を 3 行で書く。

## 9. 前提と環境

- 使うもの: Python 標準と uv（第 0 章）、Hurl・Playwright（第 0 章）、mise で `osv-scanner`・`syft`・`cosign`・`gitleaks`（どれも mise の registry に aqua の版がある。2026-12-09 に `mise registry` で確認）、`uv tool run` で pip-audit、`cargo-audit` は `mise use cargo:cargo-audit`（ビルドが要る。`CARGO_BUILD_JOBS=2`）。ZAP・Burp は使わない（ZAP は Java が要る。攻撃は Hurl と小さな Python で足りる）。
- 外部への読み取り: NVD API・CISA KEV の JSON・EPSS API・osv.dev（osv-scanner と pip-audit の問い合わせ先）・npm registry（`pnpm audit`）。送るのは公開の CVE 番号とパッケージ名と版だけ。NVD は鍵なしだと 30 秒に 5 件の制限があるので、`check_cves.py` は 7 秒おきに取り、結果を `content/chapters/13-security/.cache/` に保存して再利用する（コミットしない）。
- RAM 7 GB: 同時に動かすのは `wiki-broken` と補助サーバと Chromium 1 タブだけ。`cargo-audit` のビルドは他の作業と重ねない。
- エージェントができること: 上の導入、`wiki-broken` と演習の作成、手元での攻撃と検査、走査、コミット。
- ユーザーが行うこと: 無し（sudo もクラウドも要らない）。Playwright の OS 依存ライブラリが足りないときの `sudo uv run playwright install-deps chromium` だけ（第 0 章と同じ）。公開の CTF や外部の診断サービスを使いたくなったら、ユーザーが自分で判断する（エージェントは当てない）。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `security-map-threat-model` | 13.1 | 第 0 章の契約が固まれば単独で可。6 と並行できる |
| 2 | `security-broken-injection` | 13.2 | 第 0 章の `wiki-stdlib` が L2 を通したあと |
| 3 | `security-broken-access` | 13.3 | 2 のあと（`lab.py` を共有） |
| 4 | `security-broken-ops` | 13.4 | 2 のあと。3 と並行できる（欠陥の番号と `fixes/` の衝突は別ファイルなので起きにくい） |
| 5 | `security-supply-chain` | 13.5 | 2 のあと（`wiki-broken/` の下に置くため）。3・4 と並行できる |
| 6 | `security-cve-cases` | 13.6 | いつでも。最初に始めてよい |
| 7 | `security-framework-defaults` | 13.7 | 第 7〜12 章の実装が 3 個以上できてから。実装が増えたら再実行 |

### 10.1 事例研究で扱う CVE（13.6）

値は 2026-12-09 に NVD API 2.0 と CISA KEV（catalogVersion 2026.12.08）で確かめた。CVSS は v3.1 の基本値（NVD の値。NVD に無いものは CNA の値と明記）。

| # | CVE | 通称・製品 | CVSS | CWE | KEV 追加日 | 根本原因 → 修正 | 教訓 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | CVE-2014-0160 | Heartbleed（OpenSSL 1.0.1〜1.0.1f） | 7.5 | CWE-125 | 2022-05-04 | Heartbeat の長さを信じて範囲外を読む → 1.0.1g | 長さは相手の申告を信じない。直したあとも鍵と証明書を入れ替える |
| 2 | CVE-2014-6271 | Shellshock（Bash 4.3 まで） | 9.8 | CWE-78 | 2022-01-28 | 環境変数の関数定義の後ろを実行。CGI がヘッダを環境変数に渡す | 入力をシェルに渡さない。古い仕組み（CGI）の暗黙の経路 |
| 3 | CVE-2017-5638 | Apache Struts 2 の Jakarta マルチパート | 9.8 | CWE-755 | 2021-11-03 | `Content-Type` の誤りの処理で OGNL を評価 → 2.3.32・2.5.10.1 | 例外の処理も攻撃面。大規模な漏洩につながった（Equifax との関係は【未確認】、GAO の報告で確かめる） |
| 4 | CVE-2019-5418 | Rails Action View のファイル内容の露出 | 7.5 | CWE-22 | 2025-07-07 | 細工した `Accept` で任意のファイルを描画 → 5.2.2.1 など | ヘッダもパスの材料になる。古い CVE が数年後に KEV に入る |
| 5 | CVE-2021-3129 | Laravel の Ignition（デバッグ画面） | 9.8 | NVD-CWE-noinfo | 2023-09-18 | デバッグ用の機能が `file_put_contents` を外から動かせた → Ignition 2.5.2 | 本番でデバッグを切る。開発用の道具も依存 |
| 6 | CVE-2021-44228 | Log4Shell（Log4j 2） | 10.0 | CWE-502・917・20・400 | 2021-12-10 | ログの文字列の JNDI lookup を展開 → 段階的な修正（2.15.0 は不十分。詳細の版は Apache の勧告で確かめる） | ログもデータの出口。推移的な依存を SBOM で探せること |
| 7 | CVE-2022-22965 | Spring4Shell（Spring MVC・WebFlux、JDK 9 以上） | 9.8 | CWE-94 | 2022-04-04 | データバインディングがクラスローダの属性まで届いた | 一括代入は許可リストで受ける（V05） |
| 8 | CVE-2023-44487 | HTTP/2 Rapid Reset | 7.5 | CWE-400 | 2023-10-10 | ストリームの作成と取り消しを高速に繰り返す → 各サーバがリセットの数に上限 | プロトコルの仕様の水準の DoS。上限とレート制限（V13）。手を動かす演習はしない |
| 9 | CVE-2024-3094 | xz・liblzma のバックドア（5.6.0 から） | 10.0 | CWE-506 | 未登録 | 配布の tarball にだけ悪性の構築手順。保守者の乗っ取り | lockfile では防げない。来歴と再現可能な構築、保守の持続性 |
| 10 | CVE-2025-29927 | Next.js ミドルウェアでの認可の迂回 | 9.1（CNA: GitHub） | CWE-285・863 | 未登録 | 内部用の `x-middleware-subrequest` を外から付けられた → 12.3.5・13.5.9・14.2.25・15.2.3 | 認可をミドルウェアだけに置かない。内部用ヘッダは境界で消す（V06） |
| 11 | CVE-2025-55182 | React2Shell（React Server Components 19.0.0〜19.2.0） | 10.0（CNA） | CWE-502 | 2025-12-05 | Server Function の要求を安全でない形でデシリアライズ。認証前の RCE | 公開から 2 日で KEV。フレームワークの「見えない API」も攻撃面（V10） |
| 12 | CVE-2025-54068 | Laravel Livewire v3（3.6.3 まで） | 9.8（CNA の v4.0 は 9.2） | CWE-94 | 2026-03-20 | コンポーネントの属性の更新の hydrate で、認証なしにコマンド実行 | 状態を客から受け取って戻す仕組みは、型と許可リストで検証する（V05・V10） |

- 補欠: CVE-2025-31125（Vite の dev サーバ、`--host` で公開したときにファイルが読める。NVD 7.5 と CNA 5.3 で値が違う。KEV 2026-01-22）、CVE-2022-34265（Django の `Trunc()`・`Extract()` の SQLi、9.8、CWE-89、KEV 未登録）。
- 2026 年に公開された Web の重大な事例（KEV には WordPress Core・PHP・SharePoint・GitLab の 2026 年の項目がある）は、詳細を勧告で確かめてから 1 件足すかを 13.6 で決める【未確認】。
- 各事例の解説の型: 何が起きたか（3 行）→ 根本原因（CWE）→ 誰が影響を受けたか（版の範囲）→ 修正と回避策 → 時系列（公開日・KEV 追加日）→ 教訓 → 自作アプリの欠陥 Vnn との対応。出典は NVD・CVE.org・ベンダーの勧告・KEV を最低 2 つ。
- 13.6 の「読み方」の節で扱うこと: CVE の採番と CNA、CVSS v3.1 と v4.0 のベクトル文字列の読み方、NVD と CNA の値の違い（Vite の例）、CWE の階層と Top 25、KEV（悪用の事実）と EPSS（30 日以内の悪用の確率。2026-12-08 の値で Log4Shell 0.99999、Vite 0.749）の使い分け、GitHub の勧告（GHSA）・OSV の ID、勧告の追い方（ベンダーの RSS、`gh api` で GHSA、KEV の JSON の差分）。

## 11. 完了の定義

- 13.1: `owasp-top10.md` が 2025 版の 10 分類すべてを `wiki-broken` の欠陥か「対象外の理由」に対応づける（`check_cves.py --owasp` が 10 行を数える）。`threat-model.md` に STRIDE の 6 文字すべての行がある。
- 13.2〜13.4: `uv run src/Python/wiki-broken/lab.py check` が終了コード 0（担当の Vnn すべてで「弱い版で落ち、修正後に通る」）。全修正を当てた版で `spec/wiki/run.py test` が L2。`HOST=0.0.0.0` での起動が終了コード 1 で拒まれる。終了後に待ち受けが残らない（`ss -ltn`）。
- 13.4: `gitleaks dir src/Python/wiki-broken` が V14 の偽の鍵だけを見つけ、リポジトリの他の場所では 0 件。
- 13.5: `osv-scanner` が標本の 3 つの lockfile のそれぞれで 1 件以上を報告し（終了コード 1 を期待どおりとして記録）、`supply-chain/expected.txt` の ID がすべて含まれる。SBOM が CycloneDX の JSON として読め、`components` が 1 件以上。`cosign verify-blob` が通り、1 バイト変えると落ちる。
- 13.6: `uv run content/chapters/13-security/tools/check_cves.py` が `cves.yaml` の全件について、CVE 番号・CVSS・CWE・KEV の追加日を NVD と KEV の JSON に照合し、食い違い 0 件。各事例に出典の URL が 2 つ以上。
- 13.7: `defaults.json` に、その時点の全実装の行がある（`probe.py` が `apps.json` と突き合わせる）。
- 全節: ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。`mise run md:lint` の警告 0。カードの検証の ERROR が 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: (1) `spec/wiki/run.py` の起動・停止を import できる関数にしてほしい（`lab.py`・`probe.py` が使う）。または `run.py test <dir> --hurl <file>` の追加。(2) `app.toml` に `kind = "lab"` を認め、`wiki:all`・達成表・`ci_plan.py` の全実装の対象から外す。(3) gitleaks を `check` に入れるなら `src/Python/wiki-broken/` を許可リストに。
- 第 1 章へ: 5 の 2 枚のカードと 2 つの島。`kind = "lab"` の実装は「演習」の札を付けて別の列に出す。
- 第 2 章へ: 6 の用語の追加。`broken-access-control` などの OWASP の分類を用語にするか（`owasp-top-10` の下位）を決めてほしい。
- 第 4 章から: Cookie の属性と CORS の仕組みの解説を受け取り、こちらは誤設定と攻撃の側だけを書く（`wiki-handmade` は壊さず、`wiki-broken` に寄せる）。
- 第 5・6 章から: RSC の解説（CVE-2025-55182 の 05 からのリンク先は 13.6 の #11）、プレースホルダの説明（V01 からリンク）。
- 第 7〜12 章から: CSRF の扱いの表（第 7 章）、FastAPI の自作の CSRF の点検（第 8 章。13.7 で `probe` と目視で行い、結果を返す）。各章は `probe/security.hurl` で落ちた項目を直すか、理由を README に書く。
- 第 14 章へ: パスワードの保存（3.2）の結論と、セッション固定・Cookie の属性の検査を、実際のログインで実装してほしい。V07 の仮の印は第 14 章の版で置き換えない（演習を単純に保つ）。
- 第 17 章へ: CI に `osv-scanner`（lockfile のある実装だけ）と `gitleaks` を足す案、`lab.py check` を手動起動の job にする案。来歴（`gh attestation`）の演習。
- 第 18 章へ: HSTS と TLS の下での `Secure` の Cookie を、リバースプロキシの設定で示してほしい。
- 第 23 章へ: 「LLM のセキュリティ」へのリンクを 13.1 の地図に置く。OWASP の LLM 向け Top 10 は第 23 章が持つ。

## 13. リスクと未決事項

- わざと弱いコードが、写し間違いで他の実装に混ざる危険。`VULN-` の注釈を `wiki-broken/` 以外で見つけたら落ちる検査を `lab.py check` に入れる。
- `fixes/*.patch` は `wiki-broken` を直すたびに当たらなくなる。`lab.py check` が当たらない patch を ERROR にするので、欠陥ごとにセッションの最後で作り直す。
- 13.7 の比較は「契約テストの範囲の既定」しか見られない（ログインやファイルのアップロードの既定は対象外）。表の題に範囲を書く。
- NVD の点数は後から変わることがある（再評価、CNA の値の追加）。`cves.yaml` に確認日を持たせ、`check_cves.py` の食い違いは「どちらに合わせたか」を記録して直す。
- ユーザーに聞くこと:
  1. 演習で使う「わざと弱い版」をリポジトリにコミットしてよいか（公開するなら、ポータルからは解説だけを見せ、アプリは公開しない想定）。
  2. CVE の事例は 12 件の表で足りるか。2026 年の事例（WordPress Core・PHP など）を 1〜2 件足したいか。
  3. 情報処理安全確保支援士との対応づけを、この章のカードで先に始めるか（`exam_hint` を付けるだけ）、6.2 の展開まで待つか。

## 14. 出典

確認日はすべて 2026-12-09。

- OWASP Top 10:2025（10 分類、SSRF の A01 への統合、A03 の新設、A10 の新設）: <https://top10.owasp.org/2025/>、原稿 <https://github.com/OWASP/Top10/tree/master/2025/docs/en>
- OWASP Password Storage Cheat Sheet（Argon2id m=19 MiB・t=2・p=1、bcrypt 10 以上・72 バイト）: <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- CWE Top 25 2025（MITRE の最新の版。2026 年の版は二次情報でしか見つからず【未確認】）: <https://cwe.mitre.org/top25/>
- CISA KEV の JSON（catalogVersion 2026.12.08、1,815 件）: <https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json>、案内 <https://www.cisa.gov/known-exploited-vulnerabilities-catalog>
- NVD API 2.0（10.1 の CVSS・CWE・公開日・版の範囲）: <https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2021-44228> の形で 14 件。人が読む版は <https://nvd.nist.gov/vuln/detail/CVE-2014-0160>、…/CVE-2014-6271、…/CVE-2017-5638、…/CVE-2019-5418、…/CVE-2021-3129、…/CVE-2021-44228、…/CVE-2022-22965、…/CVE-2023-44487、…/CVE-2024-3094、…/CVE-2025-29927、…/CVE-2025-55182、…/CVE-2025-54068、…/CVE-2025-31125、…/CVE-2022-34265
- EPSS API（2026-12-08 の値）: <https://api.first.org/data/v1/epss?cve=CVE-2021-44228>
- React の勧告（CVE-2025-55182。修正版の番号は 13.6 で確かめる【未確認】）: <https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components>
- CVE.org の採番と CNA: <https://www.cve.org/>。CVSS v4.0 の仕様: <https://www.first.org/cvss/v4-0/>（中身は 13.6 で読む）
- osv-scanner v2.7.1（2026-11-09）: <https://github.com/google/osv-scanner/releases>
- syft v1.57.2（2026-11-16）: <https://github.com/anchore/syft/releases>
- cosign v3.1.6（2026-11-25）: <https://github.com/sigstore/cosign/releases>
- gitleaks v8.30.1（2026-03-21）: <https://github.com/gitleaks/gitleaks/releases>
- pip-audit 2.10.1: <https://pypi.org/project/pip-audit/>。cargo-audit 0.23.0: <https://crates.io/crates/cargo-audit>
- ZAP 2.17.1（使わない判断の参考）: <https://github.com/zaproxy/zaproxy/releases>
- mise の registry の aqua の項目（osv-scanner・syft・cosign・gitleaks）: 手元の `mise registry`（mise 2026.10.13）
- Hurl 8.1.0・Playwright 1.65.3 は第 0 章のプランの確認に従う
