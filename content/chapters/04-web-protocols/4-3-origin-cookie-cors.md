---
chapter: 4
section: 3
name: オリジン・Cookie・CORS
state: wip
apps: [wiki-handmade]
terms: [origin, same-site, cors-preflight, samesite-attribute, httponly-attribute, secure-attribute, cookie-prefix]
---

# 4.3 オリジン・Cookie・CORS（下書き）

状態: 下書き（S015、2026-12-10。S018 が 2026-12-17 に Fetch・Cookie の原文を読み直した。記録は `doc/research/web-proto-source-check-2026-12-17.md`）。カードは `content/cards/04-web-protocols/` にある（第 4 章で 60 枚）。**ブラウザーでの観察は、まだ誰も行っていない**（7 章。結果の欄は【未確認】）。

## この節で学ぶこと

- URL を部品に分け、**オリジン**（スキーム・ホスト・ポート）と**サイト**（スキームと登録可能なドメイン）が違う単位であることを、同じ機械の `127.0.0.1` と `localhost`、ポート 8004 と 8005 で確かめる。
- 同一オリジンポリシーが制限するのは「別オリジンの応答を**読むこと**」で、送ることではない。CORS は、その読み取りを**サーバーがヘッダーで許す**仕組み。許すのは読み取りで、サーバーが要求を処理するかどうかは変わらない。
- 単純リクエストとプリフライト（`OPTIONS`）の違いを、自作のミドルウェア `cors` の応答として読む。
- Cookie の属性（`Path`・`Max-Age`・`Secure`・`HttpOnly`・`SameSite`・`__Host-`）を切り替えて発行し、複数の `Set-Cookie` を 1 つの応答で出す。ユーザーの入力をそのまま値に入れない。
- 4.4 以降（TLS、DNS、プロキシ、HTTP/2・3）は作らない。攻撃の事例（CSRF、Cookie の盗用、CORS の誤設定）は第 13 章で、この節は仕組みまで。

コードは [src/Python/wiki-handmade/handmade/](../../../src/Python/wiki-handmade/handmade/)。依存は標準ライブラリだけ。

## 用意するもの（確認日 2026-12-10、手元）

| 道具 | 版 | 使い方 |
| --- | --- | --- |
| Python | 3.14.7（`python3`）。試験は uv の 3.15.2 | 2 つのサーバーを起こす（7 章の手順） |
| curl | 8.18.0 | `-D -`（応答ヘッダー）、`-H 'Origin: …'`、`-X OPTIONS`、`-c`・`-b`（cookie jar） |
| ブラウザー | 【未確認: ブラウザーでの観察はユーザーが行う。版は観察した人が書く】 | 7 章 |

起動の約束は契約の 2（`PORT`・`HOST`・`WIKI_DB`・`WIKI_SEED`）のまま。CORS の設定は、契約に無い環境変数で渡す。

| 変数 | 意味 |
| --- | --- |
| `HANDMADE_CORS_ORIGINS` | 読み取りを許すオリジンのカンマ区切り（例 `http://127.0.0.1:8005`）。**既定は空 = 何も許さない** |
| `HANDMADE_CORS_CREDENTIALS` | `1` なら、資格情報（Cookie など）つきの要求も許す |

観察の出力は `transcripts/10-cors-simple-preflight.txt` と `11-cookie.txt`（各ファイルの先頭に道具の版と日付）。

## 1. URL、オリジン、サイト

URL は、スキーム、権限部（`ユーザー情報@ホスト:ポート`）、パス、クエリ、フラグメントに分かれる（RFC 3986 の 3 章。3.1 scheme、3.2 authority、3.3 path、3.4 query、3.5 fragment）。

```text
http://127.0.0.1:8004/lab/echo?x=1#top
\__/   \_________/ \__/\______/ \_/ \_/
スキーム ホスト    ポート パス   クエリ フラグメント
```

**オリジン**は、スキーム・ホスト・ポートの組（[オリジン](../../glossary/origin.md)。HTML Standard の 7.1.1 Origins。MDN）。3 つがすべて同じなら同一オリジン。パスは関係しない。**サイト**は、スキームと**登録可能なドメイン**（公開接尾辞の 1 つ下まで）で決まり、**ポートを見ない**（[同一サイト](../../glossary/same-site.md)。HTML Standard の 7.1.1.1 Sites）。ホストが IP アドレスのように登録可能なドメインを持たないときは、ホストが等しいかで見る（同じ節の schemelessly same site の定義）。

`http://127.0.0.1:8004/lab/page` を基準にした判定（HTML Standard の定義から導いた表。ブラウザーでの確認は 7 章）。

