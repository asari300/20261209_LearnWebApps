---
ja: "HPACK"
en: "HPACK"
yomi: えいちぱっく
aliases: []
definition: "HTTP/2 のヘッダー圧縮の形式。仕様が決めた静的な表と、接続ごとに育つ動的な表の番号でヘッダーを指し、文字列はハフマン符号でも縮められる。"
category: protocol
relations:
  requires: [http-header]
  related: [http-2]
  alternative: [qpack]
chapters: [4]
sources:
  - { title: "RFC 7541 HPACK: Header Compression for HTTP/2 (1, 2, 5)", url: "https://www.rfc-editor.org/rfc/rfc7541.txt", checked: 2026-12-23 }
---
