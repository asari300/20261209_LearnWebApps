# 第 4 章の【未確認】を原文で確かめた記録（S018、2026-12-17）

第 4 章の解説（`content/chapters/04-web-protocols/4-1`〜`4-4`）に残っていた【未確認】のうち、原文（RFC、仕様、IETF の草案）を読めば確かめられるものを、原文で確かめ直した記録。確認日はすべて 2026-12-17。

方法: RFC は `https://www.rfc-editor.org/rfc/rfcNNNN.txt` の本文を取得して、該当の節を読んだ。更新・廃止の状態は `https://www.rfc-editor.org/rfc/rfcNNNN.json` と RFC 一覧（`rfc-index.xml`・`rfc-index.txt`）で確かめた（`/info/rfcNNNN` のページは JavaScript で組み立てるので、取得しても状態の欄が無い）。Fetch は `https://fetch.spec.whatwg.org/`（Last Updated 8 December 2026）、草案は `https://www.ietf.org/archive/id/` の本文と `https://datatracker.ietf.org/api/` の状態、RFC Editor の待ち行列は `https://www.rfc-editor.org/queue2.xml`。ブログ・Wikipedia・検索の要約は使っていない。外へ出したのは文書の取得だけで、DNS の問い合わせや公開ホストへの接続の実験はしていない。

## 1. 分類と結果

【未確認】を、確かめたい「もの」ごとに数えた（同じ事柄が本文と末尾の一覧に重なるものは 1 つ）。前 = 25、後 = 11。

| 分類 | 前 | 後 | 内訳 |
| --- | --- | --- | --- |
| (a) 原文で確かめられる | 16 | 2 | 合っていた 11、直した 3、未確認のまま 2 |
| (b) ブラウザ・Wireshark・実機・パケットの観察が要る | 6 | 6 | ブラウザの観察（4-3）、ブラウザの観察（4-4）、Windows のブラウザから WSL に届くか（4 章の 4 つの文書）、Wireshark での復号、Nagle と遅延 ACK が原因か（パケットの観察）、Windows 側のブラウザでの `/about`・gzip（4-2） |
| (c) 決めた範囲では行えない通信が要る | 1 | 1 | `dig +trace`・`+norecurse`（4-4） |
| (d) ローカルで行える実験（原文は関係しない。範囲外なので触らない） | 2 | 2 | ALPN を `h2` に直した挙動（4.5 の小演習へ）、同時接続の上限（16）と長時間の負荷（4-2） |

`grep -c 未確認` の行数は、4-1: 2 → 1、4-2: 2 → 2、4-3: 17 → 18、4-4: 17 → 12（4-3 は、確かめた項目を説明する見出しの行に語が入ったため増えた）。

## 2. 1 か所 1 行の表

結果の「合っていた」は、本文の記述が原文と合い、【未確認】を外して出典・節・日付を足したもの。「直した」は本文を原文に合わせたもの。

