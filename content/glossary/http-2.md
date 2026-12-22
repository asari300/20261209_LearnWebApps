---
ja: "HTTP/2"
en: "HTTP/2"
yomi: えいちてぃーてぃーぴーに
aliases: ["h2"]
definition: "1 本の TCP 接続の上で、要求と応答をバイナリのフレームに分け、複数のストリームを同時に進める HTTP の版。ヘッダーは圧縮して送る。"
category: protocol
relations:
  broader: [http]
  requires: [tcp, alpn]
  alternative: [http-3]
chapters: [4]
sources:
  - { title: "RFC 9113 HTTP/2 (3, 4, 5)", url: "https://www.rfc-editor.org/rfc/rfc9113.txt", checked: 2026-12-23 }
---
