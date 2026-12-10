---
ja: "HTTP request smuggling"
en: "HTTP request smuggling"
yomi: えいちてぃーてぃーぴーりくえすとすまぐりんぐ
aliases: ["リクエストスマグリング", "要求の密輸"]
definition: "経路の途中の装置と末端のサーバーで、メッセージの切れ目の解釈が食い違うことを使い、検査をすり抜ける別の要求を紛れ込ませる攻撃。"
category: security
relations:
  requires: [http-1-1]
  related: [content-length, chunked-transfer-coding]
chapters: [4, 13]
sources:
  - { title: "RFC 9112 HTTP/1.1 (11.2 Request Smuggling)", url: "https://www.rfc-editor.org/rfc/rfc9112.html", checked: 2026-12-10 }
---
