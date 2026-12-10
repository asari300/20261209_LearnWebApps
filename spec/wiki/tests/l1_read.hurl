# L1 読む: 一覧・検索・詳細（JSON と HTML）。seed.test.json の 12 語が入った新しい DB を前提にする（契約 README の 3〜5・8）。
# 期待値のうち、検索の件数と並び・関係の導出は `run.py selftest` が Python のモデルと照合する。
# 並びの確認は、Hurl が配列を直接比べられないので `[i].slug` を 1 つずつ書く。

# ---- JSON の一覧: 12 件、slug の昇順、items は 6 項目だけ
GET {{base}}/api/terms
HTTP 200
[Asserts]
header "Content-Type" startsWith "application/json"
jsonpath "$.total" == 12
jsonpath "$.limit" == 20
jsonpath "$.offset" == 0
jsonpath "$.items" count == 12
jsonpath "$.items[0].slug" == "content-security-policy"
jsonpath "$.items[1].slug" == "cookie"
jsonpath "$.items[2].slug" == "cors"
jsonpath "$.items[3].slug" == "csrf"
jsonpath "$.items[4].slug" == "dns"
jsonpath "$.items[5].slug" == "http"
jsonpath "$.items[6].slug" == "https"
jsonpath "$.items[7].slug" == "ip"
jsonpath "$.items[8].slug" == "same-origin-policy"
jsonpath "$.items[9].slug" == "tcp"
jsonpath "$.items[10].slug" == "tls"
jsonpath "$.items[11].slug" == "xss"
jsonpath "$.items[5].ja" == "HTTP"
jsonpath "$.items[5].en" == "Hypertext Transfer Protocol"
jsonpath "$.items[5].yomi" == "えいちてぃーてぃーぴー"
jsonpath "$.items[5].category" == "protocol"
jsonpath "$.items[5].definition" startsWith "ブラウザーとサーバー"
jsonpath "$.items[5].*" count == 6
jsonpath "$.items[5].aliases" not exists
jsonpath "$.items[5].relations" not exists

# ---- 検索: slug・ja・en・yomi・aliases・definition の部分一致
GET {{base}}/api/terms?q=http
HTTP 200
[Asserts]
jsonpath "$.total" == 5
jsonpath "$.items[0].slug" == "cookie"
jsonpath "$.items[1].slug" == "http"
jsonpath "$.items[2].slug" == "https"
jsonpath "$.items[3].slug" == "tcp"
jsonpath "$.items[4].slug" == "tls"

# ASCII の英字は大文字小文字を区別しない
GET {{base}}/api/terms?q=hTtP
HTTP 200
[Asserts]
jsonpath "$.total" == 5
jsonpath "$.items[0].slug" == "cookie"

# 別名への一致（csrf の別名 XSRF）
GET {{base}}/api/terms?q=xsrf
HTTP 200
[Asserts]
jsonpath "$.total" == 1
jsonpath "$.items[0].slug" == "csrf"

GET {{base}}/api/terms?q=%E3%82%AF%E3%83%83%E3%82%AD%E3%83%BC
HTTP 200
[Asserts]
jsonpath "$.total" == 1
jsonpath "$.items[0].slug" == "cookie"

# 日本語名・読み・定義への一致
GET {{base}}/api/terms?q=%E5%90%8C%E4%B8%80
HTTP 200
[Asserts]
jsonpath "$.total" == 1
jsonpath "$.items[0].slug" == "same-origin-policy"

GET {{base}}/api/terms?q=%E3%81%97%E3%83%BC%E3%81%95%E3%83%BC%E3%81%B5
HTTP 200
[Asserts]
jsonpath "$.total" == 1
jsonpath "$.items[0].slug" == "csrf"

GET {{base}}/api/terms?q=%E3%82%A8%E3%82%B9%E3%82%B1%E3%83%BC%E3%83%97
HTTP 200
[Asserts]
jsonpath "$.total" == 1
jsonpath "$.items[0].slug" == "xss"

