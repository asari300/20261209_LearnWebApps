# 第 22 章 ハードウェア — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（`wiki-stdlib`、契約テスト、`app.toml`、サムネイル）、第 10 章（Go 1.27 の導入）、第 14 章（パスキーの実演）、第 16 章（WebSocket の基礎）、第 2・3 章（用語とカード）
- 見積もり: 節 5 個、セッション 5 回（うち 1 回はユーザーの実機の作業を待つ）

## 1. ねらい

- 1 つの HTTP 要求が、システムコール・カーネル・NIC・メモリ・キャッシュ・ストレージのどこで時間を使うかを、手元の数字で説明できる。
- キャッシュの階層（L1/L2/L3/DRAM）と `fsync` の重さが、Web アプリの設計（データの並び、SQLite の書き込みの設定）にどう効くかが分かる。
- ブラウザから機器に触る API（Web Serial・WebUSB・Web Bluetooth・WebHID・Gamepad・センサー）の権限モデルと、対応するブラウザの現状が分かる。
- MQTT（QoS、retained、LWT）で機器の値を集め、WebSocket でブラウザのダッシュボードに流す形が分かる。
- aarch64 の小さな機械に、クロスビルドした成果物と共通お題を配り、x86_64 と数字で比べられる。

## 2. 範囲

推す組み合わせ: **必須は (a)・(b)・(d)、機器がある人向けに (c) と (b)(d) の実機、(e)・(f) は読み物**。理由は、(a) は WSL の `/proc`・`/sys` と小さな計測だけで手を動かせて Web の性能の土台になり、(b)(d) は模擬の機器とシミュレータで機器が無い読者も終えられるから。(c) は Raspberry Pi が無いと成り立たず、(e) は第 14 章のパスキーと重なり、(f) は手を動かす題材が無い。

- やること: `/proc`・`/sys` の観察、キャッシュ・メモリ・`fsync`・ループバックの計測（Go の 1 バイナリ）、ブラウザの機器 API の検出と模擬の機器、MQTT のシミュレータとダッシュボード、aarch64 へのクロスビルドと Raspberry Pi への配置の手順書、TPM・HSM・FIDO2・データセンターの読み物。
- やらないこと: GPU の計算（第 25 章）、負荷試験と全実装の比較表（第 26 章）、パスキーの実装（第 14 章）、WebSocket の仕組み（第 16 章）、マイコンのファームウェアの本格的な開発、Wokwi などの外部シミュレータのアカウント作成、`perf`・`strace` など sudo や導入が要る観察。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 22.1 金属まで（必須） | `src/Go/hw-metal/`（1 バイナリ、サブコマンド `observe`・`cachewalk`・`fsync`・`loopback`）、`results/<host>.json` | CPU・キャッシュの階層・キャッシュライン・DRAM のレイテンシ、ページキャッシュと `fsync`、ループバックの往復、仮想化の下の NIC | Go 1.27.5（mise。標準ライブラリだけ）、`lscpu`（util-linux） |
| 22.2 ブラウザから機器へ（必須＋実機） | `src/TypeScript/hw-device-lab/`（ビルドしない静的ページ。`index.html`、`detect.js`、`serial-term.js`、`mock-serial.js`、`gamepad.js`、`check.py`） | 機能検出、安全なコンテキスト、ユーザーの操作による許可、`Permissions-Policy`、Streams による読み書き | Web Serial（WHATWG。Chrome 89、Firefox 151 デスクトップ、Chrome Android 148、Safari なし）、WebUSB・WebHID（Chromium のみ、実験的）、Web Bluetooth（Chromium、Linux は既定で無効）、Gamepad（Baseline） |
| 22.3 IoT のダッシュボード（必須＋実機） | `src/Python/iot-sim/`（`broker.yaml`、`sim_device.py`、`tests/test_iot.py`）、`hw-device-lab/iot.html` | Pub/Sub、トピックの設計、QoS 0/1、retained、LWT、MQTT over WebSocket | amqtt 0.12.2、paho-mqtt 2.2.0、mqtt（npm）5.17.0 |
| 22.4 小さなサーバ（実機向け） | `infra/rpi/`（`README.md`、`cross-build.sh`、`deploy.sh`、`wiki-stdlib.service`、`results/`） | aarch64 と x86_64、静的リンクとクロスビルド、glibc の版、systemd のユーザーユニット、少ないメモリでの配信 | Raspberry Pi OS（trixie、arm64、2026-12-09 の版）、Raspberry Pi 5（BCM2712、Cortex-A76 ×4、L2 512 KB/コア、L3 2 MB） |
| 22.5 守りのハードウェアと読み物 | `content/chapters/22-hardware/{security-hw.md,datacenter.md}` | TPM、HSM、Secure Enclave、FIDO2 と CTAP、アテステーション、ラック・電源・PUE | WebAuthn Level 3（W3C 勧告、2026-08-25） |

