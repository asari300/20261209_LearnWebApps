# 第 18 章 サーバとネットワーク — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・`wiki-stdlib`・Hurl）、第 4 章（TLS・DNS・HTTP/2・HTTP/3 の仕組み）、第 16 章（WebSocket の題材）、第 19 章（踏み台の VM とコンテナの形）、第 2・3 章（用語とカード）
- 見積もり: 節 7 個、セッション 8 回

## 1. ねらい

- Linux でサービスを動かす部品（systemd のユニット、ユーザーと権限、journald、プロセスと待ち受けのポート）を、手元で起動・停止・観察して説明できる。
- パケットがどの層で止まるか（ファイアウォール、待ち受けのアドレス、DNS の解決）を、nftables の規則と `ss`・`dig` の出力で確かめられる。
- nginx と Caddy で同じリバースプロキシ（静的配信、プロキシ、TLS の終端、HTTP/2・HTTP/3、圧縮、キャッシュ、WebSocket、レート制限、アクセスログ）を組み、設定の書き方と既定値の違いを比べられる。
- 証明書の運用（ACME、内部 CA、更新、信頼の配り方）を、手元の CA で一周して説明できる。
- 踏み台サーバー（ProxyJump、SSH の証明書、ポートフォワード、監査の記録、接続元の制限、fail2ban）を手元で組み、今の代替（Tailscale・WireGuard、Cloudflare Tunnel と Access、クラウドのセッションマネージャ）と比べて選べる。

## 2. 範囲

- やること: 上の 5 つ。共通お題の実装（`wiki-stdlib`）を nginx と Caddy の後ろに置き、プロキシ越しに契約テストを通す。踏み台は「外 → 踏み台 → 内」を sudo なしで再現する。
- やらないこと: TLS 1.3 のハンドシェイクや QUIC の仕組み（第 4 章）、WebSocket のプロトコルとアプリ側（第 16 章）、VM とコンテナの作り方（第 19 章）、構成のコード化（第 20 章）、Cloudflare の実環境の操作（第 21 章とユーザー）、負荷試験（第 26 章）。公開の DNS と本物の Let's Encrypt はユーザーの手順書だけ。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 18.1 Linux の基礎 | `infra/linux/systemd/wiki-stdlib.service`（ユーザーのユニット）、`infra/linux/README.md`（観察の手順） | `systemctl --user`、`systemd-run --user`、`journalctl --user -u`、`Restart=`・`DynamicUser` と権限、`ss -ltnp`、`/proc/<pid>` | systemd（Ubuntu 26.04.1 付属）、WSL の `[boot] systemd=true`（手元で有効） |
| 18.2 TCP/IP・FW・DNS | `infra/linux/nft/lab.nft`、`infra/linux/netns/fw-lab.sh`（ユーザー名前空間の中で nft を当てる） | 3 ウェイハンドシェイク、待ち受けのアドレス（`127.0.0.1` と `0.0.0.0`）、nftables の table・chain・hook・policy、ufw は前段の道具、DNS の解決順（`/etc/resolv.conf`、WSL の生成） | nftables 1.1.6、iproute2 6.19.0、dig 9.20.24（すべて手元）。ufw は無い（説明だけ） |
| 18.3 nginx | `infra/proxy/nginx/nginx.conf`、`conf.d/wiki.conf`、`infra/proxy/run.sh` | `upstream`、`proxy_pass` と転送ヘッダ、`gzip`、`proxy_cache`、`limit_req`、`log_format` の JSON、`listen … quic` と `Alt-Svc`、`sticky`（1.29.6 から OSS） | nginx 1.31.10 mainline（2026-11-23）、stable 1.30.8。Homebrew の bottle 1.31.10（`--with-http_v3_module` あり） |
| 18.4 Caddy | `infra/proxy/caddy/Caddyfile`、同じ `run.sh` で切り替え | `reverse_proxy`、`encode zstd gzip`、`file_server`、`log` の JSON、`local_certs`、HTTP/3 が既定で有効、`lb_policy`。レート制限とキャッシュは標準に無く外部モジュール（`xcaddy`）【未確認: 2.11.9 時点】 | Caddy 2.11.9（2026-11-05）、mise の `aqua:caddyserver/caddy` |
| 18.5 証明書の運用 | `infra/pki/README.md`、`infra/pki/mkcert.sh`、Caddy の `acme_server` を手元の ACME CA にした構成 | ACME（HTTP-01・DNS-01・TLS-ALPN-01）、中間 CA、信頼ストア、有効期限と自動更新、`--cacert` で信頼を渡す方法 | mkcert 1.4.4、step CLI 0.31.0（mise）、step-ca 0.30.2（2026-03-23、任意）、nginx-acme 0.4.2（任意） |
| 18.6 踏み台（手元） | `infra/bastion/`（`lab.sh up/down/test`、`sshd_config.*`、`ssh_config`、`ca/`、`audit/`） | ProxyJump、`ssh-keygen -s` の証明書と `principals`・`source-address`、`-L`・`-R`・`-D`、`AllowTcpForwarding`・`PermitOpen`、`LogLevel VERBOSE`、`PerSourcePenalties`、fail2ban | OpenSSH 10.6p2（2026-11-05、手元は 10.2p1）、fail2ban 1.1.1（Homebrew） |
| 18.7 今の代替 | `content/chapters/18-servers-network/manuals/{tailscale,wireguard,cloudflare-tunnel,session-manager}.md`（ユーザーが行う手順書） | ゼロトラストの接続、ID でつなぐ（鍵を配らない）、外向きだけの接続、監査の置き場所 | tailscale 1.104.5（手元にあり）、cloudflared 2026.12.0（mise）、WireGuard の `wg`（無い） |

