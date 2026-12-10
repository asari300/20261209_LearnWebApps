---
ja: "条件付きリクエスト"
en: "Conditional request"
yomi: じょうけんつきりくえすと
aliases: ["条件付き要求", "条件付き GET"]
definition: "手元の版との比較（検証子の一致など）を条件にして、結果が変わる要求。変わっていなければ、本文を送り直さず 304 で済ませられる。"
category: protocol
relations:
  requires: [http]
chapters: [4]
sources:
  - { title: "HTTP 条件付きリクエスト | MDN", url: "https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Conditional_requests", checked: 2026-12-10 }
  - { title: "RFC 9110 HTTP Semantics (13 Conditional Requests)", url: "https://www.rfc-editor.org/rfc/rfc9110.html", checked: 2026-12-10 }
---