### 3.1 hw-metal の仕様（22.1）

- `observe`: `/proc/cpuinfo`、`/sys/devices/system/cpu/cpu0/cache/index*/{level,type,size,coherency_line_size}`、`/proc/meminfo`、`/sys/class/net/*/speed`、`/sys/block/*/queue/rotational` を読み、JSON で出す。読めない項目は `null`（WSL では `speed` が仮想の値になることを解説で扱う）。
- `cachewalk`: 16 KiB〜`-max`（既定 512 MiB、Pi の 1〜2 GB の機種向けに 128 MiB へ下げられる）を 2 倍ずつ、乱順の pointer chasing で 1 回の読み出しのナノ秒を測る。順アクセスとの比も出す。各点を 3 回測って中央値。
- `fsync`: 一時ディレクトリに 4 KiB を 1,000 回書く。毎回 `fsync`・100 回ごと・無しの 3 通りで 1 件あたりの時間を出す。
- `loopback`: `127.0.0.1` の TCP で 64 バイトの往復を 10,000 回、`net/http` の GET を 1,000 回。往復の中央値と p99。
- 出力: `go run . all > results/$(hostname -s).json`。`hostname` に個人の名前が出る機械では `-name` で上書きする（コミット前の確認）。手元の参考値（WSL、Ryzen 7 7730U）は L1d 32 KiB、L2 512 KiB、L3 16 MiB。

### 3.2 hw-device-lab の仕様（22.2・22.3）

- 配り方: `python3 -m http.server 8220 --bind 127.0.0.1 --directory src/TypeScript/hw-device-lab`。`localhost` は安全なコンテキストなので、WSL2 の localhost 転送で **Windows 側の Chrome・Edge・Firefox から開ける**。ブラウザの機器 API は Windows のブラウザが機器に直接触るので、usbipd は要らない（usbipd は WSL 側の道具で機器を使うときだけ）。
- `detect.js`: `"serial" in navigator` などで 6 個の API の有無と `window.isSecureContext` を表にする。
- `mock-serial.js`: `requestPort()` と同じ形（`open`・`readable`・`writable`・`close`）の偽のポート。書いた行をエコーし、`TEMP?` に `23.5` を返す。`serial-term.js` は本物と偽物を同じコードで扱う（`?mock=1` で偽物）。
- `gamepad.js`: `gamepadconnected` と `requestAnimationFrame` でボタンと軸を描く。機器が無い人向けに、キーボードの矢印で同じ表示を動かす。
- `iot.html`: mqtt.js の ESM の配布物を WebSocket で broker につなぎ、`lwa/sim/+/telemetry` を折れ線（SVG を手書き。グラフのライブラリは入れない）、`lwa/sim/+/status` を online/offline で表示する。mqtt.js は `package.json`（pnpm）で版を固定し、配布物のパスはセッションで確かめる。
- `check.py`（ルートの Python Playwright で動かす）: Chromium で `index.html?mock=1` を開き、検出の表が 6 行、偽のポートに `TEMP?` を送って `23.5` が表示されることを確かめる。

### 3.3 iot-sim の仕様（22.3）