### 3.1 置き場所と待ち受け

```text
infra/
  linux/{README.md,systemd/,nft/,netns/fw-lab.sh}
  proxy/{run.sh,nginx/,caddy/,static/,tests/*.hurl,README.md}
  pki/{README.md,mkcert.sh}
  bastion/{lab.sh,sshd_config.bastion,sshd_config.internal,ssh_config,ca/,audit/,tests/test_bastion.sh}
log/local/{certs,caddy-data,nginx-cache,bastion}/   # 鍵・証明書・実行時の状態（コミットしない）
```

| 役 | 待ち受け |
| --- | --- |
| 上流 `wiki-stdlib`（`PORT=8010`、`WIKI_DB=log/local/proxy/wiki.db`） | 127.0.0.1:8010 |
| nginx | TCP 8180（http）・8543（https、h2）、UDP 8543（h3） |
| Caddy | TCP 8280・8643、UDP 8643。`http_port`・`https_port` で指定 |
| 踏み台 sshd / 内側 sshd | 127.0.0.1:2201 / 127.0.0.1:2202（最小の形） |

- 同時に動かすプロキシは 1 個だけ。`run.sh nginx|caddy` が上流と一緒に起動し、Ctrl-C でプロセスグループごと止める。
- 秘密鍵と証明書は `log/local/` にだけ置く。`infra/` にはひな形と生成スクリプトだけを置き、`.gitignore` で `*.key`・`*.pem` を除く。

### 3.2 nginx と Caddy の入れ方（sudo なし）

- Caddy: `mise.toml` に `caddy = "2.11.9"` を足す（aqua。静的バイナリ）。データは `XDG_DATA_HOME=log/local/caddy-data` に向ける。
- nginx: mise の registry に無い（2026-12-09、`mise registry` で確認）。Homebrew（手元にある）の `brew install nginx` を採る。bottle は HTTP/3 込みで、既定のポートは 8080。`nginx -p infra/proxy/nginx -c nginx.conf -g 'daemon off;'` で起動し、`pid`・`*_temp_path`・ログを `log/local/` に向ける。mise を使わない例外として `doc/adr/` に 1 本書く。代わりの案（ソースから `./configure --prefix` でビルド）は ADR に並べるだけ。
- 非特権ポート: 手元の `net.ipv4.ip_unprivileged_port_start` は 1024。443 を使う話（`setcap cap_net_bind_service`、systemd の `AmbientCapabilities`、ソケットの受け渡し）は解説だけにする。

### 3.3 踏み台の再現（3 段）