# 他の文字は正規化しない（全角の ｈｔｔｐ は一致しない）
GET {{base}}/api/terms?q=%EF%BD%88%EF%BD%94%EF%BD%94%EF%BD%90
HTTP 200
[Asserts]
jsonpath "$.total" == 0

# % と _ は文字として扱う（LIKE のワイルドカードにしない）
GET {{base}}/api/terms?q=%25
HTTP 200
[Asserts]
jsonpath "$.total" == 0
jsonpath "$.items" count == 0

GET {{base}}/api/terms?q=x%25
HTTP 200
[Asserts]
jsonpath "$.total" == 0

GET {{base}}/api/terms?q=_
HTTP 200
[Asserts]
jsonpath "$.total" == 0

GET {{base}}/api/terms?q=h_t
HTTP 200
[Asserts]
jsonpath "$.total" == 0

GET {{base}}/api/terms?q=%5C
HTTP 200
[Asserts]
jsonpath "$.total" == 0

# q が空なら全件
GET {{base}}/api/terms?q=
HTTP 200
[Asserts]
jsonpath "$.total" == 12

# ---- limit と offset
GET {{base}}/api/terms?limit=5&offset=10
HTTP 200
[Asserts]
jsonpath "$.total" == 12
jsonpath "$.limit" == 5
jsonpath "$.offset" == 10
jsonpath "$.items" count == 2
jsonpath "$.items[0].slug" == "tls"
jsonpath "$.items[1].slug" == "xss"

GET {{base}}/api/terms?limit=1
HTTP 200
[Asserts]
jsonpath "$.items" count == 1
jsonpath "$.items[0].slug" == "content-security-policy"
jsonpath "$.total" == 12

GET {{base}}/api/terms?limit=100
HTTP 200
[Asserts]
jsonpath "$.limit" == 100
jsonpath "$.items" count == 12

GET {{base}}/api/terms?offset=100
HTTP 200
[Asserts]
jsonpath "$.items" count == 0
jsonpath "$.total" == 12

# 範囲外は 422（out_of_range）、整数でなければ 422（invalid_type）
GET {{base}}/api/terms?limit=0
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='limit' && @.code=='out_of_range')]" exists

GET {{base}}/api/terms?limit=101
HTTP 422
[Asserts]
jsonpath "$.errors[?(@.field=='limit' && @.code=='out_of_range')]" exists

GET {{base}}/api/terms?offset=-1
HTTP 422
[Asserts]
jsonpath "$.errors[?(@.field=='offset' && @.code=='out_of_range')]" exists

GET {{base}}/api/terms?limit=abc
HTTP 422
[Asserts]
jsonpath "$.errors[?(@.field=='limit' && @.code=='invalid_type')]" exists

GET {{base}}/api/terms?offset=1.5
HTTP 422
[Asserts]
jsonpath "$.errors[?(@.field=='offset' && @.code=='invalid_type')]" exists

# ---- JSON の詳細: 項目 8 個、relations の鍵 8 個（空でも出す）、逆向きは導く
GET {{base}}/api/terms/https
HTTP 200
[Asserts]
header "Content-Type" startsWith "application/json"
jsonpath "$.*" count == 8
jsonpath "$.slug" == "https"
jsonpath "$.ja" == "HTTPS"
jsonpath "$.en" == "HTTP over TLS"
jsonpath "$.yomi" == "えいちてぃーてぃーぴーえす"
jsonpath "$.definition" startsWith "HTTP の通信を TLS で暗号化し"
jsonpath "$.category" == "protocol"
jsonpath "$.aliases" count == 0
jsonpath "$.relations.*" count == 8
jsonpath "$.relations.broader" count == 1
jsonpath "$.relations.broader[0].slug" == "http"
jsonpath "$.relations.broader[0].ja" == "HTTP"
jsonpath "$.relations.broader[0].*" count == 2
jsonpath "$.relations.narrower" count == 0
jsonpath "$.relations.related" count == 0
jsonpath "$.relations.requires" count == 1
jsonpath "$.relations.requires[0].slug" == "tcp"
jsonpath "$.relations.required_by" count == 0
jsonpath "$.relations.alternative" count == 0
jsonpath "$.relations.implements" count == 1
jsonpath "$.relations.implements[0].slug" == "tls"
jsonpath "$.relations.implemented_by" count == 0

