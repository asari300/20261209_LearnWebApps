---
ja: "持続的接続"
en: "Persistent connection"
yomi: じぞくてきせつぞく
aliases: ["持続接続", "持続的なコネクション", "キープアライブ接続", "keep-alive"]
definition: "1 回の要求と応答で閉じず、同じ接続をしばらく開けておいて、複数の要求に使い回す形。接続を作り直す時間を省ける。"
category: protocol
relations:
  broader: [http-1-1]
  requires: [tcp]
chapters: [4]
sources:
  - { title: "RFC 9112 HTTP/1.1 (9.3 Persistence)", url: "https://www.rfc-editor.org/rfc/rfc9112.html", checked: 2026-12-10 }
  - { title: "HTTP/1.x のコネクション管理 | MDN", url: "https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Connection_management_in_HTTP_1.x", checked: 2026-12-10 }
---
