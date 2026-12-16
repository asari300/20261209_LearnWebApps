"""DNS の問い合わせを自分で組み立てて UDP で送り、応答を読む（4.4。標準ライブラリだけ）。

    python3 -I lab/dns_query.py example.com A --server 1.1.1.1
    python3 -I lab/dns_query.py example.com HTTPS --server 1.1.1.1 --hex

組み立て（build_query）と読み取り（parse_message）は、バイト列だけを見る純関数。ネットワークに出るのは query() だけ。
形式は RFC 1035 の 4 章。HTTPS レコードは RFC 9460。
"""

import argparse
import ipaddress
import random
import socket
import struct
import sys

TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28, "OPT": 41, "HTTPS": 65}
TYPE_NAMES = {v: k for k, v in TYPES.items()}
RCODES = {0: "NOERROR", 1: "FORMERR", 2: "SERVFAIL", 3: "NXDOMAIN", 4: "NOTIMP", 5: "REFUSED"}
SVC_KEYS = {0: "mandatory", 1: "alpn", 2: "no-default-alpn", 3: "port", 4: "ipv4hint", 5: "ech", 6: "ipv6hint"}  # RFC 9460 の 14.3.2


def encode_name(name):
    """example.com -> 7 'example' 3 'com' 0（長さ 1 バイトに続けてラベル。最後は長さ 0）。ラベルは 63 字まで、全体は 255 バイトまで。"""
    out = b""
    for label in name.rstrip(".").split(".") if name.strip(".") else []:
        raw = label.encode("idna") if not label.isascii() else label.encode("ascii")
        if not 0 < len(raw) <= 63:
            raise ValueError(f"bad label: {label!r}")
        out += bytes([len(raw)]) + raw
    if len(out) + 1 > 255:
        raise ValueError("name too long")
    return out + b"\x00"


def build_query(name, qtype, qid=None, rd=True):
    """問い合わせ 1 つ分のメッセージ。頭 12 バイト（ID、フラグ、QD=1 AN=0 NS=0 AR=0）に、質問（名前、型、クラス IN=1）。"""
    qid = random.getrandbits(16) if qid is None else qid
    flags = 0x0100 if rd else 0  # RD（再帰を望む）は上から 8 ビット目
    return struct.pack("!HHHHHH", qid, flags, 1, 0, 0, 0) + encode_name(name) + struct.pack("!HH", qtype, 1)


def read_name(msg, off):
    """(名前, 次の位置)。上位 2 ビットが 11 の長さ（0xC0 以上）は、先頭からのずれを指す「圧縮ポインタ」（RFC 1035 の 4.1.4）。"""
    labels, end, hops = [], None, 0
    while True:
        if off >= len(msg):
            raise ValueError("name runs past the message")
        n = msg[off]
        if n & 0xC0 == 0xC0:
            if off + 1 >= len(msg):
                raise ValueError("cut-off pointer")
            if end is None:
                end = off + 2  # 戻ってきたあとに読む位置は、最初のポインタの直後
            off = ((n & 0x3F) << 8) | msg[off + 1]
            hops += 1
            if hops > 32:  # 自分を指すポインタの輪で、読み取りが終わらなくなるのを防ぐ
                raise ValueError("compression pointer loop")
        elif n & 0xC0:
            raise ValueError("unsupported label type")
        elif n == 0:
            return ".".join(labels) or ".", (off + 1 if end is None else end)
        else:
            if off + 1 + n > len(msg):
                raise ValueError("label runs past the message")
            labels.append(msg[off + 1 : off + 1 + n].decode("ascii", "replace"))
            off += 1 + n


def read_svcb(msg, off, rdlen):
    """HTTPS レコード（RFC 9460）: 優先度 2 バイト、宛先の名前（圧縮しない）、SvcParam の並び（鍵 2 バイト、長さ 2 バイト、値）。"""
    end = off + rdlen
    prio = struct.unpack_from("!H", msg, off)[0]
    target, off = read_name(msg, off + 2)
    params = []
    while off < end:
        key, ln = struct.unpack_from("!HH", msg, off)
        val = msg[off + 4 : off + 4 + ln]
        off += 4 + ln
        if key == 1:  # alpn: 長さつきの文字列の並び
            ids, i = [], 0
            while i < len(val):
                ids.append(val[i + 1 : i + 1 + val[i]].decode("ascii", "replace"))
                i += 1 + val[i]
            shown = ",".join(ids)
        elif key == 4:
            shown = ",".join(str(ipaddress.IPv4Address(val[i : i + 4])) for i in range(0, len(val), 4))
        elif key == 6:
            shown = ",".join(str(ipaddress.IPv6Address(val[i : i + 16])) for i in range(0, len(val), 16))
        else:
            shown = val.hex()
        params.append(f"{SVC_KEYS.get(key, f'key{key}')}={shown}")
    return f"{prio} {target} " + " ".join(params)


