# L2 書く（成功する経路）: JSON の作成・置き換え・削除、HTML のフォーム、エスケープ、ページ送り（契約 README の 4.1・6・8）。
# 作ったデータは、それぞれ最後に消す（seed の 12 語は変えない）。ここで使う slug は x- と zz- で始める。
# 注意: Hurl の [Form] の値は、# から先がコメントになる。値に # を書かない。

# ================ JSON: 作成（201 と Location）
POST {{base}}/api/terms
Content-Type: application/json
{
  "slug": "x-http2",
  "ja": "HTTP/2",
  "en": "HTTP/2",
  "yomi": "えいちてぃーてぃーぴーつー",
  "aliases": ["h2", "a", "h2"],
  "definition": "1 本の TCP 接続でストリームを多重化する、HTTP の版。",
  "category": "protocol",
  "relations": {"broader": ["http", "http"], "requires": ["tcp"], "related": ["xss"], "alternative": ["cors"], "implements": ["tls"]},
  "extra": "未知のフィールドは無視する"
}
HTTP 201
[Asserts]
header "Location" matches /^(https?:\/\/[^\/]+)?\/api\/terms\/x-http2$/
header "Content-Type" startsWith "application/json"
jsonpath "$.slug" == "x-http2"
jsonpath "$.*" count == 8
jsonpath "$.category" == "protocol"
# aliases は重複を 1 つにまとめ、昇順
jsonpath "$.aliases" count == 2
jsonpath "$.aliases[0]" == "a"
jsonpath "$.aliases[1]" == "h2"
jsonpath "$.relations.*" count == 8
jsonpath "$.relations.broader" count == 1
jsonpath "$.relations.broader[0].slug" == "http"
jsonpath "$.relations.broader[0].ja" == "HTTP"
jsonpath "$.relations.requires[0].slug" == "tcp"
jsonpath "$.relations.related[0].slug" == "xss"
jsonpath "$.relations.alternative[0].slug" == "cors"
jsonpath "$.relations.implements[0].slug" == "tls"
jsonpath "$.relations.narrower" count == 0

# 作った語は GET で読め、他の語の側にも逆向きと対称の関係が現れる
GET {{base}}/api/terms/x-http2
HTTP 200
[Asserts]
jsonpath "$.ja" == "HTTP/2"

GET {{base}}/api/terms/http
HTTP 200
[Asserts]
jsonpath "$.relations.narrower" count == 3
jsonpath "$.relations.narrower[2].slug" == "x-http2"

GET {{base}}/api/terms/tcp
HTTP 200
[Asserts]
jsonpath "$.relations.required_by" count == 4
jsonpath "$.relations.required_by[3].slug" == "x-http2"

GET {{base}}/api/terms/xss
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 3
jsonpath "$.relations.related[2].slug" == "x-http2"

GET {{base}}/api/terms/cors
HTTP 200
[Asserts]
jsonpath "$.relations.alternative" count == 2
jsonpath "$.relations.alternative[1].slug" == "x-http2"

GET {{base}}/api/terms/tls
HTTP 200
[Asserts]
jsonpath "$.relations.implemented_by" count == 2
jsonpath "$.relations.implemented_by[1].slug" == "x-http2"

# 一覧にも出る（slug の昇順で、x-http2 は xss の前）
GET {{base}}/api/terms?q=x-http2
HTTP 200
[Asserts]
jsonpath "$.total" == 1
jsonpath "$.items[0].slug" == "x-http2"

# ================ JSON: 置き換え（200）。本文の slug は無視。逆向きの鍵（narrower）も無視
PUT {{base}}/api/terms/x-http2
Content-Type: application/json
{
  "slug": "NOT A VALID SLUG",
  "ja": "HTTP/2（改）",
  "en": "HTTP/2 revised",
  "yomi": "かい",
  "aliases": ["z"],
  "definition": "置き換えたあとの定義。",
  "category": "infrastructure",
  "relations": {"broader": ["https"], "narrower": ["no-such-term"]}
}
HTTP 200
[Asserts]
header "Content-Type" startsWith "application/json"
jsonpath "$.slug" == "x-http2"
jsonpath "$.ja" == "HTTP/2（改）"
jsonpath "$.category" == "infrastructure"
jsonpath "$.aliases" count == 1
jsonpath "$.aliases[0]" == "z"
jsonpath "$.relations.broader" count == 1
jsonpath "$.relations.broader[0].slug" == "https"
jsonpath "$.relations.requires" count == 0
jsonpath "$.relations.related" count == 0
jsonpath "$.relations.alternative" count == 0
jsonpath "$.relations.implements" count == 0
jsonpath "$.relations.narrower" count == 0