- broker: amqtt を `127.0.0.1:1883`（TCP）と `127.0.0.1:8083`（WebSocket）で起動。ポートは環境変数で変えられる。認証は無し（手元だけ。解説で LAN に出すときの注意を書く）。
- `sim_device.py --id room1 --interval 1`: 温度と湿度のランダムウォークを `lwa/sim/<id>/telemetry` に QoS 1 で JSON（`{"ts","temp_c","rh"}`）送る。接続時に `lwa/sim/<id>/status` へ retained で `online`、LWT に retained の `offline`。
- `tests/test_iot.py`（pytest）: broker と装置 2 台を起動し、購読して 5 秒で 8 件以上、JSON の形、装置を SIGKILL したあと `offline` が届くこと、新しい購読者が retained の状態を受け取ることを確かめる。プロセスは最後に必ず止める。

## 4. 共通お題との関係

共通お題の実装は作らない。22.4 で第 0 章の `wiki-stdlib`（標準ライブラリだけで依存が無く、aarch64 で動かしやすい）を Raspberry Pi に配り、WSL から契約テスト L0〜L2 を当てる。性能の比較の表は第 26 章に渡す（22.4 は常駐メモリと `/healthz` の往復時間だけ記録する）。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| 金属まで — hw-metal | 1 つの要求がキャッシュ・メモリ・ディスク・NIC で使う時間を、手元の機械で測って並べる。 | キャッシュのレイテンシの階段のグラフ |
| ブラウザから機器へ | Web Serial や Gamepad を、模擬の機器と本物の機器の両方で同じコードから触ってみる。 | 検出の表と端末の画面 |
| IoT ダッシュボード | 模擬のセンサーが MQTT で送る値を、WebSocket 越しにブラウザで折れ線にする。 | `iot.html` の折れ線と状態 |
| Raspberry Pi で配る（実機） | aarch64 の小さな機械に用語集 Wiki を配り、x86_64 と数字で比べる。 | 2 台の `results` の比較表 |

島の案: `src/Go/hw-metal/results/*.json` を読み、機械ごとの階段のグラフを重ねる島（第 1 章に依頼）。

## 6. 用語の候補

分類はすべて `hardware`（第 2 章）。`cpu`（CPU）、`cpu-cache`（キャッシュメモリ）、`cache-line`（キャッシュライン）、`memory-hierarchy`（記憶階層）、`dram`、`memory-latency`（メモリのレイテンシ）、`numa`、`page-cache`（ページキャッシュ）、`fsync`、`ssd`、`nvme`、`nic`（ネットワークインタフェースカード）、`dma`、`interrupt`（割り込み）、`system-call`（システムコール）、`context-switch`（コンテキストスイッチ）、`aarch64`、`x86-64`、`cross-compilation`（クロスコンパイル）、`glibc`、`raspberry-pi`、`single-board-computer`（シングルボードコンピュータ）、`microcontroller`（マイコン）、`gpio`、`uart`、`usb`、`bluetooth-low-energy`、`gatt`、`hid`、`web-serial-api`、`webusb-api`、`web-bluetooth-api`、`webhid-api`、`gamepad-api`、`generic-sensor-api`、`mqtt`、`mqtt-retained-message`、`mqtt-last-will`（LWT）、`usbip`、`tpm`、`hsm`、`fido2`、`ctap`、`pue`（計 44 語。第 2 章の上限に合わせて削るのは第 2 章の裁定に従う）。

関係の例: `cache-line` broader `cpu-cache`／`web-serial-api` related `uart`／`mqtt-last-will` broader `mqtt`／`fido2` related `passkey`（第 14 章）／`cross-compilation` prerequisite `aarch64`。

## 7. Anki のカードの例

目標 36 枚（穴埋め 24、穴埋め選択 12）。ブラウザの対応は変わるので、カードに時点（2026-12）を書く。

