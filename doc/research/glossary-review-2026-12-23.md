# 第 4 章で足した用語の見直しの記録（S029、2026-12-23）

S012・S013・S015・S017・S024 が足した 35 語（frontmatter の `chapters` に 4 を含み、[S009 の見直し](glossary-review-2026-12-10.md) の 63 語に入らないもの）を、書き手とは別のエージェントが 1 語ずつ見直した記録。確認日はすべて 2026-12-23。

方法: `sources` の URL をすべて取得し（全部 200。アンカーつきの 8 個はアンカーも有った）、RFC は `.txt` の本文、MDN・WHATWG・Express・Python の文書は取得した HTML の本文で、定義に当たる節を読んで突き合わせた。開けなかった出典は無い。長い文書は全体でなく該当の節を読んだ。`checked` の日付は、出典を足した所だけ 2026-12-23 にした。

区分: **誤り**は、定義の言い切りが出典と食い違い、読むと誤った結論になるもの。**必ず直す**は、限定の抜け、規則（[content/glossary/README.md](../../content/glossary/README.md)）への違反、抜けた関係。**好み**は、それ以外。

件数: 誤り 4（直した 4）、必ず直す 13（直した 13）、好み 18（直した 8、直さない 10）。件数は下の表の行の数。

## 1. 1 語ずつの結果

○ は指摘なし。番号は 2〜4 の表の指摘（E = 誤り、M = 必ず直す、P = 好み、N = 直さなかった好み）。`category`・`chapters` は、N に挙げた分類のほかは指摘なし。

| 語（slug） | 定義 | 名前・別名 | 関係 | 出典 |
| --- | --- | --- | --- | --- |
| `alpn` | P1 | ○ | N3 | ○ |
| `alt-svc` | P2 | ○ | P8、N1、N2 | M9 |
| `cache-control` | ○ | ○ | ○ | ○ |
| `chunked-transfer-coding` | ○ | ○ | P5 | ○ |
| `conditional-request` | E4 | ○ | ○ | ○ |
| `content-encoding` | ○ | ○ | ○ | ○ |
| `content-length` | M1 | N9 | ○ | ○ |
| `content-negotiation` | M6 | ○ | ○ | ○ |
| `cookie-prefix` | ○ | M10 | ○ | ○ |
| `cors-preflight` | E2 | ○ | N7 | ○ |
| `dns-https-record` | M7 | P3 | N2 | ○ |
| `dns-resolver` | ○ | N5 | N7 | ○ |
| `etag` | N8 | ○ | ○ | ○ |
| `forward-proxy` | E1、P1 | P4 | N7 | E1 で追加 |
| `head-of-line-blocking` | ○ | ○ | P7 | ○ |
| `hpack` | M4、P2 | ○ | N3、N6 | ○ |
| `http-1-1` | M5、P2 | ○ | M13 | ○ |
| `http-2` | P2 | ○ | ○ | ○ |
| `http-3` | ○ | ○ | ○ | ○ |
| `http-connect` | ○ | ○ | ○ | ○ |
| `httponly-attribute` | ○ | ○ | ○ | ○ |
| `middleware` | ○ | ○ | ○ | ○ |
| `origin` | ○ | ○ | M12 | ○ |
| `persistent-connection` | ○ | ○ | N4 | ○ |
| `qpack` | P2 | ○ | N3、N6 | ○ |
| `quic` | ○ | ○ | P6 | ○ |
| `request-line` | M2 | ○ | ○ | ○ |
| `request-smuggling` | ○ | N10 | ○ | ○ |
| `routing` | ○ | M11 | ○ | ○ |
| `same-site` | M3 | M8 | ○ | ○ |
| `samesite-attribute` | ○ | ○ | ○ | ○ |
| `secure-attribute` | E3 | ○ | ○ | ○ |
| `sni` | P1 | ○ | N3 | ○ |
| `socket` | ○ | ○ | ○ | ○ |
| `tls-1-3` | ○ | ○ | ○ | ○ |

## 2. 誤り（直した）