# slug は変わらない（本文の slug で別の語は作られない）
GET {{base}}/api/terms/not-a-valid-slug
HTTP 404

# 置き換えで消えた関係は、相手の側からも消える
GET {{base}}/api/terms/xss
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 2

GET {{base}}/api/terms/https
HTTP 200
[Asserts]
jsonpath "$.relations.narrower" count == 1
jsonpath "$.relations.narrower[0].slug" == "x-http2"

# ================ 対称の関係の置き換え: この語を含む組をすべて入れ替える（相手の側から入れた組も消える）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-a", "ja": "A", "en": "A", "yomi": "a", "definition": "A の定義。", "category": "protocol"}
HTTP 201

# x-b の側から x-a への related を入れる
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-b", "ja": "B", "en": "B", "yomi": "b", "definition": "B の定義。", "category": "protocol", "relations": {"related": ["x-a"], "alternative": ["x-a"]}}
HTTP 201
[Asserts]
jsonpath "$.relations.related[0].slug" == "x-a"
jsonpath "$.relations.alternative[0].slug" == "x-a"

# x-c は x-a を broader にする（向きのある関係。x-a から見ると narrower）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-c", "ja": "C", "en": "C", "yomi": "c", "definition": "C の定義。", "category": "protocol", "relations": {"broader": ["x-a"]}}
HTTP 201

GET {{base}}/api/terms/x-a
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 1
jsonpath "$.relations.related[0].slug" == "x-b"
jsonpath "$.relations.alternative[0].slug" == "x-b"
jsonpath "$.relations.narrower[0].slug" == "x-c"

# x-a を、関係なしで置き換える。related・alternative は相手の側から入れた組も消え、narrower（x-c から入ってくる行）は残る
PUT {{base}}/api/terms/x-a
Content-Type: application/json
{"ja": "A2", "en": "A2", "yomi": "a", "definition": "A の定義。", "category": "protocol"}
HTTP 200
[Asserts]
jsonpath "$.ja" == "A2"
jsonpath "$.relations.related" count == 0
jsonpath "$.relations.alternative" count == 0
jsonpath "$.relations.narrower" count == 1
jsonpath "$.relations.narrower[0].slug" == "x-c"

GET {{base}}/api/terms/x-b
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 0
jsonpath "$.relations.alternative" count == 0

# 今度は x-a の側から related を入れる。x-b の側にも現れ、要求の related と応答の related は同じ集合
PUT {{base}}/api/terms/x-a
Content-Type: application/json
{"ja": "A2", "en": "A2", "yomi": "a", "definition": "A の定義。", "category": "protocol", "relations": {"related": ["x-b", "x-c"], "alternative": ["x-c"]}}
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 2
jsonpath "$.relations.related[0].slug" == "x-b"
jsonpath "$.relations.related[1].slug" == "x-c"
jsonpath "$.relations.alternative[0].slug" == "x-c"

GET {{base}}/api/terms/x-b
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 1
jsonpath "$.relations.related[0].slug" == "x-a"

# x-b を、x-c だけを related にして置き換える。x-a との組は消える
PUT {{base}}/api/terms/x-b
Content-Type: application/json
{"ja": "B", "en": "B", "yomi": "b", "definition": "B の定義。", "category": "protocol", "relations": {"related": ["x-c"]}}
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 1
jsonpath "$.relations.related[0].slug" == "x-c"

GET {{base}}/api/terms/x-a
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 1
jsonpath "$.relations.related[0].slug" == "x-c"

# ================ JSON: 削除（204）。その語を含む関係も消える
DELETE {{base}}/api/terms/x-c
HTTP 204

GET {{base}}/api/terms/x-c
HTTP 404

