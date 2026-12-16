"""手元だけの DNS の応答役（4.4。標準ライブラリだけ）。127.0.0.1 の UDP で、決まった名前に決まった応答を返す。外へは出ない。

    python3 -I lab/dns_fake.py --port 5353
    python3 -I lab/dns_query.py www.example.com A --server 127.0.0.1 --port 5353   # CNAME と、名前の圧縮ポインタ（--hex で見る）
    python3 -I lab/dns_query.py big.example.com A --server 127.0.0.1 --port 5353   # TC=1（切り詰められた）

公開のリゾルバでは CNAME や TC が思い通りに出ないので、解読の練習用に固定の応答を返す。名前は、問い合わせの質問を写して使う。
"""

import argparse
import socket
import struct
import sys

A = bytes.fromhex("0001 0001 0000003c 0004 c0000202")  # 型 A、クラス IN、TTL 60、192.0.2.2（文書用の例の範囲）


def respond(query):
    qid = struct.unpack_from("!H", query, 0)[0]
    end = query.index(b"\x00", 12) + 5  # 質問の終わり（名前の 0、型 2、クラス 2）
    question = query[12:end]
    name = question[:-4]
    if name.startswith(b"\x03big\x07example"):  # 大きすぎて UDP に収まらない、という場面。TC=1 で答えを入れない
        return struct.pack("!HHHHHH", qid, 0x8380, 1, 0, 0, 0) + question
    if name.startswith(b"\x03www\x07example"):  # www.example.com の CNAME -> edge.example.com、その A
        rdata = b"\x04edge" + bytes.fromhex("c010")  # edge + 先頭から 16 バイト目（質問の example.com）への圧縮ポインタ
        cname = bytes.fromhex("c00c 0005 0001 0000003c") + struct.pack("!H", len(rdata)) + rdata
        owner = struct.pack("!H", 0xC000 | (end + 12))  # 次の答えの名前は、CNAME の中身（edge.example.com）を指す。中身は答えの頭から 12 バイト先
        return struct.pack("!HHHHHH", qid, 0x8180, 1, 2, 0, 0) + question + cname + owner + A
    return struct.pack("!HHHHHH", qid, 0x8183, 1, 0, 0, 0) + question  # それ以外は NXDOMAIN（rcode 3）


def main(argv=None):
    ap = argparse.ArgumentParser(description="手元だけの DNS の応答役（127.0.0.1 の UDP）")
    ap.add_argument("--port", type=int, default=5353)
    a = ap.parse_args(argv)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", a.port))
        print(f"fake dns listening on 127.0.0.1:{s.getsockname()[1]}", file=sys.stderr, flush=True)
        while True:
            data, addr = s.recvfrom(512)
            try:
                s.sendto(respond(data), addr)
            except (ValueError, struct.error):
                pass  # 読めない問い合わせには答えない


if __name__ == "__main__":
    main()