# broader の逆（narrower）と、requires の逆（required_by）を導く。配列は slug の昇順
GET {{base}}/api/terms/http
HTTP 200
[Asserts]
jsonpath "$.relations.narrower" count == 2
jsonpath "$.relations.narrower[0].slug" == "cookie"
jsonpath "$.relations.narrower[1].slug" == "https"
jsonpath "$.relations.requires" count == 1
jsonpath "$.relations.requires[0].slug" == "tcp"
jsonpath "$.relations.required_by" count == 0

GET {{base}}/api/terms/tcp
HTTP 200
[Asserts]
jsonpath "$.relations.requires" count == 1
jsonpath "$.relations.requires[0].slug" == "ip"
jsonpath "$.relations.required_by" count == 3
jsonpath "$.relations.required_by[0].slug" == "http"
jsonpath "$.relations.required_by[1].slug" == "https"
jsonpath "$.relations.required_by[2].slug" == "tls"

# implements の逆（implemented_by）
GET {{base}}/api/terms/tls
HTTP 200
[Asserts]
jsonpath "$.relations.implemented_by" count == 1
jsonpath "$.relations.implemented_by[0].slug" == "https"
jsonpath "$.relations.requires[0].slug" == "tcp"

# 対称の関係（related）は、どちらの側からも見える
GET {{base}}/api/terms/xss
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 2
jsonpath "$.relations.related[0].slug" == "content-security-policy"
jsonpath "$.relations.related[1].slug" == "csrf"

GET {{base}}/api/terms/csrf
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 1
jsonpath "$.relations.related[0].slug" == "xss"
jsonpath "$.relations.requires[0].slug" == "cookie"

# 対称の関係（alternative）も、どちらの側からも見える
GET {{base}}/api/terms/cors
HTTP 200
[Asserts]
jsonpath "$.relations.alternative" count == 1
jsonpath "$.relations.alternative[0].slug" == "content-security-policy"
jsonpath "$.relations.requires[0].slug" == "same-origin-policy"

GET {{base}}/api/terms/content-security-policy
HTTP 200
[Asserts]
jsonpath "$.relations.alternative" count == 1
jsonpath "$.relations.alternative[0].slug" == "cors"

GET {{base}}/api/terms/same-origin-policy
HTTP 200
[Asserts]
jsonpath "$.relations.required_by" count == 2
jsonpath "$.relations.required_by[0].slug" == "content-security-policy"
jsonpath "$.relations.required_by[1].slug" == "cors"
jsonpath "$.relations.related" count == 1
jsonpath "$.relations.related[0].slug" == "cookie"

# aliases は昇順（コードポイントの順）。ASCII の "HTTP Cookie" が、かたかなの "クッキー" より前
GET {{base}}/api/terms/cookie
HTTP 200
[Asserts]
jsonpath "$.aliases" count == 2
jsonpath "$.aliases[0]" == "HTTP Cookie"
jsonpath "$.aliases[1]" == "クッキー"
jsonpath "$.relations.broader[0].slug" == "http"
jsonpath "$.relations.required_by[0].slug" == "csrf"

# ---- 404
GET {{base}}/api/terms/no-such-term
HTTP 404
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 404

GET {{base}}/terms/no-such-term
HTTP 404
[Asserts]
header "Content-Type" startsWith "text/html"

# ---- HTML の一覧（20 件ずつ。12 語なので 1 ページに収まる）
GET {{base}}/terms
HTTP 200
[Asserts]
header "Content-Type" startsWith "text/html"
xpath "string(/html/@lang)" == "ja"
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "count(//form[@id='search'][@method='get'][@action='/terms']//input[@type='search'][@name='q'])" == 1
xpath "count(//ul[@id='term-list']/li)" == 12
xpath "count(//ul[@id='term-list']/li/a)" == 12
xpath "string(//ul[@id='term-list']/li[1]/a/@href)" == "/terms/content-security-policy"
xpath "string(//ul[@id='term-list']/li[6]/a/@href)" == "/terms/http"
xpath "string(//ul[@id='term-list']/li[12]/a/@href)" == "/terms/xss"
xpath "string(//p[@id='total'])" matches /(^|\D)12(\D|$)/
xpath "string(//a[@id='new-link']/@href)" == "/terms/new"
xpath "count(//a[@rel='next'])" == 0
xpath "count(//a[@rel='prev'])" == 0