GET {{base}}/api/terms/x-a
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 0
jsonpath "$.relations.alternative" count == 0
jsonpath "$.relations.narrower" count == 0

DELETE {{base}}/api/terms/x-c
HTTP 404

DELETE {{base}}/api/terms/x-a
HTTP 204

DELETE {{base}}/api/terms/x-b
HTTP 204

DELETE {{base}}/api/terms/x-http2
HTTP 204

# 消したあとの seed の語は元のまま
GET {{base}}/api/terms/http
HTTP 200
[Asserts]
jsonpath "$.relations.narrower" count == 2

GET {{base}}/api/terms/xss
HTTP 200
[Asserts]
jsonpath "$.relations.related" count == 2

GET {{base}}/api/terms
HTTP 200
[Asserts]
jsonpath "$.total" == 12

# ================ JSON: 最小の本文（aliases と relations は省略）、Content-Type の付加（charset）、未知の関係の鍵、境界の長さ
POST {{base}}/api/terms
Content-Type: application/json; charset=utf-8
{"slug": "x-min", "ja": "最小", "en": "min", "yomi": "さいしょう", "definition": "d", "category": "semantics", "relations": {"narrower": ["no-such-term"], "required_by": []}}
HTTP 201
[Asserts]
jsonpath "$.aliases" count == 0
jsonpath "$.relations.narrower" count == 0

DELETE {{base}}/api/terms/x-min
HTTP 204

# slug は 64 文字まで（64 文字の slug を作れる）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "a123456789-123456789-123456789-123456789-123456789-123456789-123", "ja": "長", "en": "long", "yomi": "ながい", "definition": "d", "category": "hardware"}
HTTP 201

DELETE {{base}}/api/terms/a123456789-123456789-123456789-123456789-123456789-123456789-123
HTTP 204

# 上限ちょうどは受け付ける（ja・en・yomi が 100 字、別名が 10 個で各 100 字、definition が 500 字。長さは多バイトの字の数）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-max", "ja": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "en": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "yomi": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "aliases": ["アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア0", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア1", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア2", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア3", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア4", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア5", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア6", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア7", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア8", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア9"], "definition": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "category": "hardware"}
HTTP 201
[Asserts]
jsonpath "$.ja" matches /^あ{100}$/
jsonpath "$.en" matches /^あ{100}$/
jsonpath "$.yomi" matches /^あ{100}$/
jsonpath "$.definition" matches /^あ{500}$/
jsonpath "$.aliases" count == 10
jsonpath "$.aliases[0]" matches /^ア{99}0$/
jsonpath "$.aliases[9]" matches /^ア{99}9$/