| 比べる URL | 同一オリジンか | 同一サイトか | 違う所 |
| --- | --- | --- | --- |
| `http://127.0.0.1:8004/lab/echo` | 同じ | 同じ | パスだけ |
| `http://127.0.0.1:8005/lab/page` | **別** | 同じ | ポート |
| `http://localhost:8004/lab/page` | **別** | **別** | ホスト（名前が違えば別。同じ機械でも、`localhost` は `127.0.0.1` と別のサイトとして扱う） |
| `https://127.0.0.1:8004/lab/page` | **別** | 別（スキームも含めて比べる場合） | スキーム |

「別オリジンだが同一サイト」（ポートだけが違う）と、「別サイト」（`localhost` と `127.0.0.1`）が、この節の観察の軸になる。オリジンは**読み取りの許可**（SOP と CORS）に、サイトは **Cookie を送るか**（`SameSite`）に効く。

## 2. 同一オリジンポリシーが制限するのは「読むこと」

[同一オリジンポリシー](../../glossary/same-origin-policy.md)（MDN の同一オリジンポリシー、2026-02-28 更新）は、別オリジンへのアクセスを 3 つに分ける。

| 種類 | 扱い | 例 |
| --- | --- | --- |
| 書き込み | 概して許可 | リンク、リダイレクト、フォーム送信 |
| 埋め込み | 概して許可 | `<script src>`、`<img>`、`<iframe>`、`@font-face` |
| 読み取り | 一般には**許可されない** | 別オリジンへの `fetch` の応答本文を JavaScript で読むこと |

つまり、別オリジンのページから、こちらの URL へ要求を**送る**ことは、ブラウザーは止めない（フォーム送信は届く。まれな要求にはプリフライトが付く）。止めるのは、**応答を JavaScript に渡すこと**。だから CORS は、サーバーが「この応答を読ませてよい」とブラウザーに伝える仕組みで、サーバーの認可の代わりにはならない。許さないオリジンの要求も、`handmade` は**処理する**（`transcripts/10` の 2 つ目: `Origin: http://localhost:8005` の要求に、CORS のヘッダー無しで 200 と本文が返る）。要求が副作用を持つ（書き込む）なら、CORS で読ませないだけでは防げない。その防ぎ方（CSRF のトークンなど）は第 13 章。

## 3. CORS（middleware.py の `cors`）

[CORS](../../glossary/cors.md) の規則は、WHATWG Fetch の 3.3 CORS protocol（3.3.2 HTTP requests、3.3.3 HTTP responses、3.3.5 CORS protocol and credentials）。

### 単純リクエストとプリフライト

別オリジンへの `fetch` が、次のすべてを満たす**単純リクエスト**なら、ブラウザーは直接送り、応答の `Access-Control-Allow-Origin` を見て、読ませるかを決める（MDN の CORS、2026-10-06 更新）。

- メソッドが `GET`・`HEAD`・`POST` のどれか
- 手で付けたヘッダーが、CORS セーフリスト（`Accept`・`Accept-Language`・`Content-Language`・`Content-Type`・単純な値の `Range`）だけ
- `Content-Type` が `application/x-www-form-urlencoded`・`multipart/form-data`・`text/plain` のどれか

満たさない要求（`PUT`・`DELETE`、`Content-Type: application/json`、独自ヘッダー `X-Lab`、`Authorization` など）は、本番の要求の前に、ブラウザーが**プリフライト**を送る（[プリフライトリクエスト](../../glossary/cors-preflight.md)）。

```text
OPTIONS /lab/echo HTTP/1.1
Origin: http://127.0.0.1:8005
Access-Control-Request-Method: POST
Access-Control-Request-Headers: content-type
```

サーバーが許すなら、`Access-Control-Allow-Methods`・`Access-Control-Allow-Headers`・`Access-Control-Max-Age`（既定は 5 秒）と `Access-Control-Allow-Origin` を返す。プリフライトの応答は、成功の状態（200 や 204）でなければならない（Fetch 3.3.3）。プリフライトに**資格情報は付かない**（3.3.2）。

### `cors` ミドルウェアがすること

`cors(origins=(), methods=("GET","HEAD","POST"), headers=("Content-Type",), max_age=60, credentials=False)`。アプリは `headers=("Content-Type", "X-Lab")` で組み立てる。

| 要求 | 応答 |
| --- | --- |
| 設定が空、または `Origin` が無い | 何も足さない（既定の `handmade` は、契約テストの応答を 1 バイトも変えない） |
| `Origin` が一覧にある | 内側の応答に `Access-Control-Allow-Origin: <その Origin>`（**そのまま返す**）と `Vary: Origin` |
| `Origin` が一覧に無い | **CORS のヘッダーを付けない**。`Vary: Origin` だけ付ける。要求は処理する |
| プリフライト（`OPTIONS` と `Access-Control-Request-Method`）で、オリジン・メソッド・要求ヘッダーがすべて許される | 内側を呼ばず、204 と `Access-Control-Allow-Methods`・`-Headers`・`-Max-Age`・`-Origin`、`Vary: Origin` |
| プリフライトで、どれか 1 つでも許されない | 403、CORS のヘッダーなし（ブラウザーは「プリフライトに通らなかった」と見る） |
| `Access-Control-Request-Method` の無い `OPTIONS` | プリフライトではない。内側（ルータ）の 405 |
| `credentials=True` | `Access-Control-Allow-Credentials: true` を足す |