| 段 | 形 | 誰が | 隔離 |
| --- | --- | --- | --- |
| A 最小 | 1 台の中で sshd を 2 個（2201 踏み台、2202 内側）。`/usr/sbin/sshd -f <設定> -D -E <ログ>`、`UsePAM no`、ホスト鍵は `log/local/bastion/` | エージェント | 無い（ポートが違うだけ）。「内側は踏み台からだけ」は鍵の `from=` と証明書の `source-address` で表すが、同じ 127.0.0.1 なので効き目は見せられない。限界として解説に書く |
| B 名前空間 | `unshare -rn --fork` の中に「外」を作り、`unshare -n` で入れ子の「踏み台」「内」を作って veth でつなぐ。各名前空間に nft の規則（内は踏み台の IP からの 22 だけ許す） | エージェント | ある（sudo なし） |
| C 別マシン | 第 19 章の VM かコンテナを 3 台。sudo の `ip netns` でも可 | ユーザー | ある |

- 手元で確かめたこと（2026-12-09）: 非 root で `sshd -t -f <設定>` が通る（ホスト鍵と PidFile を自分の場所に置けば足りる）。`unshare -rn` の中で `nft` の table・chain が作れ、veth を作って入れ子の名前空間に移せる。
- 【未確認】B の中で sshd が動くか（名前空間の中の uid 0 は手元のユーザーに写る。ログインの先のユーザー名と `/etc/passwd` の扱い）。動かなければ B は「nft で通る・通らない」を Python の TCP エコーで示すだけにし、sshd の演習は A で行う。最初のセッションで 30 分だけ試して決める。
- fail2ban は A のログ（`-E` のファイル）を読み、ban の動作は B の名前空間の nft に当てる。B が無理なら `banaction` を「ログに書くだけ」のダミーにする。

## 4. 共通お題との関係

- 新しい実装は作らない。第 0 章の `wiki-stdlib`（L2）を上流にし、プロキシ越しに契約テストを当てる: `hurl --test --cacert <CA> --variable base=https://localhost:8543 --variable framework=python-stdlib spec/wiki/tests/*.hurl`（Caddy は 8643）。
- プロキシ自身の検査は `infra/proxy/tests/` の Hurl で書く: 静的ファイルの `Cache-Control`、gzip（`Content-Encoding`）、2 回目の `/api/terms` でキャッシュに当たる（nginx は `X-Cache-Status: HIT`、Caddy はキャッシュを入れた場合だけ）、短時間に 30 回で 429、`X-Forwarded-For`・`X-Forwarded-Proto` が上流に届く（上流の `/healthz` は変えず、アクセスログで確かめる）。
- L4（第 16 章の FastAPI 2 プロセス、Phoenix 2 ノード）の WebSocket の中継は 18.3・18.4 の追加セッションで受ける。

## 5. ポータルへの載せ方

- カード 1「nginx と Caddy の見比べ」。概要「同じ用語集 Wiki を nginx と Caddy の後ろに置き、TLS・HTTP/3・キャッシュ・レート制限の設定を左右に並べて比べる」。サムネイルは 2 つの設定ファイルを左右に並べた画像。
- カード 2「踏み台サーバー」。概要「外から踏み台を経て内側に入る SSH を手元で組み、証明書・転送・監査の記録・接続元の制限を確かめる」。サムネイルは 3 つの箱と矢印の図（SVG）。
- 島の案: 機能ごとに nginx と Caddy の設定の断片を並べる表（`infra/proxy/compare.json` から生成）。図は ASCII ではなく SVG（第 1 章の部品）。

## 6. 用語の候補

| slug | 日本語名 | slug | 日本語名 |
| --- | --- | --- | --- |
| `systemd` | systemd | `systemd-unit` | ユニット |
| `journald` | journald | `file-permission` | ファイルの権限 |
| `listening-socket` | 待ち受けソケット | `tcp-handshake` | 3 ウェイハンドシェイク |
| `nftables` | nftables | `ufw` | ufw |
| `network-namespace` | ネットワーク名前空間 | `dns-resolver` | DNS リゾルバ |
| `reverse-proxy` | リバースプロキシ | `nginx` | nginx |
| `caddy` | Caddy | `tls-termination` | TLS の終端 |
| `load-balancing` | 負荷分散 | `sticky-session` | 接続の固定 |
| `proxy-cache` | プロキシのキャッシュ | `rate-limiting` | レート制限 |
| `access-log` | アクセスログ | `x-forwarded-for` | X-Forwarded-For |
| `x509-certificate` | X.509 証明書 | `certificate-authority` | 認証局 |
| `acme` | ACME | `acme-challenge` | ACME のチャレンジ |
| `mkcert` | mkcert | `trust-store` | 信頼ストア |
| `bastion-host` | 踏み台サーバー | `ssh-proxyjump` | ProxyJump |
| `ssh-certificate` | SSH の証明書 | `ssh-port-forwarding` | ポートフォワード |
| `fail2ban` | fail2ban | `zero-trust-network-access` | ゼロトラストのネットワークアクセス |
| `wireguard` | WireGuard | `tailscale` | Tailscale |
| `cloudflare-tunnel` | Cloudflare Tunnel | `session-manager` | セッションマネージャ |