PUT {{base}}/api/terms/x-max
Content-Type: application/json
{"slug": "x-max", "ja": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "en": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "yomi": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "aliases": ["アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア0", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア1", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア2", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア3", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア4", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア5", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア6", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア7", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア8", "アアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアアア9"], "definition": "ああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "category": "hardware"}
HTTP 200
[Asserts]
jsonpath "$.definition" matches /^あ{500}$/
jsonpath "$.aliases" count == 10

DELETE {{base}}/api/terms/x-max
HTTP 204

# ================ HTML: 書き込みの入口（L2 の要素。L0・L1 の実装は出さなくてよい）
GET {{base}}/
HTTP 200
[Asserts]
xpath "string(//a[@id='new-link']/@href)" == "/terms/new"

GET {{base}}/terms
HTTP 200
[Asserts]
xpath "string(//a[@id='new-link']/@href)" == "/terms/new"

GET {{base}}/terms/https
HTTP 200
[Asserts]
xpath "string(//a[@id='edit-link']/@href)" == "/terms/https/edit"
xpath "count(//form[@id='delete-form'][@method='post'][@action='/terms/https/delete']//input[@data-csrf][@type='hidden'])" == 1

# ================ HTML: フォームで作る（CSRF のトークンを取り出して送る。成功は 303）
GET {{base}}/terms/new
HTTP 200
[Captures]
csrf_name: xpath "string(//input[@data-csrf]/@name)"
csrf_value: xpath "string(//input[@data-csrf]/@value)"
[Asserts]
header "Content-Type" startsWith "text/html"
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "count(//form[@id='term-form'][@method='post'])" == 1
xpath "count(//form[@id='term-form']//input[@data-csrf][@type='hidden'])" == 1
xpath "string-length(//input[@data-csrf]/@value) > 0" == true
xpath "count(//form[@id='term-form']//input[@name='slug'])" == 1
xpath "count(//form[@id='term-form']//input[@name='ja'])" == 1
xpath "count(//form[@id='term-form']//input[@name='en'])" == 1
xpath "count(//form[@id='term-form']//input[@name='yomi'])" == 1
xpath "count(//form[@id='term-form']//input[@name='aliases'])" == 1
xpath "count(//form[@id='term-form']//textarea[@name='definition'])" == 1
xpath "count(//form[@id='term-form']//select[@name='category']/option)" == 11
xpath "count(//form[@id='term-form']//input[@name='broader'])" == 1
xpath "count(//form[@id='term-form']//input[@name='related'])" == 1
xpath "count(//form[@id='term-form']//input[@name='requires'])" == 1
xpath "count(//form[@id='term-form']//input[@name='alternative'])" == 1
xpath "count(//form[@id='term-form']//input[@name='implements'])" == 1

# aliases と関係は、カンマ区切りの 1 行。各要素の前後の空白を削り、空の要素は捨てる
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: x-form
ja: フォーム
en: Form
yomi: ふぉーむ
aliases:  b ,, a ,
definition: フォームで作った語。
category: security
broader: http , 
related: xss, csrf
requires: tcp
HTTP 303
[Asserts]
header "Location" matches /^(https?:\/\/[^\/]+)?\/terms\/x-form$/

GET {{base}}/terms/x-form
HTTP 200
[Asserts]
xpath "normalize-space(//h1[@id='term-ja'])" == "フォーム"
xpath "normalize-space(//p[@id='term-category'])" == "security"
xpath "count(//ul[@id='term-aliases']/li)" == 2
xpath "normalize-space(//ul[@id='term-aliases']/li[1])" == "a"
xpath "normalize-space(//ul[@id='term-aliases']/li[2])" == "b"
xpath "count(//ul[@data-rel='broader']/li)" == 1
xpath "string(//ul[@data-rel='broader']/li[1]/a/@href)" == "/terms/http"
xpath "count(//ul[@data-rel='related']/li)" == 2
xpath "string(//ul[@data-rel='requires']/li[1]/a/@href)" == "/terms/tcp"

GET {{base}}/api/terms/x-form
HTTP 200
[Asserts]
jsonpath "$.relations.related[0].slug" == "csrf"
jsonpath "$.relations.related[1].slug" == "xss"

# ================ HTML: 編集（slug は表示するだけで入力を持たない）と更新（303）
GET {{base}}/terms/x-form/edit
HTTP 200
[Captures]
csrf_name: xpath "string(//input[@data-csrf]/@name)"
csrf_value: xpath "string(//input[@data-csrf]/@value)"
[Asserts]
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "count(//form[@id='term-form'][@method='post'])" == 1
xpath "count(//form[@id='term-form']//input[@name='slug'])" == 0
xpath "string(//input[@name='ja']/@value)" == "フォーム"
xpath "string(//input[@name='en']/@value)" == "Form"
xpath "string(//input[@name='yomi']/@value)" == "ふぉーむ"
xpath "normalize-space(//textarea[@name='definition'])" == "フォームで作った語。"
xpath "string(//select[@name='category']/option[@selected]/@value)" == "security"
xpath "string(//input[@name='aliases']/@value)" contains "a"
xpath "string(//input[@name='aliases']/@value)" contains "b"
xpath "string(//input[@name='broader']/@value)" contains "http"

# 本文の slug は無視する
POST {{base}}/terms/x-form
[Form]
{{csrf_name}}: {{csrf_value}}
slug: other-slug
ja: フォーム2
en: Form2
yomi: ふぉーむ
aliases:
definition: 更新した。
category: protocol
HTTP 303
[Asserts]
header "Location" matches /^(https?:\/\/[^\/]+)?\/terms\/x-form$/

GET {{base}}/terms/x-form
HTTP 200
[Asserts]
xpath "normalize-space(//h1[@id='term-ja'])" == "フォーム2"
xpath "normalize-space(//p[@id='term-category'])" == "protocol"
xpath "count(//ul[@id='term-aliases']/li)" == 0
xpath "count(//ul[@data-rel='broader']/li)" == 0
xpath "count(//ul[@data-rel='related']/li)" == 0

GET {{base}}/terms/other-slug
HTTP 404

# ================ HTML: 削除（303 で /terms へ）
GET {{base}}/terms/x-form
HTTP 200
[Captures]
csrf_name: xpath "string(//form[@id='delete-form']//input[@data-csrf]/@name)"
csrf_value: xpath "string(//form[@id='delete-form']//input[@data-csrf]/@value)"

POST {{base}}/terms/x-form/delete
[Form]
{{csrf_name}}: {{csrf_value}}
HTTP 303
[Asserts]
header "Location" matches /^(https?:\/\/[^\/]+)?\/terms$/

GET {{base}}/terms/x-form
HTTP 404

# ================ エスケープ: definition の <script> は、画面では &lt;script&gt; になり、要素にならない
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-xss", "ja": "<b>太字</b>", "en": "Escape", "yomi": "えすけーぷ", "definition": "<script>x</script>", "category": "security"}
HTTP 201
[Asserts]
jsonpath "$.definition" == "<script>x</script>"

GET {{base}}/terms/x-xss
HTTP 200
[Asserts]
body contains "&lt;script&gt;x&lt;/script&gt;"
xpath "count(//script)" == 0
xpath "count(//b)" == 0
xpath "string(//p[@id='term-definition'])" == "<script>x</script>"
xpath "string(//h1[@id='term-ja'])" == "<b>太字</b>"

GET {{base}}/terms?q=x-xss
HTTP 200
[Asserts]
xpath "count(//script)" == 0
xpath "count(//b)" == 0

GET {{base}}/terms/x-xss/edit
HTTP 200
[Asserts]
xpath "count(//script)" == 0
xpath "string(//textarea[@name='definition'])" matches /<script>x<\/script>/
xpath "string(//input[@name='ja']/@value)" == "<b>太字</b>"

DELETE {{base}}/api/terms/x-xss
HTTP 204

# ================ エスケープ（属性）: " を含む値は、入力欄の value を閉じない。属性も要素も増えない
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-attr", "ja": "\" autofocus onfocus=\"x", "en": "\"><b>", "yomi": "\" onclick=\"y", "aliases": ["\" onmouseover=\"z"], "definition": "\"><b>x</b>", "category": "security"}
HTTP 201

