"""同じヘッダを 3 回圧縮して、HPACK（HTTP/2）と QPACK（HTTP/3）の出力のバイト数を比べる。通信はしない。

    uv run --locked python -I sizes.py
"""

from hpack import Encoder as HpackEncoder
from pylsqpack import Encoder as QpackEncoder

HEADERS = [(b":method", b"GET"), (b":scheme", b"https"), (b":authority", b"localhost"), (b":path", b"/"), (b"user-agent", b"sizes.py")]

hpack, static_only, qpack = HpackEncoder(), QpackEncoder(), QpackEncoder()
qpack.apply_settings(max_table_capacity=4096, blocked_streams=16)  # 相手の SETTINGS で動的表が許された状態
for n in (1, 2, 3):
    stream0, block0 = static_only.encode(n * 4, HEADERS)  # 戻り値は（エンコーダストリームに流すバイト, ヘッダブロック）
    stream, block = qpack.encode(n * 4, HEADERS)
    print(f"#{n}  HPACK {len(hpack.encode(HEADERS))} B  |  QPACK(静的表だけ) {len(block0)} B + {len(stream0)} B"
          f"  |  QPACK(動的表) {len(block)} B + エンコーダストリーム {len(stream)} B")