関係の例: `nginx` broader `reverse-proxy`／`caddy` alternative `nginx`／`acme` prerequisite `x509-certificate`／`ssh-proxyjump` related `bastion-host`／`ufw` broader `nftables`（前段の道具として。語彙の当て方は第 2 章に確認）。

## 7. Anki のカードの例

目標 60 枚（穴埋め 40、穴埋め選択 20）。

```yaml
- id: Z-SRV-001
  topics: [ssh-proxyjump]
  text: OpenSSH で踏み台を経由して接続するときに ssh_config に書く項目は[[ProxyJump]]である。
- id: Z-SRV-002
  topics: [systemd]
  text: ログインしたユーザーの systemd のユニットを操作するとき、systemctl に付けるオプションは[[--user]]である。
- id: Z-SRV-003
  topics: [nginx]
  text: nginx の 1.29.6 から、オープンソース版の upstream で接続の固定に使えるディレクティブは[[sticky]]である。
- id: S-SRV-001
  topics: [acme-challenge]
  question: ワイルドカード証明書を ACME で取るときに使うチャレンジは[[]]である。
  choices: [HTTP-01, DNS-01, TLS-ALPN-01, OCSP]
  answer: 2
- id: S-SRV-002
  topics: [ssh-port-forwarding]
  question: SSH で手元に SOCKS プロキシを開くオプションは[[]]である。
  choices: [-L, -R, -D, -J]
  answer: 3
```

## 8. 小演習の案

1. nginx の `limit_req` の `burst` を 0 にし、`proxy/tests/ratelimit.hurl` の 429 が出る回数がどう変わるかを記録する。Caddy で同じことをするには何が要るかを書く。
2. Caddy の `encode` から `zstd` を外し、`curl -H 'Accept-Encoding: zstd, gzip'` の応答ヘッダの違いを確かめる。
3. 踏み台の CA で、有効期限 5 分・`principals` を空にした証明書を作り、内側に入れないことを確かめる（OpenSSH 10.3 から、空の principals は誰にも合わない）。
4. 内側の sshd に `PermitOpen 127.0.0.1:8010` を足し、`ssh -L` で `wiki-stdlib` には届くが、ほかのポートは拒まれることを確かめる。
5. `systemd-run --user` で `wiki-stdlib` を起動し、プロセスを `kill -9` してから `Restart=on-failure` の有無で戻り方を比べ、`journalctl --user` の行を貼る。

## 9. 前提と環境