GET {{base}}/terms/x-attr/edit
HTTP 200
[Asserts]
xpath "string(//input[@name='ja']/@value)" == "\" autofocus onfocus=\"x"
xpath "string(//input[@name='en']/@value)" == "\"><b>"
xpath "string(//input[@name='yomi']/@value)" == "\" onclick=\"y"
xpath "string(//input[@name='aliases']/@value)" == "\" onmouseover=\"z"
xpath "string(//textarea[@name='definition'])" == "\"><b>x</b>"
xpath "count(//b)" == 0
xpath "count(//*[@autofocus or @onfocus or @onclick or @onmouseover])" == 0

GET {{base}}/terms/x-attr
HTTP 200
[Asserts]
xpath "string(//h1[@id='term-ja'])" == "\" autofocus onfocus=\"x"
xpath "string(//p[@id='term-definition'])" == "\"><b>x</b>"
xpath "count(//b)" == 0
xpath "count(//*[@autofocus or @onfocus or @onclick or @onmouseover])" == 0

DELETE {{base}}/api/terms/x-attr
HTTP 204

# ================ ページ送り（20 件ずつ）: zz-01〜zz-21 の 21 語を作り、q=zz- で 2 ページに分ける

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-01", "ja": "ページ 01", "en": "Page 01", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-02", "ja": "ページ 02", "en": "Page 02", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-03", "ja": "ページ 03", "en": "Page 03", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-04", "ja": "ページ 04", "en": "Page 04", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-05", "ja": "ページ 05", "en": "Page 05", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-06", "ja": "ページ 06", "en": "Page 06", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-07", "ja": "ページ 07", "en": "Page 07", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-08", "ja": "ページ 08", "en": "Page 08", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-09", "ja": "ページ 09", "en": "Page 09", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-10", "ja": "ページ 10", "en": "Page 10", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-11", "ja": "ページ 11", "en": "Page 11", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-12", "ja": "ページ 12", "en": "Page 12", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-13", "ja": "ページ 13", "en": "Page 13", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-14", "ja": "ページ 14", "en": "Page 14", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-15", "ja": "ページ 15", "en": "Page 15", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-16", "ja": "ページ 16", "en": "Page 16", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-17", "ja": "ページ 17", "en": "Page 17", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-18", "ja": "ページ 18", "en": "Page 18", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-19", "ja": "ページ 19", "en": "Page 19", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-20", "ja": "ページ 20", "en": "Page 20", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "zz-21", "ja": "ページ 21", "en": "Page 21", "yomi": "ぺーじ", "definition": "ページ送りの試験。", "category": "dev-process"}
HTTP 201

