# 第 14 章 認証・認可と OIDC フェデレーション — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・Hurl）、第 7 章（`wiki-sveltekit`）、第 8 章（`wiki-django`）、第 2・3 章（用語とカード）、第 4 章（Cookie・TLS の基礎）
- 見積もり: 節 7 個、セッション 8 回

## 1. ねらい

- セッション（サーバが状態を持つ）と JWT（自己完結のトークン）の違いと、どちらをどこで使うかを、同じ Wiki のコードで言える。
- OAuth 2.1 の認可コード＋PKCE と OIDC の ID トークンを、Discovery・JWKS・`state`・`nonce`・ログアウトまで、ライブラリに隠さずに 1 往復追える。
- パスワード、TOTP、パスキー（WebAuthn）の仕組みと、フィッシングに強い理由の差が分かる。
- 認証（だれか）と認可（何をしてよいか）を分け、RBAC と ABAC を同じ用語の編集権限で書き分けられる。
- OIDC フェデレーションの 2 つの意味（ID の連携と OpenID Federation、ワークロード ID の連携）を区別し、GitHub Actions の OIDC トークンを claim まで検証できる。

## 2. 範囲

- やること: 手元の IdP（Dex を主、Keycloak を副）、L3 の契約と契約テスト、代表 2 実装（Django と SvelteKit）の L3、OpenID Federation の信頼の連鎖の小さな実験、GitHub Actions の OIDC トークンの検証器と手順書。
- やらないこと: 攻撃と守りの一般論（第 13 章。この章は「なぜこの検査が要るか」を 1 行で第 13 章へリンク）、SAML・LDAP の実装、IdP の自作、本番の鍵管理（HSM・KMS）、クラウド側の信頼の設定の実操作（ユーザーの手順書だけ）、GitHub Actions の一般論（第 17 章）、IaC からの OIDC 利用（第 20 章）。

## 3. 節立て

版は 2026-12-09 に確認（出典は 14 節）。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 14.1 基礎の実験 | `src/Python/auth-lab/`（`password.py`・`jwt_lab.py`・`totp.py` と `tests/`） | パスワードのハッシュ（Argon2id）、JWT の署名と検証（`alg` の固定、`exp`・`aud`・`iss`）、セッション Cookie の属性、TOTP の計算 | argon2-cffi 25.1.0、PyJWT 2.15.1、PyOTP 2.12.4 |
| 14.2 手元の IdP | `infra/idp/dex/{config.dev.yaml.tmpl,README.md}`、`infra/idp/keycloak/{realm-wiki.json,README.md}`、mise のタスク `idp:dex`・`idp:keycloak` | Discovery・JWKS・静的クライアント・グループの claim、IdP の比較（下の 3.1） | Dex v2.46.1（ソースからビルド、Go 1.27）、Keycloak 26.8.2（zip、OpenJDK 25） |
| 14.3 L3 の契約 | `spec/wiki/tests/l3_auth.hurl`、`openapi.yaml` の `securitySchemes`、`run.py test --level L3` | ログインの往復を HTTP だけで確かめる方法、401 と 403 の使い分け | Hurl 8.1.0（第 0 章と同じ） |
| 14.4 Django の L3 | `src/Python/wiki-django/` に L3 を足す（`WIKI_AUTH=oidc` のときだけ有効） | 全部入りのライブラリでの OIDC・TOTP・パスキー、Django の Group と権限で RBAC | django 6.1.4、django-allauth 65.23.1（`allauth.socialaccount.providers.openid_connect`、`allauth.mfa`）、fido2 2.3.0 |
| 14.5 SvelteKit の L3 | `src/TypeScript/wiki-sveltekit/` に L3 を足す | 認可コード＋PKCE を手で組む、`hooks.server.ts` でのセッション、Bearer の JWT を JWKS で検証、RP-Initiated Logout | @sveltejs/kit 3.5.2、openid-client 6.9.1、jose 6.3.1 |
| 14.6 ID の連携 | `infra/idp/dex/config.federated.yaml.tmpl`（Dex → Keycloak の上流連携）、`src/Python/oidfed-lab/`（信頼の連鎖の検証器） | 外部 IdP でのログイン、IdP を束ねるブローカー、OpenID Federation の Entity Statement と Trust Chain | Dex の `oidc` コネクタ、Keycloak の Identity Brokering、OpenID Federation 1.0（Final） |
| 14.7 ワークロード ID | `src/Python/gha-oidc-verify/`、`.github/workflows/oidc-claims.yml`（`workflow_dispatch` だけ）、`doc/runbook/workload-oidc.md` | 鍵を置かない認証、`sub` の形と immutable subject、`aud` の固定、信頼の条件の書き方 | GitHub Actions OIDC（issuer `https://token.actions.githubusercontent.com`、RS256） |