| 場所 | 元の記述 | 原文の URL と節 | 結果 |
| --- | --- | --- | --- |
| 4-4 の 56 行 | 現代の客は CN を使わず SAN だけを見る【RFC 6125・9525 は未読】 | <https://www.rfc-editor.org/rfc/rfc9525.txt> の 2 章（Common Name の RDN は MUST NOT）と 6.4（IP-ID は `iPAddress` の SAN と照合）。<https://www.rfc-editor.org/rfc/rfc6125.txt> の 6.4.4（CN は最後の手段で MAY）。RFC 9525 が 6125 を廃止（rfc-editor.org の JSON） | 合っていた（RFC 9525 の規則。6125 は CN を許していた、という注を足した） |
| 4-4 の 85 行 | 平文は ClientHello と ServerHello まで。証明書も ALPN の返事も暗号化【RFC 9846 の該当節は未読】 | <https://www.rfc-editor.org/rfc/rfc9846.txt> の 1.3、2（図 1 と Key Exchange の段階）、4.4、4.3 の表 1（ALPN は CH・EE） | 合っていた |
| 4-4 の 86 行（`legacy_record_version`） | RFC 9846 の 5 章に「無視しなければならない」とある（未確認の印は無し） | 同じ RFC の 5.1（deprecated and MUST be ignored for all purposes）、付録 E、`supported_versions` は 4.3.1 | 合っていた（節を 5.1 に絞り、4.3.1 を足した） |
| 4-4 の 86 行（`X25519MLKEM768`） | 古典の X25519 と ML-KEM の組と読めるが、仕様は読んでいない | <https://www.rfc-editor.org/rfc/rfc10024.txt>（Standards Track、2026-08。草案 draft-ietf-tls-ecdhe-mlkem-05）の 4.1（客の共有 = ML-KEM-768 の封入鍵 1184 + X25519 32 = 1216 バイト、ML-KEM が先）、4.2（サーバの共有 1120 バイト）、7.1（コード 4588 = 0x11EC）。RFC 9846 は `MLKEM` の語を含まない | 合っていた（ML-KEM-768 と RFC 10024 を足した。`ClientHello` の `key_share` 1258 は、2 つ目の共有を X25519 と仮定した算術で合う（推定）。サーバの 1124 = 4 + 1120 は一致） |
| 4-4 の 98 行 | RFC 9846 は鍵ログを定めていない。NSS の形式の文書は開いていない | RFC 9846 に `SSLKEYLOGFILE`・key log の語が無いことを全文検索で確認。形式は <https://www.rfc-editor.org/rfc/rfc9850.txt>（Informational、2026-07）の 1 章・1.1・2 章・2.1。NSS の文書（`firefox-source-docs.mozilla.org/security/nss/legacy/key_log_format/`）は 404 で開けなかった | 直した（「事実上の標準。ブラウザ・curl・OpenSSL が読む」を、RFC 9850 の「複数の実装が非公式に採ってきた形式」に。ラベルと行の形が RFC 9850 の 2・2.1 と一致。NSS の文書そのものは開けなかったので、RFC 9850 を出典にした） |
| 4-4 の 203 行 | RFC 6066 の後続の RFC による更新の有無は確かめられなかった | <https://www.rfc-editor.org/rfc/rfc6066.json>: `updated_by` = RFC 8446・8449・9325・9846、廃止なし。3 章の本文（IP リテラルは不可、照合は客のアプリが行う）も確認 | 合っていた（更新の状態を足した） |
| 4-1 の 167 行・204 行 | RFC 9112 の 2.2 は、先頭の空行を 1 つは読み捨ててよいとする【本文を開けなかった】 | <https://www.rfc-editor.org/rfc/rfc9112.txt> の 2.2: サーバは要求行の前の空行を少なくとも 1 つ無視することを SHOULD | 直した（「読み捨ててよい」を SHOULD に。コードは 400 で、この SHOULD を満たさない、と書いた） |
| 4-1 の 204 行 | RFC 9110 の 9 章（GET と HEAD をすべての汎用サーバが扱うこと）は未確認 | <https://www.rfc-editor.org/rfc/rfc9110.txt> の 9.1: All general-purpose servers MUST support the methods GET and HEAD | 合っていた |
| 4-1 の 205 行 | RFC 9112 の 9.8（失敗とタイムアウト）の本文は未確認 | 同 RFC の 9.5 Failures and Timeouts（9.8 は TLS Connection Closure） | 直した（節番号が違っていた。9.5 は、時間切れの長さの要件は無く、時間切れにするときは graceful close が SHOULD） |
| 4-2 の 236 行 | RFC 9110 の 5.3（同じ名前のヘッダ行をカンマでつなげてよい）の本文は未確認 | RFC 9110 の 5.3: 受け手は、カンマでつなげてよい（MAY）。`Set-Cookie` は例外 | 合っていた |
| 4-2 の 236 行 | RFC 9110 の 12.5.5（`Vary`）の本文は未確認 | RFC 9110 の 12.5.5: 一覧の要求ヘッダが同じでなければ、キャッシュは使ってはならない（MUST NOT。RFC 9111 の 4.1 と同じ） | 合っていた |
| 4-2 の 237 行 | RFC 9110 の 15.5.18（417）は、一文だけを見た | RFC 9110 の 15.5.18: 本文は 1 文（一文だけ見た、が全文）。10.1.1: 100-continue 以外の期待に 417 を返してよい（MAY） | 合っていた |
| 4-2 の 193 行 | Nagle と遅延 ACK が原因だという説明。パケットは観察していない | RFC 9293 の 3.7.4（Nagle。SHOULD 実装、無効化の手段は MUST、遅延 ACK との相互作用）、3.8.6.3（遅延 ACK。遅れは 0.5 秒未満が MUST） | 未確認のまま（仕組みの説明は原文と合う。この実測の待ちがその原因かは、パケットの観察が要る(b)。RFC の引用だけ足した） |
| 4-3 の 275 行 | プリフライトの応答にも `Access-Control-Allow-Credentials: true` が要るか。Fetch の CORS check は未読 | <https://fetch.spec.whatwg.org/> の 4.8（CORS-preflight fetch。CORS check を request に対して行う）、4.10（CORS check。credentials mode が include なら、ACAO が origin と一致し ACAC が `true`）、3.3.3（プリフライトの応答でも示す必要がある） | 合っていた |
| 4-3 の 273 行 | `Access-Control-Max-Age` のブラウザごとの上限（MDN は秒数を書かない） | Fetch の 3.3.3（既定 5 秒）、4.8（imposed limit を超えたら丸める。値は定めない） | 未確認のまま（Fetch が値を定めないことを確認した。ブラウザごとの値は実機が要る(b)） |
| 4-3 の 276 行（6265bis の本文） | `SameSite` の既定が `Lax` になる扱いと `__Host-` の判定の細部は、本文を読んでいない | <https://www.ietf.org/archive/id/draft-ietf-httpbis-rfc6265bis-22.txt> の 4.1.2.7、4.1.3.1・4.1.3.2、5.4（UA は接頭辞を大文字小文字を区別せず照合する MUST）、5.6.7、5.7 の手順 17・20・21、5.8.3 | 合っていた（細部を足した。`Secure` の「安全な接続」は UA が決める、という 5.7 の手順 13・5.8.3 の記述を、4-3 の j の行に足した） |
| 4-3 の 276 行（RFC 6265 の本文） | RFC 6265 の 4.1.2.1 などの本文は、節の見出しと要点だけ | <https://www.rfc-editor.org/rfc/rfc6265.txt> の 4.1.2.2（`Max-Age` 優先）、4.1.2.3、4.1.2.4、4.1.2.5、4.1.2.6、5.2.2、8.5（ポートで分離されない） | 合っていた |
| 4-3 の 277 行 | 6265bis が RFC になったときの番号（付いたら書き換え） | `rfc-index.xml` に 6265bis の番号なし。<https://www.rfc-editor.org/queue2.xml> に draft-22 のまま。datatracker の API は rev 22、`rfc_number` なし | 未確認のまま（2026-12-17 の時点でまだ RFC になっていない。待つ項目） |