- **資格情報つきで `*` を返さない。** Fetch 3.3.5: 資格情報つき（credentials mode が `include`）では、`Access-Control-Allow-Origin` は `*` ではなく、末尾の `/` の無い正確なオリジンで、`Access-Control-Allow-Credentials` は `true`。`cors` は、一覧に `*` があって `credentials=True` のときは、**起動のときに `ValueError`**（`transcripts/10` の 4 章）。`*` は資格情報なしのときだけ使え、そのとき `Vary: Origin` は付けない（誰にでも同じ応答なので）。
- **オリジンは完全一致。** 一覧の各項目は `scheme://host[:port]` の形だけ（末尾の `/`、パス、`null`、ワイルドカードのサブドメインは起動のときに `ValueError`）。`Origin: null`（不透明なオリジン）は、一覧に書けないので許さない。
- **`Vary: Origin`** は、応答が `Origin` で変わるときに付ける（MDN の CORS）。許さない応答にも付けるのは、共有のキャッシュが、許した応答を別のオリジンのクライアントへ渡さないため。`Vary` は既にある値に**足す**（`add_vary`。gzip の `Vary: Accept-Encoding` と合わせて `Vary: Accept-Encoding, Origin`）。
- **置き場所は、`catch_errors` の外側。** 鎖は外側から `access_log`、**`cors`**、`catch_errors`、`conditional`、`gzip_response`、`db_session`、`router`。`cors` が `catch_errors` の内側にあると、404 や 405 を作るのは `catch_errors` なので、その応答に CORS のヘッダーが付かない。ブラウザーには「404」ではなく「CORS の失敗」としか見えなくなる（`transcripts/10`: 404 にも `Access-Control-Allow-Origin` が付く）。プリフライトを**ルータに足さず**ミドルウェアで短絡させたのは、ルータは経路ごとの表で、CORS は全経路に同じ規則をかける横断の関心だから。ルータは今も `OPTIONS` を 405 にする。
- **ヘッダー名の比較は小文字、メソッドは大文字小文字を区別する**（`post` は許さない）。

`/lab/echo` は、要求のメソッド・`Origin`・`Cookie`・`X-Lab`・`Content-Type`・本文の先頭を JSON で返す観察用の経路（`GET`・`POST`・`PUT`・`DELETE`）。

## 4. Cookie（cookie.py、server.py、/lab/cookie）

### 複数の `Set-Cookie` と応答の入れ物

`Response.headers` は辞書で、同じ名前を 2 つ持てない。ほかのヘッダーは、同じ名前の行をカンマでつなげて 1 行にしてよい（RFC 9110 の 5.3）が、`Set-Cookie` は**つなげられない**ので、特別に扱う（同じ節の注意書き）。そこで、`Response` に **`cookies`（Set-Cookie の値の文字列のリスト）を足し**、`server.send_response` が 1 つずつ別の行にして書く。`headers` の辞書の形は変えていない（ほかの全部の部品がそのまま動く）。304 を作る `conditional` は `Set-Cookie` を繰り返さない（`ETag`・`Cache-Control`・`Vary` だけ）。

### 発行（`make_cookie`）

[Cookie](../../glossary/cookie.md) は、サーバーが `Set-Cookie` で預け、ブラウザーが同じ宛先への次の要求の `Cookie` に付けて返す（RFC 6265 の 4.1 Set-Cookie と 4.2 Cookie。6265bis は 4.1 以降が対応）。`make_cookie(name, value, *, max_age, path, domain, secure, httponly, samesite)` は、1 行の文字列を作り、規則に反すれば `ValueError`。

| 属性 | 効き方 | 出典 |
| --- | --- | --- |
| `Max-Age` | 有効な秒数。0 は即時に期限切れ（消す）。`Expires` と両方なら `Max-Age` が優先 | RFC 6265 の 4.1.2.2 |
| `Domain` | 付けると、その名前とサブドメインにも送る。**付けなければ、発行したホストだけ**（ホスト限定） | RFC 6265 の 4.1.2.3 |
| `Path` | 送る URL のパスの前置き。**セキュリティの境界ではない**（MDN） | RFC 6265 の 4.1.2.4 |
| [`Secure`](../../glossary/secure-attribute.md) | 安全とみなされる接続（通常は `https`）の要求にだけ付ける。何が安全かはユーザーエージェントが決める（`http://localhost` を安全とみなす実装がある。MDN） | RFC 6265 の 4.1.2.5 |
| [`HttpOnly`](../../glossary/httponly-attribute.md) | JavaScript（`document.cookie`）から見えない。`fetch` の要求には付く | RFC 6265 の 4.1.2.6 |
| [`SameSite`](../../glossary/samesite-attribute.md) | `Strict`: 同一サイトの要求だけ。`Lax`: さらに、トップレベルの移動で安全なメソッドのとき。`None`: サイトをまたぐ要求にも付ける（`Secure` が要る） | 6265bis の 4.1.2.7 |
| [接頭辞](../../glossary/cookie-prefix.md) | `__Secure-`: `Secure` が要る。`__Host-`: `Secure`、`Path=/`、`Domain` なし | 6265bis の 4.1.3.1・4.1.3.2（サーバー向け。UA は接頭辞を大文字小文字を区別せず照合する MUST が 5.4。判定は 5.7 の手順 20・21） |

