# L2 書く（失敗する経路）: JSON の 400・404・409・415・422（コード別）と、HTML の 403・404・422（契約 README の 6・7）。
# どの失敗でも、データは増えも変わりもしない（最後に件数と、seed の語が元のままであることを確かめる）。
# 違反が 1 つだけの入力で確かめる（同じ項目の違反は 1 つ以上出してよい）。

# ================ JSON 422: 入力の検証（項目とコードごと）

# slug が無い
POST {{base}}/api/terms
Content-Type: application/json
{"ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='required')]" exists

# slug が null
POST {{base}}/api/terms
Content-Type: application/json
{"slug": null, "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='required')]" exists

# slug が空
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='required')]" exists

# slug が空白だけ
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "   ", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='required')]" exists

# slug が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": 123, "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_type')]" exists

# slug が配列
POST {{base}}/api/terms
Content-Type: application/json
{"slug": ["a"], "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_type')]" exists

# slug に大文字
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "Bad", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug に _
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "bad_slug", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug が - で始まる
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "-a", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug が - で終わる
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "a-", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug に -- 
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "a--b", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug に空白
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "a b", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug が new（/terms/new と重なる）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "new", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='invalid_format')]" exists

# slug が 65 文字
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='slug' && @.code=='too_long')]" exists

# ja が無い
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='ja' && @.code=='required')]" exists

# ja が空白だけ
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "  ", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='ja' && @.code=='required')]" exists

# ja が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": 5, "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='ja' && @.code=='invalid_type')]" exists

# ja が 101 文字（コードポイントで数える）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "あああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='ja' && @.code=='too_long')]" exists

# en が無い
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='en' && @.code=='required')]" exists

# en が空白だけ
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "  ", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='en' && @.code=='required')]" exists

# en が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": 5, "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='en' && @.code=='invalid_type')]" exists

# en が 101 文字（コードポイントで数える）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "あああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='en' && @.code=='too_long')]" exists

# yomi が無い
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='yomi' && @.code=='required')]" exists

# yomi が空白だけ
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "  ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='yomi' && @.code=='required')]" exists

# yomi が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": 5, "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='yomi' && @.code=='invalid_type')]" exists

# yomi が 101 文字（コードポイントで数える）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "あああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああああ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='yomi' && @.code=='too_long')]" exists

# ja が null
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": null, "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='ja' && @.code=='required')]" exists

# definition が無い
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='definition' && @.code=='required')]" exists

# definition が空白だけ
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "   ", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='definition' && @.code=='required')]" exists

# definition が配列
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": [], "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='definition' && @.code=='invalid_type')]" exists

# definition が 501 文字
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='definition' && @.code=='too_long')]" exists

# category が無い
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='category' && @.code=='required')]" exists

# category が空
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": ""}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='category' && @.code=='required')]" exists

# category が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": 5}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='category' && @.code=='invalid_type')]" exists

# category が 11 個に無い
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "nope"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='category' && @.code=='invalid_value')]" exists

# aliases が文字列
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": "x"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases' && @.code=='invalid_type')]" exists

# aliases がオブジェクト
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": {"a": 1}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases' && @.code=='invalid_type')]" exists

# aliases の要素が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": [1]}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases[0]' && @.code=='invalid_type')]" exists

# aliases の要素が空白だけ
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": ["a", "  "]}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases[1]' && @.code=='required')]" exists

# aliases の要素が 101 文字
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": ["a", "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"]}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases[1]' && @.code=='too_long')]" exists

# aliases が 11 個
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": ["a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10"]}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases' && @.code=='too_many')]" exists

# aliases が 11 個（重複をまとめる前の数で数える）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "aliases": ["a", "a", "a", "a", "a", "a", "a", "a", "a", "a", "a"]}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='aliases' && @.code=='too_many')]" exists

# relations が文字列
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": "x"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations' && @.code=='invalid_type')]" exists

# relations が配列
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": []}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations' && @.code=='invalid_type')]" exists

# relations.broader が文字列
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"broader": "http"}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.broader' && @.code=='invalid_type')]" exists

# relations.broader の要素が数
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"broader": [1]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.broader[0]' && @.code=='invalid_type')]" exists