## 3. 【未確認】の無い引用の突き合わせ

同じ 4 つの解説で、【未確認】が付いていない RFC の節番号つきの引用のうち、MUST・SHOULD を引いている所を優先して、原文と突き合わせた。

| 解説 | 突き合わせた節（数） | 見ていない | 直したもの |
| --- | --- | --- | --- |
| 4-1 | 23（RFC 9112: 2.2・3・3.2・5.1・5.2・6.1・6.3・7.1・9.3・9.5・9.6・11.2、RFC 9110: 6.6.1・7.8・9.1・15.5.6・15.5.9・15.5.14・15.5.15・15.6.2・15.6.6、RFC 6585 の 5、RFC 9293 の 3.4.1） | 0 | 要求行の 400 の根拠（RFC 9112 の 3 章 → 2.2 の SHOULD と 3 章）、obs-fold の扱い（「送ってはならない」 → 「受け手は 400 で拒むか SP に置き換えるか（MUST）」） |
| 4-2 | 21（RFC 9110: 5.3・8.4.1.3・8.6・8.8.3.3・9.3.2・10.1.1・12.5.1・12.5.3・12.5.5・13.1.2・15.4.5・15.5.6・15.5.7・15.5.18、RFC 9111: 4.1・5.2.2.1・5.2.2.4・5.2.2.5・5.2.2.9、RFC 9293: 3.7.4・3.8.6.3） | 5（RFC 9110 の 8.4・8.8.3・12 の導入の文、RFC 9111 の 4.3 と 5.2 の導入の文） | 0 |
| 4-3 | 22（Fetch: 3.3.3・3.3.5・4.8・4.10、RFC 3986 の 3.1〜3.5 の見出し、RFC 6265: 4.1.2.2〜4.1.2.6・5.2.2・8.5、6265bis: 4.1.2.7・4.1.3.1・4.1.3.2・5.2・5.4・5.6.7・5.7・5.8.3、RFC 9110: 5.3・9.2.1） | 8（Fetch の 3.3.2・3.3.6・3.3.7、HTML Standard の 7.1.1・7.1.1.1、RFC 6265 の 4.1.1・4.2・5.3） | 0（記述は原文と合っていた） |
| 4-4 | 32（RFC 9846: 1.3・2・4.2.2・4.3 の表 1・4.3.1・4.3.8・4.4・4.5.1.2・5.1・付録 E、RFC 9525: 2・6.4、RFC 6125: 6.4.4、RFC 6066: 3、RFC 7301: 3.1、RFC 1035: 4.1.1・4.1.4・4.2.1、RFC 9460: 2.4.1、RFC 9499: 6、RFC 9110: 3.7・7.6.3・9.3.6、RFC 9112: 3.2.2・3.2.3、RFC 9931 の 8、RFC 10024: 4.1・4.2・7.1、RFC 9850: 1・1.1・2・2.1） | 0（RFC 9846 は文書が引く節だけ。ほかの章は引いていない） | 0（`Via` の MUST の引用は原文と一語一致。RFC 9112 の 3.2.2「A server MUST accept the absolute-form in requests」も一致） |