`make_cookie` は次を `ValueError` にする: 値に CR・LF・`;`・空白・`"`・`,`・制御文字（RFC 6265 の cookie-octet の外）、名前がトークンでない、`Path` が `/` で始まらないか `;` や制御文字を含む、`Domain` に使えない文字、`Max-Age` が整数でない、`SameSite` が 3 つ以外、`SameSite=None` で `Secure` なし（ブラウザーが拒む。MDN）、接頭辞の条件の違反（接頭辞は**大文字小文字を区別しない**: `__host-` も同じ条件）。

### 入力の検査（応答分割を防ぐ）

観察用の経路 `/lab/cookie` は、利用者が `value` を指定できる。これをそのまま `Set-Cookie` に入れると、`value=a%0D%0ASet-Cookie:%20pwn=1` のように CR・LF を入れて、**別のヘッダーや応答を差し込める**（応答分割）。防ぎ方は 2 重。

1. **作る側**: `/lab/cookie` は値を `urllib.parse.quote(value, safe="")` でパーセントエンコードしてから `make_cookie` に渡す。CR・LF・`;`・空白が 1 文字も残らない（`transcripts/11` の 4 章: `lab=a%0D%0ASet-Cookie%3A%20pwn%3D1%3B%20Domain%3Devil.example` の 1 行だけ）。名前は固定（`lab`、`__Host-lab`、`__Secure-lab`）。`Path`・`SameSite`・`prefix` は検査に通らなければ発行しない。
2. **書く側（最後の砦）**: `send_response` は、応答のどの行にも CR・LF・NUL があれば `ValueError`（接続は書かずに閉じる）。`make_cookie` を通らずに辞書へ入れた値も、ここで止まる。

### 観察用の経路 `/lab/cookie`

属性を選ぶ小さなフォームと、発行した `Set-Cookie`、**届いた `Cookie`**（名前と値の表。値は `esc` を通す）を出す。`value` を付けると発行し、`also=1` でもう 1 つ（`lab-also`）を出す（複数の `Set-Cookie`）。条件を満たさない組み合わせ（`__Host-` に `Path=/lab` など）は、**発行せず**、理由を画面に出す。`/lab/cookie` は `GET` で Cookie を発行する（観察のため。実際のアプリで状態を変える操作を `GET` にしない。RFC 9110 の 9.2.1）。

## 5. 別ポートの観察ページ（/lab/page）

同じ `handmade` を **別のポート**でもう 1 つ起こし、そちらの `/lab/page` を開く。ページの JavaScript が、`api` の URL（`http://127.0.0.1` か `http://localhost` だけを受け付ける）へ、8 通りの `fetch` を順に行い、成功（応答の状態と中身）と失敗（例外の名前）を表にする。

| 要求 | 単純か | 見たいこと |
| --- | --- | --- |
| 1 `GET` | 単純 | `Access-Control-Allow-Origin` が合えば読める |
| 2 `GET` と `credentials: "include"` | 単純 | `Access-Control-Allow-Credentials: true` が無いと失敗 |
| 3 `POST` の `text/plain` | 単純 | `POST` でも、`Content-Type` が安全なら単純 |
| 4 `POST` の `application/json` | プリフライト | `Content-Type` を `Access-Control-Allow-Headers` で許している |
| 5 ヘッダー `X-Lab` | プリフライト | 許可済みのヘッダー |
| 6 ヘッダー `X-Other` | プリフライト | 許可していないヘッダー。プリフライトで止まる |
| 7 `PUT` | プリフライト | 許可していないメソッド。プリフライトで止まる |
| 8 `credentials: "include"` と `X-Lab` | プリフライト | プリフライトにも `Access-Control-Allow-Credentials: true` が要るか |

結果は `textContent` で入れる（応答の中身を HTML として解釈しない）。失敗の理由は JavaScript に渡らない（ブラウザーは `TypeError` だけを返し、詳細は Console に出す）。

## 6. `curl` で取れた観察

ブラウザーの CORS の判定は `curl` では再現できない（`curl` は応答を読ませる・読ませないを決めない）。ここで見られるのは、**サーバーが出す応答のヘッダー**。