- 手元で確認済み（2026-12-09）: Ubuntu 26.04.1、PID 1 が systemd、`systemctl is-system-running` は `degraded`（`systemd-resolved` が failed。WSL が `resolv.conf` を作るため。解説の題材にする）、`loginctl` の Linger は yes、OpenSSH 10.2p1、`/usr/lib/openssh/{sshd-session,sshd-auth}`、nft 1.1.6、`/dev/net/tun` あり、Homebrew 7.0.20、tailscale 1.104.5。無い: nginx、caddy、ufw、fail2ban、`wg`、pasta、slirp4netns、qemu。
- WSL の systemd の確かめ方（解説に書く）: `ps -p 1 -o comm=` が `systemd`、`cat /etc/wsl.conf` に `[boot] systemd=true`、`systemctl is-system-running`、`systemctl --failed`。無効なら `wsl.conf` を直して Windows 側で `wsl.exe --shutdown`（ユーザー）。systemd のサービスがあっても WSL は終了しうる点も書く。
- エージェントができること: `mise use caddy@2.11.9 mkcert@1.4.4 step@0.31.0`、`brew install nginx fail2ban`（sudo なし）、`systemctl --user` と `systemd-run --user`、`unshare -rn` の名前空間、非特権ポートでの起動、`ssh-keygen` での CA と証明書、`log/local/` での鍵の生成、Hurl と curl での検査。
- ユーザーが行うこと: 信頼ストアへの CA の追加（`mkcert -install`、`caddy trust`。教材は `--cacert` で済ませ、追加しない）、ufw と apt での導入、443 番での起動、`ip netns`（段 C）、Windows 側の操作、公開の DNS と Let's Encrypt、Tailscale のログイン、Cloudflare のアカウント、クラウドのセッションマネージャ。
- RAM 7 GB: プロキシ 1 個＋上流 1 個＋sshd 2 個で足りる。段 C の VM は第 19 章の上限に従う。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `net-linux-basics` | 18.1・18.2。段 B の sshd の可否を 30 分で決める | 最初に単独 |
| 2 | `proxy-nginx` | 18.3（TLS は mkcert の証明書） | 1 のあと |
| 3 | `proxy-caddy` | 18.4 と `compare.json` | 2 と並行可（ポートが別） |
| 4 | `pki-acme` | 18.5。Caddy の `acme_server` を CA にし、nginx-acme を試す（入らなければ見送る） | 2・3 のあと |
| 5 | `bastion-local` | 18.6 の段 A と証明書・転送・監査 | 1 のあと。2〜4 と並行可 |
| 6 | `bastion-netns-fail2ban` | 18.6 の段 B と fail2ban | 5 のあと |
| 7 | `remote-access-manuals` | 18.7 の手順書 | いつでも |
| 8 | `proxy-ws-sticky` | 第 16 章の 2 プロセス・2 ノードを中継（nginx の `sticky`・`ip_hash`、Caddy の `lb_policy`） | 第 16 章の 16.4・16.5 のあと |

## 11. 完了の定義

- 18.1: `systemd-run --user --unit=wiki-stdlib-test …` で起動し、`curl -fsS 127.0.0.1:8010/healthz` が 200、`journalctl --user -u wiki-stdlib-test` に 1 行以上、`systemctl --user stop` のあと `ss -ltn` に 8010 が無い。
- 18.2: `fw-lab.sh test` が終了コード 0（許可したポートはつながり、落としたポートは時間切れになる）。`nft -c -f infra/linux/nft/lab.nft` が名前空間の中で通る。
- 18.3・18.4: `nginx -t -p … -c …` と `caddy validate --config infra/proxy/caddy/Caddyfile` が通る。各プロキシ越しに `spec/wiki/tests/*.hurl` が全件通り、`infra/proxy/tests/*.hurl` が全件通る。`curl --http2` で `HTTP/2 200`。HTTP/3 は応答の `Alt-Svc: h3=":8543"` を確かめ、実接続は `openssl s_client -quic -alpn h3` か Playwright の Chromium で確かめる（手元の curl は HTTP3 無し）。アクセスログが JSON で 1 行 1 要求。
- 18.5: 証明書が手元の CA で検証できる（`openssl verify -CAfile`）。ACME の構成で更新を 1 回起こし、ログに更新の行が出る。
- 18.6: `bastion/tests/test_bastion.sh` が通る: `ssh -F infra/bastion/ssh_config internal true` が 0、踏み台を経ない直の接続（段 B）か期限切れの証明書が拒まれる、`-L` で `wiki-stdlib` の `/healthz` が 200、監査ログに鍵の指紋と転送先の行がある、fail2ban が 5 回の失敗で ban の行を出す。
- 全節: `mise run md:lint` の警告 0。終了後に 8010・8180・8543・8280・8643・2201・2202 の待ち受けが残らない（`ss -ltnu`）。`git diff --cached` に `*.key`・`*.pem`・ホームのパスが 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: `mise.toml` に `caddy`・`mkcert`・`step` を足し、タスク `proxy:run`・`proxy:test`・`bastion:up`・`bastion:test`・`bastion:down` を足してよいか。`run.py` に「起動せず `--base` の URL に当てる」モードがあれば使う（無ければ Hurl を直接呼ぶ）。nginx を Homebrew で入れる例外を認めてほしい。
- 第 4 章から: 自己署名の証明書の手順と `log/local/certs/` の置き場を受け取る。境界は「TLS の仕組み＝第 4 章、証明書の発行・配布・更新＝第 18 章」。
- 第 16 章から: WebSocket の中継の題材（FastAPI 2 プロセス、Phoenix 2 ノード）と起動の手順を受け取る。nginx 1.31.0 から HTTP/2・HTTP/3 の要求で `Upgrade` などを拒む点を、16 章の RFC 8441 の解説と突き合わせたい。
- 第 19 章へ: 段 C の 3 台（外・踏み台・内）を作れる形（VM かコンテナ、ネットワークの分け方）を用意してほしい。この章は `infra/bastion/` の設定ファイルをそのまま配れるようにしておく。
- 第 20 章へ: `infra/proxy/` と `infra/bastion/` を入力にしてコード化してほしい（変数にする値: ポート、上流、ドメイン、CA の公開鍵）。
- 第 13 章へ: プロキシの設定ミス（`X-Forwarded-For` の信用、`alias` のパス、オープンプロキシ）の事例はそちらで扱い、ここからはリンクする。第 26 章へ: JSON のアクセスログの形を負荷試験の集計に使ってほしい。
- 第 2 章へ: 6 の slug を予約。`tls-1-3`（第 4 章）と `x509-certificate`（この章）の境界をそれで確定したい。