```yaml
- id: Z-F22-001
  text: x86-64 の多くの CPU で、キャッシュとメモリの間でやり取りする単位（キャッシュライン）は [[64]] バイトである。
- id: Z-F22-002
  text: MQTT でブローカーがトピックの最後の値を保持し、新しい購読者にすぐ渡すメッセージを [[retained]] メッセージという。
- id: Z-F22-003
  text: Web Serial API でポートを選ばせるメソッドは navigator.serial.[[requestPort]]() で、ユーザーの操作の中で呼ぶ必要がある。
- id: S-F22-001
  question: 2026-12 の時点で、Web Serial API をデスクトップで出荷していないブラウザは[[]]である。
  choices: ["Safari", "Chrome", "Edge", "Firefox"]
  answer: 1
- id: S-F22-002
  question: Raspberry Pi 5 の CPU の命令セットアーキテクチャは[[]]である。
  choices: ["aarch64", "x86-64", "riscv64", "armv7l"]
  answer: 1
```

## 8. 小演習の案

1. `cachewalk` の刻みを 2 倍から √2 倍に細かくし、レイテンシの段の位置を `lscpu` の L2・L3 の大きさと突き合わせる（解答例: 段がずれる理由として、共有の L3 とページの割り当てを挙げる）。
2. `fsync` の 3 通りの結果から、SQLite の `PRAGMA synchronous` と `journal_mode=WAL` を選ぶ理由を 3 行で書く。
3. `serial-term.js` に改行で区切る `TransformStream` を足し、受信を 1 行ずつ表示する（偽のポートで確かめる）。
4. `sim_device.py` を SIGKILL と SIGTERM で止め、ダッシュボードの `offline` の出方の違いを説明する（LWT は正常な切断では送られない）。
5. （機器がある人）Raspberry Pi の `results/*.json` と WSL のものを島で重ね、L3 とメモリのレイテンシの差を述べる。

## 9. 前提と環境

- 要るもの: Go 1.27.5（mise。第 10・14 章と同じく `mise.toml` に `go = "1.27"`）、uv、pnpm、ルートの Python Playwright と Chromium（第 0 章）。gcc はあるが使わない。`perf`・`strace`・`lsusb`・`mosquitto` は無く、入れない。
- RAM 7 GB: `cachewalk` の既定の上限 512 MiB で足りる。broker・装置 2 台・Chromium は同時に動かして 1 GB 未満の見込み。重いビルドは無い。
- WSL の観察の注意: `lscpu` は `Hypervisor vendor: Microsoft` を出す。NIC の `speed` は仮想の値、ブロック機器は仮想ディスク。TPM（`/dev/tpm*`）は見えない。これらを「仮想化の下では何が見えなくなるか」の題材にする。

**エージェントができること**: 22.1〜22.3 の実装とテスト、`GOOS=linux GOARCH=arm64 CGO_ENABLED=0` のクロスビルドと `file`・`readelf -h` での確認、22.4 の手順書とスクリプトの作成、22.5 の読み物、用語とカード。

**ユーザーが行うこと**:

- Windows 側のブラウザで `http://localhost:8220/` を開き、実機の機器（USB シリアルのマイコン、ゲームパッド、BLE 機器）を許可する。
- WSL 側の道具（`mpremote` など）で USB 機器を使うときの usbipd-win（v5.3.0）の導入と `usbipd bind`（管理者）・`usbipd attach --wsl`。
- Raspberry Pi: Raspberry Pi Imager で OS を書く、SSH の鍵を置く、`RPI_HOST=<名前> infra/rpi/deploy.sh` を実行する、`results/` を持ち帰る。Pi の上で sudo が要る操作（swap の変更など）。
- マイコンを MQTT につなぐ（MicroPython と `umqtt` など）。broker を LAN に開くときのファイアウォールと認証。
- Wokwi を使うならアカウントと API トークン（無料枠は 30 日で 50 分、1 回 5 分まで）。
- FIDO2 の鍵での確認は、第 14 章の `wiki-django` のパスキーで行う。

## 10. セッション分割