`transcripts/10-cors-simple-preflight.txt`（`HANDMADE_CORS_ORIGINS=http://127.0.0.1:8005` のサーバー）:

- `Origin: http://127.0.0.1:8005` の `GET`: 200、`Access-Control-Allow-Origin: http://127.0.0.1:8005`、`Vary: Origin`。
- `Origin: http://localhost:8005`: 200 で本文も返るが、`Access-Control-*` は無し、`Vary: Origin` だけ。
- `Origin` 無し: `Access-Control-*` は付かないが、`Vary: Origin` は付く（応答は `Origin` の有無で変わるので。S020 で直した。それまでは付けていなかった）。設定なしのサーバーは、`Origin` つきでも何も付けない。
- プリフライト（`POST`、`content-type`）: 204、`Access-Control-Allow-Methods: GET, HEAD, POST`、`-Headers: Content-Type, X-Lab`、`-Max-Age: 60`、`-Origin`。許さないヘッダー（`x-other`）、メソッド（`PUT`）、オリジンは、403 で CORS のヘッダーなし。`Access-Control-Request-Method` の無い `OPTIONS` は 405（`Allow: DELETE, GET, HEAD, POST, PUT`）。
- 資格情報つき（8006）: `Access-Control-Allow-Origin` は要求のオリジン（`http://localhost:8005`）、`Access-Control-Allow-Credentials: true`。`Origin: http://evil.example` には付かない。
- 起動の誤り: `*` と資格情報、末尾が `/` のオリジンは、`ValueError` で止まる（終了コード 1）。

`transcripts/11-cookie.txt`:

- 属性つきの `Set-Cookie`（`lab=hello; Max-Age=3600; Path=/; HttpOnly; SameSite=Lax`）、`SameSite=None` に `Secure` が無いと発行しない、`__Host-lab=hello; Path=/; Secure`、条件違反は発行しない。
- 1 つの応答の 2 行の `Set-Cookie`。
- CR・LF を含む値は、1 行のまま（`Set-Cookie` は 1 行、`pwn` も `Domain=evil.example` も出ない）。
- 届いた `Cookie` の表、値の HTML はエスケープ。
- curl の cookie jar で、`127.0.0.1` で受けた Cookie（`Domain` なし）は、`127.0.0.1` へは送られ、`localhost` へは**送られない**（RFC 6265 の 4.1.2.3: `Domain` を省くと発行したホストだけ）。これは curl の実装の挙動で、ブラウザーの `SameSite` の判定ではない。

## 7. ブラウザーでの観察（ユーザーが行う）

**エージェントはブラウザーを使わない。** 次の手順は、ユーザーが手元のブラウザーで行う。結果の欄は、観察した人が埋める。「予測」は、仕様と上の実装から**導いた予想**で、観察の結果ではない。

### 起動（WSL のターミナルを 3 つ）

```bash
cd src/Python/wiki-handmade
SEED=../../../spec/wiki/seed.json
# A: API。127.0.0.1:8005 のページだけに読み取りを許す（資格情報なし）
PORT=8004 WIKI_DB=/tmp/wiki-a.db WIKI_SEED=$SEED HANDMADE_CORS_ORIGINS=http://127.0.0.1:8005 python3 -m handmade
# B: ページを出すサーバー（CORS の設定なし）
PORT=8005 WIKI_DB=/tmp/wiki-b.db WIKI_SEED=$SEED python3 -m handmade
# C: API。127.0.0.1:8005 と localhost:8005 の両方に、資格情報つきでも許す
PORT=8006 WIKI_DB=/tmp/wiki-c.db WIKI_SEED=$SEED HANDMADE_CORS_ORIGINS=http://127.0.0.1:8005,http://localhost:8005 HANDMADE_CORS_CREDENTIALS=1 python3 -m handmade
```

Windows のブラウザーから WSL の `127.0.0.1:8004` に届くかは、WSL2 のネットワークの設定（NAT かミラー）による【未確認】。届かなければ、ここで止めて報告する。

### 観察の手順

開発者ツールの Console と Network を開き、**Network の「キャッシュを無効化」を入れる**（プリフライトの結果は、`Access-Control-Max-Age` の間、ブラウザーが覚える。60 秒空けるか、ブラウザーを開き直すと、毎回プリフライトが見える）。