| # | 語 | 項目 | 元 | 直した後 | 根拠（URL と節） |
| --- | --- | --- | --- | --- | --- |
| E1 | `forward-proxy` | 定義、出典 | 客は宛先を絶対形式の URI で伝える（`CONNECT` でも絶対形式と読める）。あわせて「外部のサーバー」 | 宛先は、通常は絶対形式の URI で、トンネルを開くときはホストとポートで伝える。「外部の」を削除。出典に RFC 9112 の 3.2 を追加 | <https://www.rfc-editor.org/rfc/rfc9112.html> 3.2.2（`CONNECT` と server-wide `OPTIONS` は除く）、3.2.3（authority-form） |
| E2 | `cors-preflight` | 定義 | ブラウザーが本番の CORS リクエストの前に自動で送る（すべての CORS リクエストの前に送ると読める） | 単純リクエストに当たらない CORS リクエストの前に送る | <https://developer.mozilla.org/ja/docs/Glossary/Preflight_request>（単純リクエストの場合は省略）、<https://fetch.spec.whatwg.org/#http-cors-protocol> 3.3.1 |
| E3 | `secure-attribute` | 定義 | 暗号化された接続（HTTPS）のリクエストにだけ付けて送られる | 安全とみなされる接続（通常は HTTPS）のリクエストにだけ付けて送られる | <https://www.rfc-editor.org/rfc/rfc6265.html#section-4.1.2.5>（secure は UA が定める）、<https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Set-Cookie>（`Secure`: `localhost` を除く） |
| E4 | `conditional-request` | 定義 | 変わっていなければ、本文を送り直さず 304 で済ませられる（`PUT` などでも 304 と読める） | GET では、版が変わっていなければ本文を送らず 304 で済ませられる。前半は「前提条件に付け、その成否で結果が変わるリクエスト」 | <https://www.rfc-editor.org/rfc/rfc9110.html> 13（`PUT`・`DELETE` にも使う）、15.4.5（304 は条件付きの `GET`・`HEAD`） |

## 3. 必ず直す（直した）

| # | 語 | 項目 | 元 | 直した後 | 根拠（URL と節） |
| --- | --- | --- | --- | --- | --- |
| M1 | `content-length` | 定義 | 接続の上で、メッセージの切れ目を決める根拠になる（版の限定なし） | 「HTTP/1.1 では、」を追加 | <https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Content-Length>（HTTP/2 では冗長）、<https://www.rfc-editor.org/rfc/rfc9112.html> 6.3 |
| M2 | `request-line` | 定義 | リクエストの先頭の 1 行（HTTP/2・3 には無い） | HTTP/1.x のリクエストの先頭の 1 行 | <https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Messages>（HTTP/1.x の先頭行。HTTP/2 は擬似ヘッダー） |
| M3 | `same-site` | 定義 | 登録可能なドメインが同じ（IP アドレスや `localhost` の扱いが無い） | 「登録可能なドメインが無ければホストで比べ」を追加 | <https://html.spec.whatwg.org/multipage/browsers.html#sites>（obtain a site の 2 番目の手順） |
| M4 | `hpack` | 定義 | 文字列はハフマン符号で縮める（必ず縮めると読める） | 文字列はハフマン符号でも縮められる | <https://www.rfc-editor.org/rfc/rfc7541.txt> 5.2（そのままか、ハフマン符号） |
| M5 | `http-1-1` | 定義 | 要求行とヘッダ行を（応答の状態行が無い） | 開始行（リクエスト行かステータス行）とヘッダー行を | <https://www.rfc-editor.org/rfc/rfc9112.html> 2.1 |
| M6 | `content-negotiation` | 定義 | 希望は Accept 系のヘッダーで伝える（リアクティブな方式もある） | 希望は主に Accept 系のヘッダーで伝える | <https://www.rfc-editor.org/rfc/rfc9110.html> 12.1・12.2 |
| M7 | `dns-https-record` | 定義 | 接続先の情報を（SVCB レコードにも当てはまる） | HTTP の接続先の情報を | <https://www.rfc-editor.org/rfc/rfc9460.html> 2、9 |
| M8 | `same-site` | 別名 | `["サイト"]`（サイトは別の概念） | `[]` | <https://developer.mozilla.org/ja/docs/Glossary/Site> |
| M9 | `alt-svc` | 出典 | 定義の「HTTP/3 の案内に使われる」を支える出典が無い（RFC 7838 は HTTP/3 を書かない） | RFC 9114 の 3.1.1 を追加 | <https://www.rfc-editor.org/rfc/rfc9114.txt> 3.1.1 |
| M10 | `cookie-prefix` | 別名 | `["__Host-", "__Secure-"]`（別名でなく個々の接頭辞。定義が自分の別名を含み、README の 2 に反する） | `[]`（検索は定義の本文で当たる） | README の 1・2、<https://datatracker.ietf.org/doc/draft-ietf-httpbis-rfc6265bis/> 4.1.3 |
| M11 | `routing` | 別名 | `["経路制御", "ルーター"]`（「ルーター」は振り分ける側の物で、「経路制御」はネットワーク層の意味と紛れる。どちらも出典に無い） | `[]` | <https://expressjs.com/en/guide/routing.html> |
| M12 | `same-origin-policy`（相手の語） | 関係 | `requires: [browser]`（`origin` が抜け） | `requires: [browser, origin]` | <https://developer.mozilla.org/ja/docs/Web/Security/Same-origin_policy>（オリジンの定義） |
| M13 | `http-1-1` | 関係 | `http-2` と `http-3` は `alternative` なのに、1.1 が抜け | `alternative: [http-2, http-3]` | <https://www.rfc-editor.org/rfc/rfc9114.txt> 1.1、2（同じ意味論を運ぶ版） |

