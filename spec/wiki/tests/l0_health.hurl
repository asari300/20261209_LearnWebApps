# L0 起動: /healthz と / だけ（契約 README の 3・8）。変数: base（接続先）、framework（/healthz と #fw-name の名前）

GET {{base}}/healthz
HTTP 200
[Asserts]
header "Content-Type" startsWith "application/json"
jsonpath "$.status" == "ok"
jsonpath "$.framework" == "{{framework}}"
jsonpath "$.contract" == "1.1.0"
# 項目はこの 3 つだけ
jsonpath "$.*" count == 3

GET {{base}}/
HTTP 200
[Asserts]
header "Content-Type" startsWith "text/html"
xpath "string(/html/@lang)" == "ja"
# フレームワーク名は <footer> の中の #fw-name
xpath "string(//footer//span[@id='fw-name'])" == "{{framework}}"
xpath "count(//form[@id='search'][@method='get'][@action='/terms']//input[@type='search'][@name='q'])" == 1
xpath "count(//a[@href='/terms'])" >= 1
# 外部の CDN に頼らない
xpath "count(//*[starts-with(@src, 'http') or starts-with(@src, '//') or starts-with(@href, 'http') or starts-with(@href, '//')])" == 0