合計: 突き合わせた節 98、見ていない 13。HTML Standard の 7.1.1・7.1.1.1 は WHATWG の仕様で、RFC ではないので、今回は開いていない（4-3 の「オリジン」「サイト」の定義の根拠。次の機会に確かめる）。MDN の各ページは、一次情報でないので突き合わせの対象にしていない。

## 4. 見つけたこと（本文に足したもの）

- RFC 9112 は、RFC 9931（2026-03、HTTP/1.1 の Upgrade と CONNECT の安全性）に更新されている（`rfc-index.txt`）。8 章は、CONNECT を断るプロキシサーバは、基になる接続を閉じなければならない（MUST）とする。`lab/proxy.py` は、1 つの要求ごとに接続を閉じ、断る応答に `Connection: close` を付けるので、この規則に反しない。4-1・4-4 の出典に書いた。
- RFC 1035 は多くの RFC に更新されている（`rfc-index` の JSON: RFC 2181・7766・8490 など）。4-4 が引く 4.1.4（圧縮）・4.2.1（512 バイトと TC）の記述は、更新後も本文と合うことを、4-4 が引く範囲で確かめていない（RFC 7766 などの本文は開いていない）。【未確認として本文に足してはいない。次に DNS を扱うときに確かめる】

## 5. 開けなかった文書

- NSS の鍵ログ形式の文書（`https://firefox-source-docs.mozilla.org/security/nss/legacy/key_log_format/index.html`）: 404。RFC 9850 を代わりの一次情報にした。
- RFC の `/info/rfcNNNN` ページ: 状態の欄が JavaScript で組み立てられ、取得した HTML に無かった。JSON と RFC 一覧で代えた。