### 3.1 IdP の選定（決定）

RAM 7 GB・docker なしで動くことを条件に比べた。

| IdP | 形 | 手元で動くか | 採否 |
| --- | --- | --- | --- |
| Dex v2.46.1 | Go の単一バイナリ。SQLite か memory | 動く。公式のリリースにバイナリが無いので `git clone --depth 1 -b v2.46.1` → `go build -o bin/dex ./cmd/dex`（`go.mod` に `replace` があり `go install …@v2.46.1` は使えない） | **主**。静的なユーザーに `groups` を持てる。`DEX_SESSIONS_ENABLED=true` で `end_session_endpoint` と Back-Channel Logout が出る。パスワードグラントで試験用のトークンを取れる |
| Keycloak 26.8.2 | Java。zip を展開して `bin/kc.sh start-dev` | 動く（手元に OpenJDK 25.0.5.1 がある）。H2 のファイル DB | **副**。14.6 のブローカー、IdP 側の MFA とパスキーの見学。常駐させない |
| Authelia v4.39.28 | Go の単一バイナリ、SQLite | 動くが、Cookie のドメインに `localhost` を許さず、ピリオドのあるドメインと `https://` が要る（hosts の編集＝sudo か、自己署名の証明書） | 不採用。RP-Initiated Logout も未対応（issue #5057 が open） |
| ZITADEL v4.22.0 | Go のバイナリ | PostgreSQL が要る【未確認】。手元に PostgreSQL が無い | 不採用 |
| Authentik | Python と PostgreSQL | 公式の導入はコンテナが前提【未確認】 | 不採用 |

- Dex は `issuer: http://localhost:5556/dex`、アプリは `127.0.0.1:<port>` で待つ。Cookie はポートを区別しないので、ホスト名を変えて IdP とアプリの Cookie を分ける（解説の題材にする）。
- ビルドは `GOFLAGS=-p=4` で並列を絞る。`bin/dex` は `infra/idp/dex/bin/`（`.gitignore`）に置く。mise のタスク `idp:dex:build` にする。

## 4. 共通お題との関係

L3 を代表 2 実装で作る。L2 の契約テストはそのまま通し続ける（`WIKI_AUTH` が未設定なら L2 のまま）。

| 代表 | 理由 |
| --- | --- |
| Django（`wiki-django`、8103） | 第 8 章の提案どおり。組み込みの認証・Group・権限と django-allauth で、パスワード・TOTP・パスキー・OIDC が 1 つのライブラリで揃う。「全部入りは何を隠しているか」を見る側 |
| SvelteKit（`wiki-sveltekit`、3071） | 第 7 章の提案どおり。openid-client で認可コード＋PKCE・コールバック・セッション・JWKS の検証を自分で書く。「プロトコルを手で追う」側 |

### 4.1 L3 の契約（第 0 章の契約を、そのときの次の版に上げる案）

- 環境変数: `WIKI_AUTH=oidc`、`OIDC_ISSUER`、`OIDC_CLIENT_ID`、`OIDC_CLIENT_SECRET`、`WIKI_BASE_URL`（リダイレクト URI は `{WIKI_BASE_URL}/auth/callback`）。
- 役割は ID トークンの `groups` claim から決める: `wiki-editors` → `editor`（作成・更新）、`wiki-admins` → `admin`（加えて削除）、どちらも無い → `reader`（読むだけ）。読む（L1）はログイン不要のまま。
- URL: `GET /login?next=` → 302 で IdP の認可エンドポイントへ（`response_type=code`、`code_challenge_method=S256`、`state`、`nonce` が必須）。`GET /auth/callback` → 303 で `next` へ。`POST /logout`（CSRF あり）→ 303 で IdP の `end_session_endpoint` か `/`。`GET /api/me` → 200 `{"sub","name","roles":[…]}`、未ログインは 401。
- 未ログインの書き込み: HTML は 303 で `/login?next=…`、JSON は 401 と `WWW-Authenticate: Bearer`。役割が足りないときは 403（RFC 9457 の形）。
- JSON の書き込みは `Authorization: Bearer <IdP のアクセストークン>` を受け、JWKS で署名・`iss`・`aud`・`exp` を検証する。L3 では JSON の書き込みに Cookie のセッションを使わない（CSRF の守りを 415 と Bearer で保つ）。
- 画面の要素: ログイン中は `<footer>` に `<span id="user-name">` と `<form id="logout-form">`、未ログインは `<a id="login-link" href="/login">`。