| 手順 | 開く URL | 見る場所 | 予測 | 結果 |
| --- | --- | --- | --- | --- |
| a | `http://127.0.0.1:8005/lab/page?api=http://127.0.0.1:8004` | 画面の表の 8 行 | 1・3・4・5 は「読めた」。2・8 は失敗（A は `Access-Control-Allow-Credentials` を返さない）。6・7 は失敗（プリフライトが 403） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| b | 同じページの Network | 4〜8 の `OPTIONS` と本番の要求の並び | 4・5 は `OPTIONS` の 204 のあとに本番。6・7 は `OPTIONS` の 403 で止まり、本番は送られない。1〜3 は `OPTIONS` なし | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| c | 同じページの Console | 失敗した行の赤いエラー | CORS のエラー（文面は版による。写して残す）。画面には `TypeError` だけ | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| d | `http://localhost:8005/lab/page?api=http://127.0.0.1:8004` | 画面の表の 8 行 | **すべて失敗**（オリジン `http://localhost:8005` は A の一覧に無い） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| e | d の直後に、A を動かしているターミナル | アクセスログ | 要求は**サーバーに届いている**（`GET /lab/echo … 200` が出る。許さないオリジンの単純リクエストも処理される）。6・7 は `OPTIONS … 403` で、本番は届かない | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| f | `http://localhost:8005/lab/page?api=http://127.0.0.1:8006` | 画面の表の 8 行 | C は両方のオリジンと資格情報を許すので、2 と 8 を含めて**すべて読めた**（この時点で Cookie は無いので `cookie` は `null`） | 【未確認: ブラウザーでの観察はユーザーが行う】 |

### Cookie の観察

| 手順 | 開く URL | 見る場所 | 予測 | 結果 |
| --- | --- | --- | --- | --- |
| g | `http://127.0.0.1:8006/lab/cookie?value=hello&samesite=Lax&path=/` | 開発者ツールの Application（Storage）の Cookies | `lab=hello` が `127.0.0.1` に保存される。ページの「届いた Cookie」は、再読み込みで `lab=hello` | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| h | `http://127.0.0.1:8005/lab/page?api=http://127.0.0.1:8006` の行 2 | 結果の `cookie` | **届く**（`lab=hello`）。8005 と 8006 は別オリジンだが**同一サイト**で、`SameSite=Lax` は妨げない。Cookie はポートで分かれない（RFC 6265 の 8.5: Cookies do not provide isolation by port） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| i | `http://localhost:8005/lab/page?api=http://127.0.0.1:8006` の行 2 | 結果の `cookie` | **届かない**（`null`）。`localhost` と `127.0.0.1` は別サイトで、`SameSite=Lax` の Cookie は、サイトをまたぐ `fetch` に付かない。読めはする（CORS は許している） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| j | `http://127.0.0.1:8006/lab/cookie?value=hello&samesite=None&secure=1&path=/` のあとに i を繰り返す | 結果の `cookie` と Cookies | `http://` のページから出した `Secure` の Cookie を、ブラウザーが保存するか（MDN は `localhost` を例外としている。`127.0.0.1` は）、サードパーティ Cookie の制限が先に効くか、は予測できない（仕様側: 6265bis の 5.7 の手順 13 は、`Secure` の Cookie を「安全な接続」でない所から受けたら無視するが、何が安全かは UA が決める。5.8.3 は、例として「多くの UA は `https` を安全なスキーム、`localhost` を信頼するホストとみなす」と書き、`127.0.0.1` には触れない。2026-12-17 に原文で確認） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| k | `http://127.0.0.1:8006/lab/cookie?value=hello&httponly=1&path=/` のあと、Console で `document.cookie` | Console の出力 | `lab=hello` が**含まれない**（`HttpOnly`）。h の `fetch` では届く | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| l | `http://127.0.0.1:8006/lab/cookie?value=hello&prefix=host&secure=1&path=/` | Cookies | `__Host-lab` の保存の可否は、`http://127.0.0.1` で `Secure` が受け入れられるかによる（j と同じ未知）。受け入れられなければ、保存されない | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| m | `http://127.0.0.1:8006/lab/cookie?value=hello&max_age=0&path=/` | Cookies | `lab` が消える（`Max-Age=0`） | 【未確認: ブラウザーでの観察はユーザーが行う】 |

観察のあと、ターミナルは `Ctrl-C` で止める。Cookie は開発者ツールで消す（`127.0.0.1` と `localhost` の両方）。

## 手を抜いた所（`shortcut:`）

| 場所 | 足りないこと | 直すとき |
| --- | --- | --- |
| `cors` | `Access-Control-Expose-Headers` を出さない（JavaScript が読めるのは安全な応答ヘッダーだけ）。プリフライトの応答に `Vary: Access-Control-Request-*` を付けない。オリジンは完全一致だけ | 独自のヘッダーを返す API を作るとき |
| `cors` | 許可の一覧が起動のときの固定。環境変数だけで、実行中に変えられない | 設定ファイルの章 |
| `make_cookie` | `Expires` を作らない（`Max-Age` だけ）。`Partitioned`・`Priority` なし。値の囲み `"` は作らず、受け取った `"` も外さない | 必要になったとき |
| `parse_cookie_header` | `=` の無い断片を捨てる | ブラウザーが送る名前なしの Cookie を扱うとき |
| `send_response` | CR・LF を見つけたら、500 を返さずに、書かずに接続を閉じる | エラーの形を統一するとき |
| `/lab/cookie` | `Domain` を受け付けない。`__Host-` の条件違反を、ブラウザーに拒ませる形では出せない（サーバーが先に拒む） | ブラウザー側の拒否を観察したくなったとき |
| `/lab/cookie` | `GET` で Cookie を発行する | 観察用だけ。アプリの状態変更は `POST` |