def read_rdata(msg, off, rtype, rdlen):
    if rtype == 1 and rdlen == 4:
        return str(ipaddress.IPv4Address(msg[off : off + 4]))
    if rtype == 28 and rdlen == 16:
        return str(ipaddress.IPv6Address(msg[off : off + 16]))
    if rtype in (2, 5):  # NS・CNAME: 名前が 1 つ（圧縮されうる）
        return read_name(msg, off)[0]
    if rtype == 65:
        return read_svcb(msg, off, rdlen)
    # shortcut: SOA・MX・TXT などは中身を読まず 16 進で出す。型の名前だけ読める。必要になったとき足す。
    return msg[off : off + rdlen].hex()


def parse_message(msg):
    """応答を辞書にする。頭が 12 バイトに満たない、レコードが途中で切れている、などは ValueError。"""
    if len(msg) < 12:
        raise ValueError("shorter than the 12-byte header")
    qid, flags, qd, an, ns, ar = struct.unpack_from("!HHHHHH", msg, 0)
    out = {
        "id": qid, "qr": flags >> 15, "opcode": (flags >> 11) & 0xF,
        "aa": (flags >> 10) & 1, "tc": (flags >> 9) & 1, "rd": (flags >> 8) & 1, "ra": (flags >> 7) & 1,
        "rcode": flags & 0xF, "questions": [], "answers": [], "authority": [], "additional": [],
    }  # fmt: skip
    off = 12
    try:
        for _ in range(qd):
            name, off = read_name(msg, off)
            qtype, qclass = struct.unpack_from("!HH", msg, off)
            off += 4
            out["questions"].append((name, qtype, qclass))
        for section, count in (("answers", an), ("authority", ns), ("additional", ar)):
            for _ in range(count):
                name, off = read_name(msg, off)
                rtype, rclass, ttl, rdlen = struct.unpack_from("!HHIH", msg, off)
                off += 10
                if off + rdlen > len(msg):
                    raise ValueError("record data runs past the message")
                out[section].append((name, rtype, rclass, ttl, read_rdata(msg, off, rtype, rdlen)))
                off += rdlen
    except struct.error:
        raise ValueError("message cut off") from None
    return out


def type_name(t):
    return TYPE_NAMES.get(t, f"TYPE{t}")


def format_message(m):
    flags = " ".join(f for f, on in (("qr", m["qr"]), ("aa", m["aa"]), ("tc", m["tc"]), ("rd", m["rd"]), ("ra", m["ra"])) if on)
    lines = [f";; id={m['id']} opcode={m['opcode']} rcode={RCODES.get(m['rcode'], m['rcode'])} flags: {flags}",
             f";; QUESTION {len(m['questions'])}, ANSWER {len(m['answers'])}, AUTHORITY {len(m['authority'])}, ADDITIONAL {len(m['additional'])}"]  # fmt: skip
    if m["tc"]:
        lines.append(";; TC=1: 応答が UDP に収まらず切り詰められた。完全な応答は TCP で取り直す（このツールは取り直さない）")
    for name, qtype, _ in m["questions"]:
        lines.append(f";{name}\tIN\t{type_name(qtype)}")
    for section in ("answers", "authority", "additional"):
        for name, rtype, _, ttl, data in m[section]:
            lines.append(f"{name}\t{ttl}\tIN\t{type_name(rtype)}\t{data}")
    return "\n".join(lines)


def query(name, qtype, server, port=53, timeout=3.0):
    """UDP で 1 回送って 1 回受ける。(送ったバイト列, 受けたバイト列)。ID が合わない応答は捨てて待ち続ける（timeout まで）。"""
    q = build_query(name, qtype)
    with socket.socket(socket.AF_INET6 if ":" in server else socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        s.sendto(q, (server, port))
        while True:
            data, _ = s.recvfrom(4096)  # EDNS を付けないので、応答は 512 バイトまで
            if data[:2] == q[:2]:
                return q, data


def main(argv=None):
    ap = argparse.ArgumentParser(description="DNS の問い合わせを組んで UDP で送り、応答を読む（学習用）")
    ap.add_argument("name")
    ap.add_argument("type", nargs="?", default="A", help="A, AAAA, CNAME, NS, HTTPS など（既定 A）")
    ap.add_argument("--server", required=True, help="問い合わせ先のリゾルバ（必須。例 1.1.1.1。手元の試験は 127.0.0.1）")
    ap.add_argument("--port", type=int, default=53)
    ap.add_argument("--hex", action="store_true", help="送ったバイト列と受けたバイト列を 16 進で出す")
    a = ap.parse_args(argv)
    qtype = TYPES.get(a.type.upper())
    if qtype is None:
        sys.exit(f"unknown type {a.type!r}; one of {', '.join(TYPES)}")
    sent, got = query(a.name, qtype, a.server, a.port)
    if a.hex:
        print(f";; sent {len(sent)} bytes: {sent.hex(' ')}\n;; received {len(got)} bytes: {got.hex(' ')}")
    print(format_message(parse_message(got)))


if __name__ == "__main__":
    main()