### 4.2 契約テスト（`l3_auth.hurl`）

`run.py test <dir> --level L3` が、空きポートを決めてから `config.dev.yaml.tmpl` の `{{redirect_uri}}` を埋めた Dex を起動し（`/dex/.well-known/openid-configuration` を待つ）、実装に上の環境変数を渡して、L0〜L2 を `WIKI_AUTH` なしの起動で、L3 を別の起動で回す。

1. 未ログインで `GET /terms/new` → 303、`Location` が `/login` で始まる。`POST /api/terms` → 401。
2. `GET /login` → 302。`Location` の query に `code_challenge_method=S256`・`state`・`nonce` がある（`url` と `regex` のフィルタ）。
3. Dex のログイン画面の `form/@action` を `xpath` で取り、`login=editor@example.test&password=…` を POST → 303 の連鎖（`skipApprovalScreen: true`）→ `/auth/callback` → Cookie が付く。`GET /api/me` → `roles` に `editor`。
4. ログインしたまま、フォームの CSRF トークンを取って `POST /terms` → 303。削除 → 403。
5. `admin@example.test` で入り直して削除 → 303。`reader@example.test` で作成 → 403。
6. Dex のトークンエンドポイントにパスワードグラント（試験専用。OAuth 2.1 では廃止された方式だと解説に書く）でアクセストークンを取り、`POST /api/terms` → 201。`alg: none` に書き換えたトークン → 401。
7. `POST /logout` → 303。以後 `GET /api/me` → 401。

- 試験のユーザー 3 人（パスワードは bcrypt のハッシュを `config.dev.yaml.tmpl` に書く。平文は `spec/wiki/l3/README.md` に「試験専用」と明記）。
- 結果の `level` は `L3` になる。L3 を作らない実装は従来どおり `L2`。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| 認証・認可と OIDC | 認可コードと PKCE、ID トークン、パスキー、RBAC を、同じ用語集 Wiki のログインで手を動かして学ぶ章。 | ログインの往復のシーケンス図 |
| Wiki — Django（L3） | django-allauth で OIDC・TOTP・パスキーを揃え、Group で編集と削除の権限を分ける。 | ログイン後の編集画面（`editor` の表示つき） |
| Wiki — SvelteKit（L3） | openid-client で PKCE とコールバックを自分で書き、JWKS でトークンを検証する。 | `/api/me` の結果 |
| GitHub Actions の OIDC | 鍵を置かずにクラウドへ入る仕組みを、トークンの claim の検証まで読み解く。 | claim の表 |

- 島の案: JWT の分解ビューア（ヘッダ・ペイロード・署名の色分け。検証は鍵を貼った時だけ、トークンはブラウザの外に出さない）と、認可コード＋PKCE の段階を 1 つずつ進めるシーケンス図。第 1 章の島の仕組みに載せる。

## 6. 用語の候補

`authentication`（認証）、`authorization`（認可）、`session`（セッション）、`session-cookie`、`json-web-token`（JWT）、`jws`、`jwk`、`jwks`、`password-hashing`、`argon2`、`multi-factor-authentication`（多要素認証）、`totp`、`webauthn`、`passkey`（パスキー）、`relying-party`（RP）、`oauth-2-1`、`authorization-code-grant`、`pkce`、`access-token`、`refresh-token`、`openid-connect`（OIDC）、`id-token`、`identity-provider`（IdP）、`oidc-discovery`、`nonce`、`oauth-state`、`rp-initiated-logout`、`back-channel-logout`、`rbac`、`abac`、`identity-federation`（ID の連携）、`identity-broker`、`openid-federation`、`trust-chain`、`entity-statement`、`workload-identity-federation`、`github-actions-oidc`、`dex`、`keycloak`（計 39 語）。