GET {{base}}/terms?q=zz-
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 20
xpath "string(//ul[@id='term-list']/li[1]/a/@href)" == "/terms/zz-01"
xpath "string(//ul[@id='term-list']/li[20]/a/@href)" == "/terms/zz-20"
xpath "string(//p[@id='total'])" matches /(^|\D)21(\D|$)/
xpath "count(//a[@rel='prev'])" == 0
xpath "count(//a[@rel='next'])" == 1
# 次のページへの URL は、q と page を保つ
xpath "string(//a[@rel='next']/@href)" contains "q=zz-"
xpath "string(//a[@rel='next']/@href)" contains "page=2"

GET {{base}}/terms?q=zz-&page=2
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 1
xpath "string(//ul[@id='term-list']/li[1]/a/@href)" == "/terms/zz-21"
xpath "string(//p[@id='total'])" matches /(^|\D)21(\D|$)/
xpath "count(//a[@rel='next'])" == 0
xpath "count(//a[@rel='prev'])" == 1
xpath "string(//a[@rel='prev']/@href)" contains "q=zz-"

GET {{base}}/terms?q=zz-&page=3
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 0

# q なしでも 12 + 21 = 33 語で 2 ページ
GET {{base}}/terms
HTTP 200
[Asserts]
xpath "count(//ul[@id='term-list']/li)" == 20
xpath "count(//a[@rel='next'])" == 1

# JSON の offset でも同じ 21 件
GET {{base}}/api/terms?q=zz-&limit=20&offset=20
HTTP 200
[Asserts]
jsonpath "$.total" == 21
jsonpath "$.items" count == 1
jsonpath "$.items[0].slug" == "zz-21"

DELETE {{base}}/api/terms/zz-01
HTTP 204

DELETE {{base}}/api/terms/zz-02
HTTP 204

DELETE {{base}}/api/terms/zz-03
HTTP 204

DELETE {{base}}/api/terms/zz-04
HTTP 204

DELETE {{base}}/api/terms/zz-05
HTTP 204

DELETE {{base}}/api/terms/zz-06
HTTP 204

DELETE {{base}}/api/terms/zz-07
HTTP 204

DELETE {{base}}/api/terms/zz-08
HTTP 204

DELETE {{base}}/api/terms/zz-09
HTTP 204

DELETE {{base}}/api/terms/zz-10
HTTP 204

DELETE {{base}}/api/terms/zz-11
HTTP 204

DELETE {{base}}/api/terms/zz-12
HTTP 204

DELETE {{base}}/api/terms/zz-13
HTTP 204

DELETE {{base}}/api/terms/zz-14
HTTP 204

DELETE {{base}}/api/terms/zz-15
HTTP 204

DELETE {{base}}/api/terms/zz-16
HTTP 204

DELETE {{base}}/api/terms/zz-17
HTTP 204

DELETE {{base}}/api/terms/zz-18
HTTP 204

DELETE {{base}}/api/terms/zz-19
HTTP 204

DELETE {{base}}/api/terms/zz-20
HTTP 204

DELETE {{base}}/api/terms/zz-21
HTTP 204

GET {{base}}/api/terms
HTTP 200
[Asserts]
jsonpath "$.total" == 12
