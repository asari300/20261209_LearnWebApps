---
ja: "UDP"
en: "User Datagram Protocol"
yomi: ゆーでぃーぴー
aliases: ["ユーザーデータグラムプロトコル"]
definition: "IP の上で、データをデータグラムの単位で送る、仕組みを最小限にしたトランスポートのプロトコル。届くことと、重複しないことは保証しない。"
category: protocol
relations:
  requires: [ip]
  related: [socket]
  alternative: [tcp]
chapters: [4]
sources:
  - { title: "RFC 768 User Datagram Protocol (Introduction)", url: "https://www.rfc-editor.org/rfc/rfc768", checked: 2026-12-23 }
---