関係の例: `pkce` broader `authorization-code-grant`／`id-token` broader `json-web-token`／`passkey` broader `webauthn`／`abac` alternative `rbac`／`workload-identity-federation` prerequisite `openid-connect`。

## 7. Anki のカードの例

目標 40 枚（穴埋め 26、穴埋め選択 14）。

```yaml
cards:
  - id: W14-Z-001
    text: 認可コードの横取りを防ぐため、クライアントが code_verifier のハッシュを先に送る仕組みを [[PKCE]] という。
  - id: W14-Z-002
    text: ID トークンのリプレイを防ぐため、認可リクエストに入れて ID トークンで照合する値を [[nonce]] という。
  - id: W14-Z-003
    text: GitHub Actions で OIDC トークンを要求するには、permissions に id-token の [[write]] が要る。
  - id: W14-S-001
    question: OIDC で IdP の署名鍵の公開鍵を配る JSON の名前は[[]]である。
    choices: ["JWKS", "JWE", "SAML", "PKCS"]
    answer: 1
  - id: W14-S-002
    question: OAuth 2.1 の草案で廃止されたグラントは[[]]である。
    choices: ["Implicit", "Authorization Code", "Client Credentials", "Refresh Token"]
    answer: 1
```

## 8. 小演習の案

1. SvelteKit の `/auth/callback` で `state` の照合を外し、`l3_auth.hurl` に「`state` を書き換えたコールバックは 400」の検査を足して落ちることを確かめ、戻す。
2. ABAC を足す: `editor` は自分が作った用語だけ更新できる（`terms.created_by` 列を足す）。`admin` は全部。Django は `has_perm(obj)`、SvelteKit は関数 1 つで書く。
3. Dex の `idTokens` の有効期限を 1 分にし、期限切れの Bearer が 401 になること、SvelteKit がリフレッシュトークンで更新することを確かめる。
4. `oidfed-lab` の中間機関（Intermediate）の署名鍵を差し替え、Trust Chain の検証がどの段で失敗するかを読む。
5. `gha-oidc-verify` に「`ref` が `refs/heads/main` 以外は拒否」と「`repository_id` の一致」の規則を足し、固定のトークンの試験を書く。

## 9. 前提と環境

- 要るもの: Go 1.27（mise。手元に版はあるがグローバルの既定が無いので `mise.toml` の `[tools]` に `go = "1.27"` を足す）、OpenJDK 25（手元にある。Keycloak だけ）、uv、pnpm、Hurl、Playwright の Chromium（パスキーの試験）。
- RAM: Dex は数十 MB で常駐してよい。Keycloak は `JAVA_OPTS_KC_HEAP="-Xms256m -Xmx768m"` で起動し、14.6 の作業中だけ動かす。Django か SvelteKit のどちらか 1 つと IdP 1 つまでを同時に動かす。
- パスキーの試験は Playwright の CDP の仮想認証器（`WebAuthn.addVirtualAuthenticator`）で行う。`localhost` を RP ID にし、django-allauth は `MFA_WEBAUTHN_ALLOW_INSECURE_ORIGIN = True`（開発時だけ。設定ファイルに理由を 1 行書く）。
- エージェントができること: Dex のビルドと起動、Keycloak の zip の取得と展開（`infra/idp/keycloak/dist/`、`.gitignore`）、設定とレルムの JSON、実装・試験・手順書の作成、手元のテスト、ワークフローの YAML を書くこと。
- ユーザーが行うこと: GitHub・Google の OAuth アプリの登録と、そのクライアント ID とシークレットを `.env.local`（コミットしない）に入れること（14.6 の外部 IdP の確認）。`oidc-claims.yml` の push と手動実行。AWS・GCP・Azure・Cloudflare 側の信頼の設定（`doc/runbook/workload-oidc.md` に沿って）。実機のパスキー（スマートフォン・セキュリティキー）での確認。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `auth-basics` | 14.1 | 他と並行できる |
| 2 | `auth-idp-local` | 14.2 | 1 と並行できる |
| 3 | `auth-l3-contract` | 14.3 | 2 の後。第 0 章の契約が確定していること |
| 4 | `auth-django` | 14.4 | 3 の後。第 8 章の `wiki-django` が L2 を通していること |
| 5 | `auth-sveltekit` | 14.5 | 3 の後。4 と並行できる（`run.py` が試験ごとに Dex を起動するので、並行するときは Dex のポートを環境変数 `DEX_PORT` で分ける） |
| 6 | `auth-federation` | 14.6 | 2 の後。4・5 と並行できるが Keycloak を動かすので単独が望ましい |
| 7 | `auth-workload-oidc` | 14.7 | いつでも |
| 8 | `auth-content` | 解説の仕上げ、用語、カード、ポータルのカード | 1〜7 の後 |