## 4. 好み

### 直した

| # | 語 | 項目 | 元 | 直した後 | 根拠（URL と節） |
| --- | --- | --- | --- | --- | --- |
| P1 | `alpn`・`sni`・`forward-proxy` | 定義の表記 | 客 | クライアント | ほかの語（`http` など）の表記 |
| P2 | `alt-svc`・`hpack`・`http-1-1`・`http-2`・`qpack` | 定義の表記 | ヘッダ | ヘッダー | 語 `http-header` の `ja` |
| P3 | `dns-https-record` | 別名 | `[]` | `["HTTPS RR"]` | <https://www.rfc-editor.org/rfc/rfc9460.html> 1 |
| P4 | `forward-proxy` | 別名 | `順方向プロキシ` | `フォワードプロキシー` を追加 | <https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Proxy_servers_and_tunneling>、README の 1 |
| P5 | `chunked-transfer-coding` | 関係 | `content-length` との関係なし | `alternative: [content-length]` | <https://www.rfc-editor.org/rfc/rfc9112.html> 6.3（本文の長さを決める別の方法） |
| P6 | `quic` | 関係 | `tcp` との関係なし | `alternative: [tcp]` | <https://www.rfc-editor.org/rfc/rfc9114.txt> 1.2 |
| P7 | `head-of-line-blocking` | 関係 | `tcp` との関係なし | `related` に `tcp` | <https://www.rfc-editor.org/rfc/rfc9113.txt> 1（TCP の HoL は解決しない） |
| P8 | `alt-svc` | 関係 | `alpn` との関係なし | `related` に `alpn` | <https://www.rfc-editor.org/rfc/rfc7838.txt> 3（protocol-id は ALPN 名） |

### 直さなかった

| # | 語 | 指摘 | 理由 |
| --- | --- | --- | --- |
| N1 | `alt-svc` | `broader: http-header` にもできる（`cache-control` などと同じ） | この語は、ヘッダーと HTTP/2 の `ALTSVC` フレームを持つ仕組み（RFC 7838 の 3、4）で、ヘッダーの一種とは言い切れない |
| N2 | `alt-svc`・`dns-https-record` | 同じ目的の `alternative` にもできる | RFC 9460 の 9.3 は、両方を使うときの組み合わせ方を定める。`related` のままで足りる |
| N3 | `alpn`・`sni`・`hpack`・`qpack` | 上位（`tls`、`http-2`、`http-3`）への `broader` にもできる | 別の RFC が定める拡張と形式で、「一部」とも「使う相手」とも読める。今の `requires`・`related` は誤りでない |
| N4 | `persistent-connection` | 持続接続は HTTP/2 にもある（RFC 9113 の 9.1）ので `broader: http` にもできる | 定義と出典は HTTP/1.1 の `keep-alive` の話。章 4.1 もその文脈 |
| N5 | `dns-resolver` | `ja` は「リゾルバー」の方が、ほかの語の長音の表記に合う | 別名に「リゾルバー」がある。章の表記は「リゾルバ」 |
| N6 | `hpack`・`qpack` | 版が違い、同じ場面で選べないので `alternative` は弱い | `http-2` と `http-3` の `alternative` に対応する |
| N7 | `dns-resolver`・`forward-proxy`・`cors-preflight` | 分類を `infrastructure`（前の 2 語）や `security`（`cors` と同じ）にもできる | どれも仕様が定める役割・要求で、`protocol` も妥当 |
| N8 | `etag` | 定義は識別子を言い、`broader` は `http-header` | MDN が、`ETag` ヘッダーを版の識別子と説明する |
| N9 | `content-length` | `yomi` の「こんてんと」と、`content-encoding` の「こんてんつ」が揃わない | `ja` の Content の読みは、どちらも使われる |
| N10 | `request-smuggling` | 別名「要求の密輸」は直訳で、定着を確かめていない | 章 4.1 がこの語を使っており、検索に役立つ |