## 小演習

1. **プリフライトの予測。** `HANDMADE_CORS_ORIGINS=http://127.0.0.1:8005` のサーバーに、次の 6 通りのプリフライトを送ると、状態は何か。(a) `Origin: http://127.0.0.1:8005`、`POST`、`content-type`。(b) 同じで `PUT`。(c) 同じで `post`（小文字）。(d) `Origin: http://localhost:8005`、`POST`。(e) `GET` に `x-lab, content-type`。(f) `Access-Control-Request-Method` の無い `OPTIONS`。`curl -s -D - -o /dev/null -X OPTIONS -H 'Origin: …' -H 'Access-Control-Request-Method: …' …` で確かめる。
   - 答え: (a) 204、(b) 403、(c) 403（メソッドは大文字小文字を区別する）、(d) 403、(e) 204（`X-Lab` を許している。`cors` を `headers=("Content-Type", "X-Lab")` で組み立てたため）、(f) 405（プリフライトではない）。
2. **成功と失敗をブラウザーで確かめる**（プランの小演習 3）。A（許可は `http://127.0.0.1:8005` の 1 つ）に対し、7 章の a・d・e を行い、表の 8 行を予測と照らす。d で、画面は失敗なのに、A のアクセスログに 200 が出るのはなぜか（CORS が止めるのは「読むこと」で、サーバーの処理ではない）。
3. **`Vary: Origin` を外す。** 作業用の写しで、`cors` の `add_vary(resp, "Origin")` を消し、`mise run handmade:test` を回す。どの試験が落ちるか。共有のキャッシュが `Origin: http://127.0.0.1:8005` の応答を保存し、`Origin: http://localhost:8005` のクライアントに渡したら、何が起きるか。
   - 答え: `CorsTests` の `Vary` を見る試験が落ちる。許さないはずのクライアントに `Access-Control-Allow-Origin: http://127.0.0.1:8005` が付いたキャッシュの応答が渡る（このオリジンのクライアントには読めない形で。逆に、許すクライアントに、許さないクライアント向けの「ヘッダー無し」の応答が渡れば、読めなくなる）。

## 試験

```bash
mise run handmade:test                        # 111 件（4.1 の 30、4.2 の 50、4.3 の 31）
mise run wiki:test src/Python/wiki-handmade   # reached L1 (target L1)
```

`tests/test_origin.py`: Cookie の属性の組み立て、`SameSite`、`__Host-`・`__Secure-` の条件（小文字の接頭辞も）、CR・LF・`;` などの拒否、Cookie ヘッダーの読み取り。`cors` の、許可・不許可のオリジン、`Vary` の足し方、`Origin` 無し、資格情報つきで `*` を返さない（設定の `ValueError`）、一覧の書式、プリフライトの許可と拒否（オリジン、メソッド、ヘッダー、大文字小文字）、普通の `OPTIONS`。アプリの全体（`cors` が 404・405 にも付く、既定は何も付けない、観察用の経路、複数の `Set-Cookie`、入力の CR・LF、`send_response` が CR・LF を拒む）、ソケットペアで `Set-Cookie` が 2 行で出ること、子プロセスで環境変数から設定すること（その試験が、204 と 403 の理由句が無くて接続が切れる不具合を見つけた）。

## 出典

確認日はすべて 2026-12-10（URL を開いて確かめた範囲）。本文の取得は先頭からの一部で、読んだ節だけを挙げた。