# 存在しない slug
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"broader": ["no-such-term"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.broader[0]' && @.code=='unknown_term')]" exists

# 2 番目が存在しない slug
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"requires": ["tcp", "no-such-term"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.requires[1]' && @.code=='unknown_term')]" exists

# slug の形でない値
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"implements": ["Bad Slug"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.implements[0]' && @.code=='unknown_term')]" exists

# 自分自身（related）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"related": ["x-err"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.related[0]' && @.code=='self_reference')]" exists

# 自分自身（alternative）
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"alternative": ["x-err"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.alternative[0]' && @.code=='self_reference')]" exists

# PUT: ja が無い
PUT {{base}}/api/terms/http
Content-Type: application/json
{"slug": "x-err", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='ja' && @.code=='required')]" exists

# PUT: 自分自身（broader）
PUT {{base}}/api/terms/http
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"broader": ["http"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.broader[0]' && @.code=='self_reference')]" exists

# PUT: 存在しない slug
PUT {{base}}/api/terms/http
Content-Type: application/json
{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol", "relations": {"requires": ["no-such-term"]}}
HTTP 422
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 422
jsonpath "$.errors[?(@.field=='relations.requires[0]' && @.code=='unknown_term')]" exists

# 複数の項目が違反でも、それぞれの項目が errors に出る
POST {{base}}/api/terms
Content-Type: application/json
{"slug": "x-err", "ja": "", "en": "en", "yomi": "よみ", "definition": "d", "category": "nope"}
HTTP 422
[Asserts]
jsonpath "$.errors[?(@.field=='ja' && @.code=='required')]" exists
jsonpath "$.errors[?(@.field=='category' && @.code=='invalid_value')]" exists

# ================ JSON 409: 既にある slug（ほかの違反が無いときだけ。違反があれば 422）

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "http", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 409
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 409
jsonpath "$.errors[?(@.field=='slug' && @.code=='duplicate')]" exists

POST {{base}}/api/terms
Content-Type: application/json
{"slug": "http", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 422
[Asserts]
jsonpath "$.errors[?(@.field=='ja' && @.code=='required')]" exists

# 409 のあとも、既存の語は変わらない
GET {{base}}/api/terms/http
HTTP 200
[Asserts]
jsonpath "$.ja" == "HTTP"

# ================ JSON 400: 本文が JSON として読めない、または JSON のオブジェクトでない

# 途中で切れた JSON
POST {{base}}/api/terms
Content-Type: application/json
`{bad`
HTTP 400
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 400

# 配列
POST {{base}}/api/terms
Content-Type: application/json
[1, 2]
HTTP 400
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 400

# 文字列
POST {{base}}/api/terms
Content-Type: application/json
"str"
HTTP 400
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 400

# null
POST {{base}}/api/terms
Content-Type: application/json
null
HTTP 400
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 400

# 数
POST {{base}}/api/terms
Content-Type: application/json
42
HTTP 400
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 400

# 本文が空
POST {{base}}/api/terms
Content-Type: application/json
HTTP 400

# PUT も同じ
PUT {{base}}/api/terms/http
Content-Type: application/json
`{bad`
HTTP 400

PUT {{base}}/api/terms/http
Content-Type: application/json
[1, 2]
HTTP 400

# ================ JSON 415: Content-Type が application/json でない（L2 の API の CSRF の守り）

# text/plain
POST {{base}}/api/terms
Content-Type: text/plain
`{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}`
HTTP 415
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 415

# フォームの形式
POST {{base}}/api/terms
Content-Type: application/x-www-form-urlencoded
`{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}`
HTTP 415
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 415

# XML
POST {{base}}/api/terms
Content-Type: application/xml
`{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}`
HTTP 415
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.type" == "about:blank"
jsonpath "$.status" == 415

PUT {{base}}/api/terms/http
Content-Type: text/plain
`{"slug": "x-err", "ja": "日", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}`
HTTP 415
[Asserts]
jsonpath "$.status" == 415

# 415 は 400 より先（本文が壊れていても 415）
POST {{base}}/api/terms
Content-Type: text/plain
`{bad`
HTTP 415

# 作られていない
GET {{base}}/api/terms/x-err
HTTP 404

# ================ JSON 404: その slug の語が無い。優先は 404 → 415 → 400 → 422

PUT {{base}}/api/terms/no-such-term
Content-Type: application/json
{"slug": "x-err", "ja": "x", "en": "en", "yomi": "よみ", "definition": "d", "category": "protocol"}
HTTP 404
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.status" == 404

# 404 は 415 より先
PUT {{base}}/api/terms/no-such-term
Content-Type: text/plain
`x`
HTTP 404

# 404 は 400 より先
PUT {{base}}/api/terms/no-such-term
Content-Type: application/json
`{bad`
HTTP 404

# 404 は 422 より先（本文は {} で、必須の項目がすべて無い）
PUT {{base}}/api/terms/no-such-term
Content-Type: application/json
{}
HTTP 404
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.status" == 404

DELETE {{base}}/api/terms/no-such-term
HTTP 404
[Asserts]
header "Content-Type" startsWith "application/problem+json"
jsonpath "$.status" == 404

# ================ HTML 403: CSRF のトークンが無い、または違う。優先は 403 → 404 → 422

GET {{base}}/terms/new
HTTP 200
[Captures]
csrf_name: xpath "string(//input[@data-csrf]/@name)"
csrf_value: xpath "string(//input[@data-csrf]/@value)"

# トークンが無い（本文が空）
POST {{base}}/terms
HTTP 403

# トークンの欄が無い
POST {{base}}/terms
[Form]
slug: x-csrf
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 403

# トークンが違う
POST {{base}}/terms
[Form]
{{csrf_name}}: not-the-token
slug: x-csrf
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 403

# 空のトークン
POST {{base}}/terms
[Form]
{{csrf_name}}:
slug: x-csrf
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 403

# 別のクライアントのトークンでは通らない。Cookie は host ごとなので、{{base_alt}}（localhost）は別のクライアントになる
# （Hurl の Cookie の保管庫は host ごと。127.0.0.1 の Cookie は localhost へ送られない）
# Cookie を持たないクライアントが、{{base}} で取ったトークンを送る
POST {{base_alt}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: x-csrf
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 403

# 別のクライアントが取ったトークン（other_value）を、{{base}} の Cookie を持つクライアントが送る
GET {{base_alt}}/terms/new
HTTP 200
[Captures]
other_value: xpath "string(//input[@data-csrf]/@value)"

POST {{base}}/terms
[Form]
{{csrf_name}}: {{other_value}}
slug: x-csrf
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 403

POST {{base}}/terms/http
[Form]
{{csrf_name}}: {{other_value}}
ja: 書き換え
en: x
yomi: x
definition: x
category: protocol
HTTP 403

POST {{base}}/terms/http/delete
[Form]
{{csrf_name}}: {{other_value}}
HTTP 403

# 逆向き: 別のクライアントが、{{base}} のトークンを送る
POST {{base_alt}}/terms/http/delete
[Form]
{{csrf_name}}: {{csrf_value}}
HTTP 403

GET {{base}}/api/terms/x-csrf
HTTP 404

# 更新と削除も同じ。語は変わらず、消えない
POST {{base}}/terms/http
[Form]
ja: 書き換え
en: x
yomi: x
definition: x
category: protocol
HTTP 403

POST {{base}}/terms/http
[Form]
{{csrf_name}}: not-the-token
ja: 書き換え
en: x
yomi: x
definition: x
category: protocol
HTTP 403

POST {{base}}/terms/http/delete
HTTP 403

POST {{base}}/terms/http/delete
[Form]
{{csrf_name}}: not-the-token
HTTP 403

GET {{base}}/api/terms/http
HTTP 200
[Asserts]
jsonpath "$.ja" == "HTTP"

# 403 は 404 より先（存在しない語でも、トークンが無ければ 403）
POST {{base}}/terms/no-such-term/delete
HTTP 403

POST {{base}}/terms/no-such-term
HTTP 403

# ================ HTML 404: 存在しない語（トークンが正しいとき）

GET {{base}}/terms/no-such-term/edit
HTTP 404
[Asserts]
header "Content-Type" startsWith "text/html"

POST {{base}}/terms/no-such-term/delete
[Form]
{{csrf_name}}: {{csrf_value}}
HTTP 404

POST {{base}}/terms/no-such-term
[Form]
{{csrf_name}}: {{csrf_value}}
ja: x
en: x
yomi: x
definition: x
category: protocol
HTTP 404

# 404 は 422 より先（トークンは正しく、本文が検証に失敗する）
POST {{base}}/terms/no-such-term
[Form]
{{csrf_name}}: {{csrf_value}}
ja:
en:
yomi:
definition:
category: nope
HTTP 404

# ================ HTML 422: 入力を残したフォームを再表示し、#errors に項目とコードを出す

# 3 つの違反を同時に。入力した値は、フォームに残る（definition の <script> もエスケープされる）
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: Bad Slug
ja:
en: Entered English
yomi: よみ
aliases: a, b
definition: <script>x</script>
category: nope
broader: http
HTTP 422
[Asserts]
header "Content-Type" startsWith "text/html"
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "count(//ul[@id='errors'])" == 1
xpath "count(//ul[@id='errors']/li[@data-field='slug'][@data-code='invalid_format'])" == 1
xpath "count(//ul[@id='errors']/li[@data-field='ja'][@data-code='required'])" == 1
xpath "count(//ul[@id='errors']/li[@data-field='category'][@data-code='invalid_value'])" == 1
xpath "count(//form[@id='term-form'][@method='post'])" == 1
xpath "count(//form[@id='term-form']//input[@data-csrf][@type='hidden'])" == 1
xpath "string(//input[@name='slug']/@value)" == "Bad Slug"
xpath "string(//input[@name='ja']/@value)" == ""
xpath "string(//input[@name='en']/@value)" == "Entered English"
xpath "string(//input[@name='yomi']/@value)" == "よみ"
xpath "string(//input[@name='aliases']/@value)" == "a, b"
xpath "string(//input[@name='broader']/@value)" == "http"
xpath "string(//textarea[@name='definition'])" == "<script>x</script>"
xpath "count(//script)" == 0

# 属性の中の " は、値を閉じない（入力欄の値が元の文字列と同じで、属性も要素も増えない）
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: " autofocus onfocus="x
ja: " autofocus onfocus="x
en: "><b>
yomi: " onclick="y
aliases: " onmouseover="z
definition: "><b>x</b>
category: nope
broader: " autofocus onfocus="x
HTTP 422
[Asserts]
xpath "string(//input[@name='slug']/@value)" == "\" autofocus onfocus=\"x"
xpath "string(//input[@name='ja']/@value)" == "\" autofocus onfocus=\"x"
xpath "string(//input[@name='en']/@value)" == "\"><b>"
xpath "string(//input[@name='yomi']/@value)" == "\" onclick=\"y"
xpath "string(//input[@name='aliases']/@value)" == "\" onmouseover=\"z"
xpath "string(//input[@name='broader']/@value)" == "\" autofocus onfocus=\"x"
xpath "string(//textarea[@name='definition'])" == "\"><b>x</b>"
xpath "count(//b)" == 0
xpath "count(//*[@autofocus or @onfocus or @onclick or @onmouseover])" == 0

# 更新の 422 でも同じ
POST {{base}}/terms/http
[Form]
{{csrf_name}}: {{csrf_value}}
ja: " autofocus onfocus="x
en: "><b>
yomi: " onclick="y
aliases: " onmouseover="z
definition: "><b>x</b>
category: nope
HTTP 422
[Asserts]
xpath "string(//input[@name='ja']/@value)" == "\" autofocus onfocus=\"x"
xpath "string(//input[@name='en']/@value)" == "\"><b>"
xpath "string(//input[@name='yomi']/@value)" == "\" onclick=\"y"
xpath "string(//input[@name='aliases']/@value)" == "\" onmouseover=\"z"
xpath "string(//textarea[@name='definition'])" == "\"><b>x</b>"
xpath "count(//b)" == 0
xpath "count(//*[@autofocus or @onfocus or @onclick or @onmouseover])" == 0

# 既にある slug は 409 でなく 422（duplicate）
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: http
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 422
[Asserts]
xpath "count(//ul[@id='errors']/li[@data-field='slug'][@data-code='duplicate'])" == 1
xpath "string(//input[@name='slug']/@value)" == "http"

POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: new
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 422
[Asserts]
xpath "count(//ul[@id='errors']/li[@data-field='slug'][@data-code='invalid_format'])" == 1

POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
HTTP 422
[Asserts]
xpath "count(//ul[@id='errors']/li[@data-field='slug'][@data-code='required'])" == 1

# 関係: 2 番目の要素の道筋は relations.broader[1]。自分自身は self_reference
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: x-self
ja: 日
en: en
yomi: よみ
definition: d
category: protocol
broader: http, no-such-term
related: x-self
HTTP 422
[Asserts]
xpath "count(//ul[@id='errors']/li[@data-field='relations.broader[1]'][@data-code='unknown_term'])" == 1
xpath "count(//ul[@id='errors']/li[@data-field='relations.related[0]'][@data-code='self_reference'])" == 1

# 別名が 11 個
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: x-many
ja: 日
en: en
yomi: よみ
aliases: a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11
definition: d
category: protocol
HTTP 422
[Asserts]
xpath "count(//ul[@id='errors']/li[@data-field='aliases'][@data-code='too_many'])" == 1

# 長すぎる値
POST {{base}}/terms
[Form]
{{csrf_name}}: {{csrf_value}}
slug: x-long
ja: 日
en: en
yomi: よみ
definition: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
category: protocol
HTTP 422
[Asserts]
xpath "count(//ul[@id='errors']/li[@data-field='definition'][@data-code='too_long'])" == 1

# 更新の 422: 編集のフォームを出し直す（slug の入力は無い）。語は変わらない
POST {{base}}/terms/http
[Form]
{{csrf_name}}: {{csrf_value}}
ja:
en: x
yomi: x
definition: x
category: protocol
HTTP 422
[Asserts]
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "count(//ul[@id='errors']/li[@data-field='ja'][@data-code='required'])" == 1
xpath "count(//form[@id='term-form']//input[@name='slug'])" == 0
xpath "string(//input[@name='en']/@value)" == "x"

# ================ 後始末の確認: 失敗した要求は、何も作らず何も変えない

GET {{base}}/api/terms
HTTP 200
[Asserts]
jsonpath "$.total" == 12

GET {{base}}/api/terms/http
HTTP 200
[Asserts]
jsonpath "$.ja" == "HTTP"
jsonpath "$.relations.narrower" count == 2
jsonpath "$.relations.requires[0].slug" == "tcp"