## 11. 完了の定義

- 14.1: `uv run pytest src/Python/auth-lab` が通る。`alg` を `none`・`HS256`（公開鍵を秘密に流用）に変えた JWT を拒む試験がある。
- 14.2: `mise run idp:dex` の後に `curl -fsS http://localhost:5556/dex/.well-known/openid-configuration` の `code_challenge_methods_supported` に `S256` がある。`mise run idp:keycloak` の後に `/realms/wiki/.well-known/openid-configuration` が 200。停止後に 5556・8180 で待つプロセスが残らない（`ss -ltn`）。
- 14.3: 第 0 章の基準実装（L2）が `--level L3` で `L2` のまま落ちずに報告される（L3 の失敗が L2 の結果を壊さない）。`redocly lint` が error 0。
- 14.4・14.5: `mise run wiki:test <dir> --level L3` が `L3` を出し、同じ実装が `WIKI_AUTH` なしで `L2` を出す。Django は加えて `uv run pytest`（TOTP は pyotp、パスキーは Playwright の仮想認証器で登録 → ログアウト → パスキーでログイン）が通る。
- 14.6: Dex → Keycloak の連携で、Keycloak のユーザーが Wiki にログインできることを Hurl（`infra/idp/dex/tests/federated.hurl`）で確かめる。`uv run pytest src/Python/oidfed-lab` が、正しい連鎖を受け、期限切れ・署名違い・`authority_hints` の切れた連鎖を拒む。
- 14.7: `uv run pytest src/Python/gha-oidc-verify` が、手元で作った鍵で署名した固定のトークン（GitHub の claim の形）に対し、`iss`・`aud`・`sub`・`exp` の不一致をそれぞれ拒む。`actionlint` が通る【`actionlint` を mise で入れるかは第 17 章と合わせる】。
- 共通: markdownlint、ポータルのビルド、カードの検証が第 0〜3 章の定義どおり通る。

## 12. 他章との分担と依頼

- 第 0 章へ: 契約に L3 を足すこと（4.1・4.2）。`run.py test` に `--level L3` と IdP の起動の手順を足してよいか。契約の版を、そのときの次の版に上げる扱い（1.1.0 は S014 で使い済み）。ポート 5556（Dex）と 8180（Keycloak）の予約。
- 第 7・8 章へ: `wiki-sveltekit` と `wiki-django` の L2 を、L3 を足しやすい形（書き込みの入口が 1 か所、`footer` が共通のテンプレート）にしておいてほしい。
- 第 13 章へ: 認証まわりの攻撃（セッション固定、トークンの漏えい、`alg` の混同、オープンリダイレクト）の一般論はそちら。この章からリンクする。`next` のオープンリダイレクトの「壊して直す」題材に L3 の実装を使ってよい。
- 第 17 章へ: `oidc-claims.yml` を GitHub Actions の解説の例に含めてよい。`actionlint` の導入。
- 第 20 章へ: Terraform/OpenTofu から OIDC で入る例は 14.7 の手順書の続きとして書いてほしい（信頼の条件の `sub` の形を共有する）。
- 第 2 章へ: 6 節の 39 語。`dex`・`keycloak` のような製品名を用語に入れるかの方針。

## 13. リスクと未決事項