- WHATWG Fetch Standard（Last Updated 2026-12-08。2026-12-17 に 3.3.3・3.3.4・3.3.5・4.8・4.10 を読んだ）。3.3 CORS protocol（3.3.1 General、3.3.2 HTTP requests、3.3.3 HTTP responses、3.3.4 HTTP new-header syntax、3.3.5 CORS protocol and credentials、3.3.6 Examples、3.3.7 CORS protocol exceptions）: <https://fetch.spec.whatwg.org/#http-cors-protocol>
- WHATWG HTML Standard（Last Updated 2026-12-09）。7.1.1 Origins、7.1.1.1 Sites（same origin、same site、schemelessly same site）: <https://html.spec.whatwg.org/multipage/browsers.html#origin>
- RFC 6265 HTTP State Management Mechanism（Internet Standards Track、2011-04）。4.1.1 Syntax、4.1.2.1〜4.1.2.6（`Expires`・`Max-Age`・`Domain`・`Path`・`Secure`・`HttpOnly`）、4.2 Cookie、5.3 Storage Model、8.5 Weak Confidentiality（ポートで分かれない）: <https://www.rfc-editor.org/rfc/rfc6265.html>
- draft-ietf-httpbis-rfc6265bis-22（2025-12-01 の版。**RFC ではなく Internet-Draft**。datatracker の状態は「RFC Ed Queue」、RFC Editor の状態は「Blocked、Final Approval Pending」、RFC 番号は未付与。「Obsoletes: 6265 (if approved)」）。4.1.2.7 `SameSite`、4.1.3.1 `__Secure-`、4.1.3.2 `__Host-`、5.2 same-site と cross-site: <https://datatracker.ietf.org/doc/draft-ietf-httpbis-rfc6265bis/>
- RFC 3986 URI: Generic Syntax。3 Syntax Components（3.1 Scheme〜3.5 Fragment）: <https://www.rfc-editor.org/rfc/rfc3986.html>
- RFC 9110 HTTP Semantics。5.3 Field Order（同じ名前の行をカンマでつなげてよい。`Set-Cookie` は例外）: <https://www.rfc-editor.org/rfc/rfc9110.html>
- MDN（日本語）: 同一オリジンポリシー（2026-02-28 更新）<https://developer.mozilla.org/ja/docs/Web/Security/Same-origin_policy>、CORS（2026-10-06 更新）<https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/CORS>、Set-Cookie（2026-09-27 更新）<https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Set-Cookie>、Origin <https://developer.mozilla.org/ja/docs/Glossary/Origin>、Site <https://developer.mozilla.org/ja/docs/Glossary/Site>、Preflight request <https://developer.mozilla.org/ja/docs/Glossary/Preflight_request>

【未確認】

- **ブラウザーでの観察の全部**（7 章の表の「結果」。Console の CORS のエラーの文面、Cookie が送られる・送られない、`Secure` の Cookie が `http://127.0.0.1` で保存されるか、サードパーティ Cookie の制限の影響）。
- Windows のブラウザーから WSL の `127.0.0.1` に届くか。
- `Access-Control-Max-Age` のブラウザーごとの上限の秒数。Fetch（2026-12-08 版）は、3.3.3 で既定を 5 秒とし、4.8 で「max-age が imposed limit（課される上限）を超えたら上限に丸める」と書くが、上限の値を定めていない（2026-12-17 に原文で確認）。MDN も秒数を書いていない。
- 6265bis が RFC になったときの番号。2026-12-17 の時点では、RFC 一覧（rfc-index.xml）に番号が無く、RFC Editor の待ち行列（queue2.xml）に draft-22 のまま残っている。付いたら、出典と用語（`cookie`、`samesite-attribute`、`cookie-prefix`）の書き換えが要る。

2026-12-17 に原文で確かめた（以前は未確認として残していた）:

- **プリフライトの応答にも `Access-Control-Allow-Credentials: true` が要る**（7 章の a の 8 の予測。合っていた）。Fetch 4.8（CORS-preflight fetch）は、プリフライトの応答を「request に対する CORS check が成功し、かつ status が ok」で通す（注: CORS check を preflight でなく request に対して行うのは、credentials mode を正しく使うため）。4.10（CORS check）は、request の credentials mode が `include` なら、`Access-Control-Allow-Origin` が request の origin と一致し、`Access-Control-Allow-Credentials` が `true` のときだけ成功とする。3.3.3 も「プリフライトの応答でも、サポートを示す必要がある」と言う。プリフライトの要求自体は、credentials mode が常に same-origin で、資格情報は付かない。
- **6265bis（draft-22）の本文**。`SameSite`: 4.1.2.7 は、3 つの既知の語以外の値を、`Lax` と同等の既定の強制として扱う。5.6.7 と 5.7 の手順 17 は、属性が無いか知らない値のとき、same-site-flag を `Default` にする。5.8.3 は、`Default` を `Lax` と同じに扱い（サイトをまたぐ要求には、安全なメソッドのトップレベルの移動のときだけ付ける）、5.6.7.2 は、UA が `Default` の Cookie に限り作成から 2 分ほどは `Lax` より緩くしてよい（`Lax-allowing-unsafe`）と言う。`__Host-`: 5.7 の手順 21 は、名前が `__Host-` で始まる（大文字小文字を区別しない）Cookie を、`Secure`、host-only（`Domain` なし）、属性に `Path` があり値が `/`、のどれかを欠けば捨てる。`__Secure-` は手順 20（`Secure` が要る）。
- **RFC 6265 の本文**。4.1.2.2: `Max-Age` と `Expires` が両方あれば `Max-Age` が優先。4.1.2.5: `Secure` の「安全な」は UA が決める。4.1.2.6: `HttpOnly` は、スクリプトなど「HTTP でない API」に出さない。8.5: ポートで分離されない（「servers SHOULD NOT both run mutually distrusting services on different ports of the same host and use cookies to store security-sensitive information」）。5.2.2 の `Max-Age` が 0 以下なら期限切れ（delta-seconds が 0 以下なら、最も古い時刻にする）。