| 順 | `<topic>` | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `hw-metal` | 22.1。WSL の `results` まで | 2・3・5 と並行できる |
| 2 | `hw-device-lab` | 22.2（`iot.html` の枠だけ） | 1・3・5 と並行 |
| 3 | `hw-iot-sim` | 22.3。`iot.html` を仕上げる | 2 のあと（同じディレクトリを触るため） |
| 4 | `hw-rpi` | 22.4。クロスビルドと手順書まで作り、ユーザーの実機の結果を待って記録する | 1 のあと |
| 5 | `hw-reading` | 22.5、用語 44 語、カード 36 枚、ポータルのカード | いつでも。カードは 1〜4 の数字が出てから仕上げる |

## 11. 完了の定義

- 22.1: `cd src/Go/hw-metal && go vet ./... && go test ./...` が通る（`/sys` の読み取りは `testdata/` の写しで試験）。`go run . all` の JSON が `observe`・`cachewalk`・`fsync`・`loopback` の 4 キーを持ち、`cachewalk` の点が 16 個以上、最大の大きさのレイテンシが最小の大きさの 5 倍以上。
- 22.2: `uv run python src/TypeScript/hw-device-lab/check.py` が終了コード 0。ページの JS に外部の CDN への参照が 0 件（`grep -E 'https?://' *.js *.html` の結果が許可の一覧だけ）。
- 22.3: `cd src/Python/iot-sim && uv run pytest` が通り、終了後に 1883・8083 で待つプロセスが 0（`ss -ltn`）。
- 22.4: `infra/rpi/cross-build.sh` の出力に対し `file` が `ARM aarch64` と `statically linked` を出す。`bash -n infra/rpi/*.sh` が通る。実機の節は、ユーザーの `results/<pi>.json` と、Pi に当てた契約テスト（`hurl --test --variable base=http://<pi>:8000 …`）の L2 の結果が作業記録にあれば完了。無ければ「実機待ち」として状態を `wip` にする。
- 22.5・全体: ポータルのビルドが通り、リンク切れ・用語の参照切れ 0 件。カードの検証の ERROR 0 件。`mise run md:lint` の警告 0。コミットする JSON にホームのパス・ユーザー名が 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: `run.py thumb` が Wiki 以外の成果物も撮れるよう、`app.toml` に撮るパス（例 `thumb_path = "/index.html?mock=1"`）と起動コマンドを書ける形にしてほしい。
- 第 1 章へ: `hw-metal/results/*.json` を重ねて描く島。
- 第 2 章へ: 分類 `hardware` に 44 語。上限を超えるなら削る語を指示してほしい。
- 第 10 章から: Go 1.27 の `mise.toml` の行を受け取る（先に入っていなければこの章で足す）。
- 第 14 章から: パスキーの実演（仮想認証器）を受け取り、22.5 から実機の鍵での手順をリンクする。
- 第 16 章へ: MQTT over WebSocket を「WebSocket の上の別のプロトコル」の例としてリンクしてほしい。
- 第 25 章・第 26 章へ: GPU は第 25 章、負荷試験と Pi を含む比較表は第 26 章が持つ。22.1 の `results` の形を第 26 章で使ってよい。

## 13. リスクと未決事項

- ブラウザの対応が動く: Web Serial は 2026 年に Firefox 151 と Chrome Android 148 が加わった。カードと解説に時点を書き、鮮度の検査（README 6.2）で見直す。
- Raspberry Pi の glibc: GlobeMode の記録では Debian 12（glibc 2.36）の Pi で mise の erlang が動かなかった。22.4 は Go の静的バイナリと Python の標準ライブラリだけにして避ける。`wiki-stdlib` が Pi の OS の Python の版で動くかは実機で確かめる。
- 計測のばらつき: WSL は仮想化の下なので、数字は傾向として扱い、絶対値で比べない。
- aedes 2.0.0 が今日（2026-12-09）出たばかりなので、broker は Python の amqtt にする。

ユーザーに聞くこと:

1. 持っている機器: Raspberry Pi のモデル・メモリ・OS の版（GlobeMode の記録では Pi 5 相当・RAM 7.9 GiB・Debian 12）、マイコン（Pico W・ESP32・Arduino など）、ゲームパッド、BLE 機器、FIDO2 の鍵。
2. Raspberry Pi を LAN に常駐させて Wiki を配ってよいか。また Pi の上でエージェントを動かすか（GlobeMode のように）、Pi の操作はユーザーだけが行うか。
3. 機器の無い IoT の実演を、手元の Python のシミュレータだけにするか、Wokwi（アカウントが要る）も解説に入れるか。

## 14. 出典

確認日はすべて 2026-12-09。

- MDN Web Serial API（Limited availability、安全なコンテキスト、`Permissions-Policy: serial`）: <https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API>
- MDN WebUSB API（Experimental）: <https://developer.mozilla.org/en-US/docs/Web/API/WebUSB_API>
- MDN Web Bluetooth API（Experimental、Worker では使えない）: <https://developer.mozilla.org/en-US/docs/Web/API/Web_Bluetooth_API>
- MDN Gamepad API（Baseline、2017-03 から）: <https://developer.mozilla.org/en-US/docs/Web/API/Gamepad_API>
- MDN browser-compat-data v8.1.12（2026-12-03）の `api/{Serial,USB,Bluetooth,HID,Gamepad,Sensor}.json`（Serial: Chrome 89・Chrome Android 148・Firefox 151・Safari なし。Bluetooth: Chrome 70、Linux は既定で無効。HID: Chrome 89 のみ）: <https://github.com/mdn/browser-compat-data>
- 仕様: Web Serial <https://serial.spec.whatwg.org/>、WebUSB <https://usb.spec.whatwg.org/>、WebHID <https://hid.spec.whatwg.org/>、Web Bluetooth <https://bluetooth.spec.whatwg.org/>、Gamepad <https://w3c.github.io/gamepad/>、Generic Sensor <https://w3c.github.io/sensors/>
- Firefox 151（2026-05-19、Web Serial をデスクトップで出荷、アドオンによる許可）: <https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/151>、<https://hacks.mozilla.org/2026/05/web-serial-support-in-firefox/>
- WebAuthn Level 3（W3C 勧告、2026-08-25）: <https://www.w3.org/TR/webauthn-3/>
- Raspberry Pi 5 の仕様: <https://www.raspberrypi.com/products/raspberry-pi-5/>
- Raspberry Pi OS（`2026-12-09-raspios-trixie-arm64`）: <https://downloads.raspberrypi.com/raspios_arm64/images/>、<https://downloads.raspberrypi.com/raspios_arm64/release_notes.txt>
- WSL の USB 接続（usbipd-win、2026-06-02 更新）: <https://learn.microsoft.com/en-us/windows/wsl/connect-usb>。usbipd-win v5.3.0（2025-10-11）: <https://github.com/dorssel/usbipd-win/releases>
- レジストリ: PyPI amqtt 0.12.2（2026-11-13）<https://pypi.org/project/amqtt/>、paho-mqtt 2.2.0（2026-11-04）<https://pypi.org/project/paho-mqtt/>、npm mqtt 5.17.0 <https://www.npmjs.com/package/mqtt>、npm aedes 2.0.0（2026-12-09）<https://www.npmjs.com/package/aedes>
- Wokwi CI（無料枠 30 日で 50 分、1 回 5 分）: <https://docs.wokwi.com/wokwi-ci/getting-started>。wokwi-cli v0.29.1（2026-10-23）
- 手本: GlobeMode `doc/adr/0019-rpi-aarch64-environment.md`（Pi の aarch64、glibc 2.36、mise の erlang の失敗）
- 【未確認】Gamepad API が安全なコンテキストを要るか（MDN の本文と互換データに記載なし）。amqtt 0.12 の WebSocket の listener の設定キー。mqtt.js 5.17 の ESM の配布物のパス。Raspberry Pi OS trixie の glibc と Python の版。Mosquitto の最新版（GitHub のタグは v2.1.4 まで見えたが、リリースの日付は未確認。この章では使わない）。