- Dex のログイン画面の HTML の形（フォームの `action` と入力名）は版で変わりうる。Hurl の XPath は `infra/idp/dex/README.md` に版と一緒に記録し、Dex を上げたら L3 を回し直す。
- Dex のセッション（`DEX_SESSIONS_ENABLED`）は機能フラグ。挙動が変わったら RP-Initiated Logout の検査は「`end_session_endpoint` があれば使う」に弱める。
- OAuth 2.1 はまだ RFC ではない（draft-17）。解説は「草案の版」を明記し、RFC 9700（セキュリティ BCP）を根拠に併記する。
- OpenID Federation は 1.0 が Final だが、1.1 が承認されたとの記述がある【未確認】。14.6 は 1.0 の Final を正とする。
- ユーザーに聞くこと:
  1. 代表を Django と SvelteKit の 2 つにしてよいか（第 10 章の Go や第 9 章の axum を推す案もある）。
  2. 14.6 の外部 IdP の確認は GitHub だけでよいか（Google も足すか）。
  3. 14.7 のクラウド側の手順書は、どのクラウドを 1 つ目にするか（AWS・GCP・Azure・Cloudflare）。

## 14. 出典

すべて 2026-12-09 に確認。

- OAuth 2.1（draft-ietf-oauth-v2-1-17、2026-10-31、Internet-Draft、IESG の審査前）: <https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/>
- RFC 9700 OAuth 2.0 Security Best Current Practice: <https://www.rfc-editor.org/rfc/rfc9700>（記憶による。本文は未取得【未確認】）
- OpenID Federation 1.0 Final の承認（2026-02-17 の告知）: <https://openid.net/openid-federation-1-0-final-specification-approved/>、仕様 <https://openid.net/specs/openid-federation-1_0-final.html>
- OpenID Connect RP-Initiated Logout 1.0・Back-Channel Logout 1.0 の状態（Final と記憶）【未確認】: <https://openid.net/specs/openid-connect-rpinitiated-1_0.html>
- Web Authentication Level 3（W3C 勧告、2026-08-25）: <https://www.w3.org/TR/webauthn-3/>
- GitHub Actions の OIDC（issuer、claim、`id-token: write`、2026-07-15 以後の immutable subject）: <https://docs.github.com/en/actions/reference/security/oidc>、Discovery（JWKS `https://token.actions.githubusercontent.com/.well-known/jwks`、RS256）: <https://token.actions.githubusercontent.com/.well-known/openid-configuration>
- Dex v2.46.1（2026-10-21、リリースにバイナリなし）: <https://github.com/dexidp/dex/releases>、`go.mod` の `replace` と Go 1.27: <https://github.com/dexidp/dex/blob/v2.46.1/go.mod>、`end_session_endpoint` と機能フラグ: <https://github.com/dexidp/dex/blob/v2.46.1/server/discovery/discovery.go>、<https://github.com/dexidp/dex/blob/v2.46.1/config.yaml.dist>
- Keycloak 26.8.2（2026-11-05）: <https://github.com/keycloak/keycloak/releases>、zip での起動と OpenJDK 25: <https://www.keycloak.org/getting-started/getting-started-zip>、設定: <https://www.keycloak.org/server/configuration>
- Authelia v4.39.28（2026-09-17）: <https://github.com/authelia/authelia/releases>、OIDC の設定（`enforce_pkce`）: <https://www.authelia.com/configuration/identity-providers/openid-connect/provider/>、Cookie のドメインの規則: <https://github.com/authelia/authelia/blob/master/docs/content/configuration/session/introduction.md>、RP-Initiated Logout の issue: <https://github.com/authelia/authelia/issues/5057>
- ZITADEL v4.22.0（2026-12-09）: <https://github.com/zitadel/zitadel/releases>（DB の要件は未取得【未確認】）
- django-allauth の MFA（WebAuthn・パスキーの設定）: <https://docs.allauth.org/en/latest/mfa/configuration.html>
- PyPI（`https://pypi.org/pypi/<name>/json`）: django 6.1.4、django-allauth 65.23.1、fido2 2.3.0、PyJWT 2.15.1、PyOTP 2.12.4、argon2-cffi 25.1.0、playwright 1.65.3 — <https://pypi.org/>
- npm（`npm view <pkg> version`）: openid-client 6.9.1、jose 6.3.1、@sveltejs/kit 3.5.2 — <https://www.npmjs.com/>