# HTML の検索（別名への一致）
GET {{base}}/terms?q=xsrf
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 1
xpath "string(//ul[@id='term-list']/li[1]/a/@href)" == "/terms/csrf"
xpath "string(//p[@id='total'])" matches /(^|\D)1(\D|$)/

GET {{base}}/terms?q=%25
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 0
xpath "string(//p[@id='total'])" matches /(^|\D)0(\D|$)/

# 最後のページより先は 200 で空の一覧
GET {{base}}/terms?page=2
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 0
xpath "count(//a[@rel='next'])" == 0

# page は 1 から。1 未満と整数でない値は 422
GET {{base}}/terms?page=0
HTTP 422

GET {{base}}/terms?page=-1
HTTP 422

GET {{base}}/terms?page=abc
HTTP 422

# ---- HTML の詳細
GET {{base}}/terms/https
HTTP 200
[Asserts]
header "Content-Type" startsWith "text/html"
xpath "string(/html/@lang)" == "ja"
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "normalize-space(//h1[@id='term-ja'])" == "HTTPS"
xpath "normalize-space(//p[@id='term-en'])" == "HTTP over TLS"
xpath "normalize-space(//p[@id='term-yomi'])" == "えいちてぃーてぃーぴーえす"
xpath "normalize-space(//p[@id='term-category'])" == "protocol"
xpath "normalize-space(//p[@id='term-definition'])" startsWith "HTTP の通信を TLS で暗号化し"
# 別名が無くても ul#term-aliases は出す
xpath "count(//ul[@id='term-aliases'])" == 1
xpath "count(//ul[@id='term-aliases']/li)" == 0
# 関係の ul は 8 個すべて出す（空でも）
xpath "count(//ul[@data-rel])" == 8
xpath "count(//ul[@data-rel='broader'])" == 1
xpath "count(//ul[@data-rel='narrower'])" == 1
xpath "count(//ul[@data-rel='related'])" == 1
xpath "count(//ul[@data-rel='requires'])" == 1
xpath "count(//ul[@data-rel='required_by'])" == 1
xpath "count(//ul[@data-rel='alternative'])" == 1
xpath "count(//ul[@data-rel='implements'])" == 1
xpath "count(//ul[@data-rel='implemented_by'])" == 1
xpath "string(//ul[@data-rel='broader']/li[1]/a/@href)" == "/terms/http"
xpath "string(//ul[@data-rel='requires']/li[1]/a/@href)" == "/terms/tcp"
xpath "string(//ul[@data-rel='implements']/li[1]/a/@href)" == "/terms/tls"
xpath "count(//ul[@data-rel='narrower']/li)" == 0
xpath "string(//a[@id='edit-link']/@href)" == "/terms/https/edit"
# 削除のフォームは CSRF のトークンつき
xpath "count(//form[@id='delete-form'][@method='post'][@action='/terms/https/delete']//input[@data-csrf][@type='hidden'])" == 1

# 逆向きの関係も、画面にリンクで出る
GET {{base}}/terms/http
HTTP 200
[Asserts]
xpath "count(//ul[@data-rel='narrower']/li)" == 2
xpath "string(//ul[@data-rel='narrower']/li[1]/a/@href)" == "/terms/cookie"
xpath "string(//ul[@data-rel='narrower']/li[2]/a/@href)" == "/terms/https"

GET {{base}}/terms/cookie
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-aliases']/li)" == 2
xpath "normalize-space(//ul[@id='term-aliases']/li[1])" == "HTTP Cookie"
xpath "normalize-space(//ul[@id='term-aliases']/li[2])" == "クッキー"