## 13. リスクと未決事項

- 段 B の sshd が名前空間で動かない恐れ（3.3）。動かなければ踏み台の隔離は段 C（ユーザー）だけになる。
- Homebrew の nginx は mise の版の固定に乗らない。`brew pin nginx` と ADR で補う。nginx-acme は動的モジュールのビルド（Rust）が要り、bottle と合うか【未確認】。
- Caddy の HTTP/3 は UDP を使う。WSL の UDP と Windows 側のブラウザからの到達は【未確認】で、検査は WSL の中だけで閉じる。
- ユーザーに聞くこと:
  1. nginx を Homebrew で入れてよいか（mise に無いため）。だめならソースからのビルドにする。
  2. 段 C（VM かコンテナで 3 台）をどちらで作るか。第 19 章の決定に合わせてよいか。
  3. 今の代替のうち、実際に手で試すもの（Tailscale は手元に入っている。Cloudflare Tunnel はアカウントが要る）。

## 14. 出典

確認日はすべて 2026-12-09。

- nginx の版（mainline 1.31.10、stable 1.30.8）: <https://nginx.org/en/download.html>。変更点（1.31.10 は 2026-11-23、`sticky` は 1.29.6、ECH は 1.29.4、1.31.0 の HTTP/2・HTTP/3 での `Upgrade` などの拒否）: <https://nginx.org/en/CHANGES>
- Homebrew の nginx（1.31.10、`--with-http_v3_module`、既定 8080）: <https://github.com/Homebrew/homebrew-core/blob/HEAD/Formula/n/nginx.rb> と `brew info nginx`
- nginx-acme 0.4.2（11-09 公開。年と対応する nginx の版は【未確認】）: <https://github.com/nginx/nginx-acme/releases>
- Caddy 2.11.9（2026-11-05）・2.11.8・2.11.7: <https://github.com/caddyserver/caddy/releases>。`mise ls-remote caddy` の末尾も 2.11.9
- Caddy の内部 CA と `skip_install_trust`、ルートの置き場（`pki/authorities/local`）: <https://caddyserver.com/docs/automatic-https>
- OpenSSH 10.6p2（2026-11-05）と 10.x の変更（10.0 の ML-KEM 既定と `sshd-auth`、10.2 の `invaliduser` の罰、10.3 の空の principals、10.5 の `ssh-mldsa44-ed25519`）: <https://www.openssh.org/releasenotes.html>
- step-ca 0.30.2（2026-03-23）: <https://github.com/smallstep/certificates/releases>。SSH の CA の機能は同ページに記載が無く【未確認】
- WSL の systemd（`wsl.conf`、`wsl.exe --shutdown`、サービスが WSL を生かし続けない点）: <https://learn.microsoft.com/en-us/windows/wsl/systemd>
- `mise registry`（nginx・step-ca・fail2ban・wireguard は無し。caddy・mkcert・step・cloudflared はあり）、`mise ls-remote`（mkcert 1.4.4、step 0.31.0、cloudflared 2026.12.0）: 手元の mise 2026.10.13 で実行
- fail2ban 1.1.1: `brew info fail2ban`（上流のリリースノートは【未確認】）
- 手元の確認（`sshd -t` の非 root での成功、`unshare -rn` の中の nft と veth）: 2026-12-09 に実行
- Tailscale・WireGuard・Cloudflare Tunnel と Access・AWS Systems Manager の Session Manager の現行の仕様: 18.7 のセッションで一次情報を確かめる【未確認】
