# 第 19 章 仮想化とコンテナ — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・`app.toml`）、第 8 章（`wiki-fastapi`）、第 9 章（`wiki-axum`）、第 10 章（`wiki-nethttp`）、第 2・3 章（用語とカード）。第 18 章（踏み台）と第 20 章（IaC）がこの章に依存する
- 見積もり: 節 7 個、セッション 7 回（うち 2 回はユーザーの作業待ちを含む）

## 1. ねらい

- VM とコンテナの違いを、ハイパーバイザの型（Type 1・Type 2）、名前空間と cgroups v2、イメージのレイヤと OCI の 3 つの仕様（image・runtime・distribution）で説明できる。
- WSL2・Hyper-V・VirtualBox・WSL コンテナ（wslc）が、Windows の同じハイパーバイザの上でどう並ぶかが分かり、共存の注意を言える。
- Containerfile をマルチステージで書き、共通お題の実装のイメージを小さく・root 以外で動かし、大きさと起動の時間を数字で比べられる。
- rootless の Podman（pod、Quadlet、Docker 互換の API）と Docker の CLI・Compose の関係が分かる。
- 1 ノードの Kubernetes（kind）で Deployment・Service・ConfigMap・Secret・Gateway API を動かし、Kustomize と Helm で同じものを書き分けられる。

## 2. 範囲

- やること: 名前空間と cgroups の手作業の観察、OCI のマニフェストの読み方、rootless Podman、Containerfile・マルチステージ・`.containerignore`、Docker CLI と Compose（Podman のソケットに向ける）、Quadlet、wslc、Hyper-V と VirtualBox の手順書、kind、Deployment・Service・ConfigMap・Secret・Gateway API、Kustomize、Helm、共通お題 3〜4 実装のイメージの比較。
- やらないこと: 本番の K8s の運用（HA、etcd のバックアップ、RBAC の設計）、サービスメッシュ、Ingress NGINX（2026-03 に保守終了。読み物で触れるだけ）、イメージの署名と SBOM の本格的な運用（第 13 章に依頼）、踏み台とリバースプロキシ（第 18 章）、IaC からの構築（第 20 章）、性能の比較表（第 26 章）、Kamal と `mix release`（第 18 章）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 19.1 仕組みを素手で | `infra/containers/lab/{ns_demo.sh,cgroup_demo.sh,oci_inspect.sh,test_lab.sh}` | `unshare` の user・pid・mount 名前空間、`systemd-run --user --scope -p MemoryMax=` による cgroup v2、マニフェストとレイヤ、ハイパーバイザの型 | util-linux の `unshare`（sudo なしで動くことを確認済み）、systemd 259、crane 0.22.1（mise） |
| 19.2 Hyper-V と VirtualBox | `content/chapters/19-virtualization-containers/windows/{hyper-v.md,virtualbox.md}`（ユーザー用チェックリスト） | Virtual Machine Platform は Hyper-V の一部、WHP の上の VirtualBox、入れ子の仮想化、Default Switch と mirrored ネットワーク | VirtualBox 7.2.22（2026-10-20）、Hyper-V（Windows の版による） |
| 19.3 rootless Podman | `infra/containers/podman/{pod-wiki.sh,kube/wiki-pod.yaml}`、`infra/containers/quadlet/wiki-stdlib.container` | subuid と newuidmap、pasta、pod と infra コンテナ、`podman kube generate/play`、Quadlet と `systemctl --user` | Podman 5.7.0（Ubuntu 26.04 の apt。上流は 6.2.1） |
| 19.4 イメージを作って比べる | `infra/containers/<id>/{Containerfile,app.toml}`、`infra/containers/measure.py`、`infra/containers/results.json`、`infra/containers/compose.yaml` | マルチステージ、ベースの選び方（slim・distroless・scratch）、キャッシュのマウント、非 root、レイヤの順序、Docker 互換の API | docker-cli 29.10.1・docker-compose 5.8.1・hadolint 2.16.1・dive 0.13.1（mise） |
| 19.5 WSL コンテナ（wslc） | `content/chapters/19-virtualization-containers/windows/wslc.md`（ユーザー用）、結果を書く表 | wslc のセッション VM、`settings.yaml`、virtiofs と Consommé、WSL のディストロとの違い | WSL 2.9.3 以上（GitHub の最新は 3.0.5、2026-11-03） |
| 19.6 kind で K8s | `infra/k8s/kind/cluster.yaml`、`infra/k8s/base/`（Kustomize）、`infra/k8s/overlays/{dev,lowmem}/`、`infra/k8s/wiki-stdlib/app.toml` | Pod・Deployment・Service・ConfigMap・Secret・probe・resources、イメージの読み込み、Kustomize の overlay | kind 0.33.0（既定 K8s 1.37.0）、kubectl 1.37.3、kustomize 5.8.3、kubeconform 0.8.0（すべて mise） |
| 19.7 Gateway API と Helm | `infra/k8s/gateway/{gateway.yaml,routes.yaml}`、`infra/k8s/charts/wiki/`（Helm chart） | Ingress から Gateway API への移行、GatewayClass・Gateway・HTTPRoute、Helm の values と template、Kustomize との使い分け | Gateway API 1.7.0、cloud-provider-kind 0.12.0（代わりに Envoy Gateway 1.10.0）、Helm 4.3.3 |

### 3.1 エンジンの方針

- WSL の中の既定のエンジンは **rootless Podman**。Docker の節も、mise で入れた `docker`・`docker-compose` を Podman の Docker 互換ソケット（`systemctl --user enable --now podman.socket`、`DOCKER_HOST=unix://$XDG_RUNTIME_DIR/podman/podman.sock`）に向けて動かす。Docker Engine と Docker Desktop の連携は使わない（RAM と sudo を避ける。13 の問 1）。
- 上流の Podman 6 は Linux 用に `podman-remote` の静的バイナリしか配っておらず（mise の `podman` もこれ）、本体は apt の 5.7.0 を使う。6 の破壊的変更（slirp4netns・cgroups v1・iptables・CNI の廃止、CNCF の組織への移転）は読み物で扱う。
- ファイル名は `Containerfile`（Podman と wslc の慣習。`docker build -f` でも読める）。ビルドの文脈は実装のディレクトリで、他章のディレクトリには書き込まない: `podman build -f infra/containers/wiki-stdlib/Containerfile --ignorefile infra/containers/wiki-stdlib/.containerignore -t localhost/wiki-stdlib:ch19 src/Python/wiki-stdlib`。

### 3.2 比べるイメージ（19.4）

| id | 元の実装 | 段 | 最後のベース（案） |
| --- | --- | --- | --- |
| `wiki-stdlib` | `src/Python/wiki-stdlib` | 1 段 | `python:3.15-slim` と distroless の Python を両方作って比べる |
| `wiki-fastapi` | `src/Python/wiki-fastapi` | 2 段（`uv sync --locked --no-dev` → `.venv` を写す） | `python:3.15-slim` |
| `wiki-nethttp` | `src/Go/wiki-nethttp` | 2 段 | SQLite のドライバが純 Go なら `scratch`、cgo なら distroless の `base`【未確認: 第 10 章の選択】 |
| `wiki-axum` | `src/Rust/wiki-axum` | 2 段（`CARGO_BUILD_JOBS=2`、`--mount=type=cache`） | distroless の `cc` |

`measure.py`（Python 標準ライブラリだけ）は、`podman image inspect` の大きさ、`podman run` から `/healthz` が 200 を返すまでのミリ秒（5 回の中央値）、`podman stats --no-stream` のメモリを測り、`results.json`（`[{"id","image_bytes","startup_ms_median","mem_bytes","engine":"podman 5.7.0","measured_at"}]`）に書く。測るのは 1 個ずつ。

### 3.3 コンテナで契約テストを通す

`infra/containers/<id>/app.toml` の `start` を `podman run --rm --name <id>-ctr -p 127.0.0.1:$PORT:8080 -e PORT=8080 -e HOST=0.0.0.0 -e WIKI_DB=/tmp/wiki.db localhost/<id>:ch19` にし、`mise run wiki:test infra/containers/<id>` で L2 を確かめる。コンテナの中では `0.0.0.0` で待つ必要があるので、`HOST` の環境変数を第 0 章に依頼する（12）。K8s では `start` を `kubectl port-forward svc/wiki-stdlib $PORT:80` にした `infra/k8s/wiki-stdlib/app.toml` で同じテストを当てる。

### 3.4 kind の形（RAM 7 GB）

- 1 ノード（control-plane だけ）。`KIND_EXPERIMENTAL_PROVIDER=podman systemd-run --scope --user kind create cluster --config infra/k8s/kind/cluster.yaml`。systemd は 259 なので `Delegate=yes` の追加は要らない。
- `~/.config/containers/containers.conf` に `pids_limit = 65536` と `log_driver = "k8s-file"`（kind の rootless の文書の回避策）を書くのはエージェントでよい。
- イメージは `podman save localhost/wiki-stdlib:ch19 -o /tmp/w.tar && kind load image-archive /tmp/w.tar`。`imagePullPolicy: IfNotPresent`。
- SQLite なので `replicas: 1`、DB は `emptyDir`。`resources.limits.memory` は実装ごとに 128〜256 Mi。overlay `lowmem` は CoreDNS を 1 個にし、使わないときは `kind delete cluster` で消す。
- 作る前に `free -m` の available が 3000 以上かを見て、足りなければ他のアプリを止める。ノードの実際の使用量は `podman stats` で測って解説に書く【未確認: 見込み 1〜1.5 GB】。

## 4. 共通お題との関係

L0〜L2 の既存の実装をコンテナと K8s に載せるだけで、アプリのコードは変えない（変える必要が出たら持ち主の章に依頼する）。完了は「コンテナ版と K8s 版で `wiki:test` が L2」。Gateway API では `wiki-stdlib` と `wiki-nethttp` を同じ Gateway の後ろにホスト名で振り分け（`stdlib.wiki.localhost`、`go.wiki.localhost`）、`curl -H 'Host: …'` の `/healthz` の `framework` で振り分けを確かめる。

## 5. ポータルへの載せ方

- カード 1: タイトル「同じ Wiki を箱に詰める — コンテナと K8s」、概要「4 つの実装をコンテナにして、イメージの大きさと起動の速さを比べ、kind の上で動かす。」（47 字）、サムネイルは `results.json` の棒グラフ（第 1 章の島で描いたものを撮る）。
- カード 2: タイトル「VM・WSL・wslc の地図」、概要「Hyper-V の上に WSL2、VirtualBox、WSL コンテナがどう並ぶかを図と手順で確かめる。」（43 字）、サムネイルは構成図（SVG）。
- 島の案: `results.json` を読む「イメージの大きさ×起動時間」の散布図。同じ JSON を第 26 章が使う。

## 6. 用語の候補

`virtual-machine`（仮想マシン）、`hypervisor`（ハイパーバイザ）、`type-1-hypervisor`、`type-2-hypervisor`、`hyper-v`、`virtual-machine-platform`、`windows-hypervisor-platform`、`virtualbox`、`nested-virtualization`（入れ子の仮想化）、`wsl2`、`wsl-container`（WSL コンテナ）、`container`（コンテナ）、`linux-namespace`（名前空間）、`user-namespace`、`cgroups`、`oci`、`oci-image`、`image-layer`（レイヤ）、`container-registry`、`containerfile`、`multi-stage-build`、`distroless-image`、`docker`、`docker-compose`、`podman`、`rootless-container`、`pod`、`quadlet`、`kubernetes`、`kind`、`pod-k8s`（K8s の Pod）、`deployment`、`k8s-service`、`configmap`、`k8s-secret`、`gateway-api`、`ingress`、`helm`、`kustomize`、`liveness-probe`。

関係の例: `type-1-hypervisor` broader `hypervisor`／`hyper-v` broader `type-1-hypervisor`／`rootless-container` prerequisite `user-namespace`／`gateway-api` alternative `ingress`／`kustomize` alternative `helm`。

## 7. Anki のカードの例

目標 40 枚（穴埋め 26、穴埋め選択 14）。

```yaml
- id: Z-VC-001
  text: プロセスに見える PID や mount の範囲を分ける Linux の仕組みを [[名前空間]] という。
- id: Z-VC-002
  text: rootless のコンテナで UID の範囲を割り当てるため、newuidmap は /etc/[[subuid]] を読む。
- id: Z-VC-003
  text: WSL2 は Hyper-V の一部である Windows の機能「[[Virtual Machine Platform]]」の上で動く。
- id: S-VC-001
  question: Podman で systemd のユニットとしてコンテナを宣言する仕組みは[[]]である。
  choices: ["Quadlet", "Compose", "Kustomize", "Buildah"]
  answer: 1
- id: S-VC-002
  question: Kubernetes で HTTPRoute を Gateway に結び付ける API の群は[[]]である。
  choices: ["Gateway API", "Ingress", "Service", "NetworkPolicy"]
  answer: 1
```

## 8. 小演習の案

1. `wiki-stdlib` の Containerfile で `COPY . .` を依存の導入より前に動かし、1 行だけ変えたときの再ビルドの時間と、キャッシュが効くレイヤの数の違いを `measure.py --build` で比べる。
2. `wiki-nethttp` の最後のベースを `golang` のまま（1 段）にしたイメージを作り、`results.json` で大きさの差を出す。
3. `ns_demo.sh` に network 名前空間を足し、`ip link` にループバックしか無いことを確かめる。
4. Quadlet の `.container` に `Memory=64M` を足し、`systemctl --user show` の `MemoryMax` で効いたことを確かめる。
5. Kustomize の overlay で `wiki-stdlib` の ConfigMap の値（フレームワーク名の表示）を変え、Helm の values で同じことをして差分を比べる。

## 9. 前提と環境

手元の状態（2026-12-09 に読み取りのコマンドで確認）: Ubuntu 26.04.1、カーネル 6.18（WSL2）、cgroup v2、systemd 259（システムは `degraded`。`systemd-resolved` の失敗。`systemctl --user` は `running`）、`/etc/subuid` に `100000:65536` あり、**newuidmap と podman は無い**（apt の候補は podman 5.7.0、uidmap 4.17.4、passt）、`unshare --user --map-root-user` は sudo なしで動く、`/dev/kvm` はあるが kvm のグループに入っていない、`.wslconfig` は `memory=8GB`・`swap=64GB`・`networkingMode=mirrored`、Windows 側に `wslc.exe`・`container.exe`（`/mnt/c/Program Files/WSL/`）と Docker Desktop の CLI がある。

**エージェントができること**（sudo なし）:

- mise で入れる: `kubectl`、`kind`、`helm`、`kustomize`、`kubeconform`、`crane`、`hadolint`、`dive`、`docker-cli`、`docker-compose`、`"go:sigs.k8s.io/cloud-provider-kind"`（mise の登録が無いので go のバックエンド【未確認: 導入の可否】）。この章の最初のセッションで `mise.toml` に足す。
- 19.1 の全部（sudo なし）。podman を入れてもらったあとの 19.3・19.4・19.6・19.7 の全部（`~/.config/containers/` と `~/.config/containers/systemd/` の作成を含む）。
- 読み取りの確認: `command -v newuidmap`、`podman info --format '{{.Host.Security.Rootless}} {{.Host.CgroupsVersion}} {{.Host.NetworkBackend}}'`、`ls -l "/mnt/c/Program Files/WSL/wslc.exe"`。Windows のコマンド（`wslc.exe`・`wsl.exe`・`powershell.exe`）は実行しない。

**ユーザーが行うこと**（sudo・Windows 側・判断）:

- sudo: `sudo apt install podman uidmap passt`（19.3 の前。1 回だけ）。確認はエージェントが `podman run --rm docker.io/library/alpine:3 echo ok` で行う。
- Windows 側: Hyper-V の有効化と VM の作成、VirtualBox の導入、`wsl --update` と wslc の操作、`.wslconfig` と wslc の `settings.yaml` の変更。手順書は 19.2・19.5 でエージェントが書き、ユーザーが結果を表に書き込む。
- 判断: Docker Desktop の WSL 連携を有効にするか（既定は無効のまま）。

**RAM の注意**: wslc のセッションは WSL のディストロとは**別の VM**で、`.wslconfig` は効かず、メモリの既定は Windows の物理メモリの 50%。WSL（8 GB）と同時に使うときは `settings.yaml` の `session.memorySize: 2GB` を勧める。kind・Podman のビルド・Rust のビルドは同時に走らせない。

### 9.1 Windows 側のチェックリスト（19.2・19.5 の骨子）

| 手順書 | ユーザーがすること | 確かめる点（表に書く） |
| --- | --- | --- |
| `hyper-v.md` | Windows の版を見る。Pro 以上なら Hyper-V を有効にし、Quick Create で Ubuntu Server の VM を 1 台（2 GB、2 vCPU） | Hyper-V マネージャが開くか、VM の IP、WSL から `ssh` が届くか（mirrored） |
| `virtualbox.md` | VirtualBox 7.2.22 を入れ、同じ VM を作る | Hyper-V を実行エンジンとして使っているか（VM のログの「NEM」や状態表示の亀のアイコン）、起動の時間、WSL2 と同時に動くか |
| `wslc.md` | `wsl --version`（2.9.3 以上）、`wslc version`、`wslc run --rm hello-world`、`wslc settings` で `memorySize: 2GB`、`wslc build -t wiki-stdlib -f …\Containerfile …`（`\\wsl.localhost\` のパス）、`wslc run -d -p 18080:8080 …` | ビルドの成否と時間、WSL から `curl localhost:18080/healthz` が届くか、WSL の端末から `wslc.exe version` を呼べるか（相互運用）、Linux のパスを渡した `wslc.exe build` の挙動 |

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `ctr-lab-basics` | 19.1 ＋ mise への追加 | 単独。sudo 不要なので最初に |
| 2 | `virt-windows-guides` | 19.2・19.5 の手順書 | 1 と並行できる。ユーザーの実行は後日 |
| 3 | `ctr-podman-rootless` | 19.3 | ユーザーの `apt install` のあと |
| 4 | `ctr-images-compare` | 19.4 | 3 のあと。第 8・9・10 章の実装が L2 になってから（無いものは飛ばして `results.json` に載せない） |
| 5 | `k8s-kind-basics` | 19.6 | 4 のあと。ほかの重い作業と並行しない |
| 6 | `k8s-gateway-helm` | 19.7 | 5 のあと |
| 7 | `virt-windows-results` | 19.2・19.5 の結果の取り込み、解説とカードの仕上げ | ユーザーが表を埋めたあと |

## 11. 完了の定義

- 19.1: `bash infra/containers/lab/test_lab.sh` が終了コード 0（名前空間の中で `id -u` が 0・`$$` が 1、`MemoryMax=32M` のスコープで 64 MB の確保が OOM で止まる、`crane manifest docker.io/library/alpine:3` の `mediaType` が OCI の index か Docker の manifest list）。
- 19.2・19.5: 手順書の表の「確かめる点」がすべて埋まっている（ユーザーの記入。できない項目は理由つきで「不可」）。`mise run md:lint` の警告 0。
- 19.3: `podman info` が rootless `true`・cgroup `v2`・network `netavark`。`systemctl --user is-active wiki-stdlib.service` が `active` で `/healthz` が 200。`podman kube play infra/containers/podman/kube/wiki-pod.yaml` の後に `/healthz` が 200、`--down` で消える。
- 19.4: `hadolint infra/containers/*/Containerfile` の error 0。全イメージの `Config.User` が空でも `root`・`0` でもない。`mise run wiki:test infra/containers/<id>` が各 id で L2。`results.json` に 3 件以上。`DOCKER_HOST` を Podman に向けた `docker compose -f infra/containers/compose.yaml up -d` で `/healthz` が 200。
- 19.6: `kubectl kustomize infra/k8s/overlays/dev | kubeconform -strict -summary` の invalid 0。`kubectl wait --for=condition=Available deploy/wiki-stdlib --timeout=180s` が成功。`mise run wiki:test infra/k8s/wiki-stdlib` が L2。
- 19.7: `helm lint infra/k8s/charts/wiki` が通り、`helm template … | kubeconform -strict` の invalid 0。2 つのホスト名で `/healthz` の `framework` がそれぞれ正しい。
- 全節: 終了後に kind のクラスタと実行中のコンテナが残らない（`kind get clusters` が空、`podman ps -q` が空）。

## 12. 他章との分担と依頼

- 第 0 章へ: 起動の約束に任意の `HOST`（既定 `127.0.0.1`）を足してほしい。`run.py` の `start` がシェルで `$PORT` を展開するかを明記してほしい。
- 第 8・9・10 章へ: 実装は `HOST`・`PORT`・`WIKI_DB` だけで動き、作業ディレクトリに書き込まないこと。第 10 章は SQLite のドライバ（純 Go か cgo か）を教えてほしい。
- 第 13 章へ: イメージの脆弱性の走査（trivy・grype）と SBOM（syft）を任せる。この章は非 root と最小のベースまで。
- 第 17 章へ: GitHub Actions でのイメージのビルドを入れるかはそちらで決める（この章は手元だけ）。
- 第 18 章へ: 踏み台の演習の土台として、`podman network create --internal` の内側の網と、sshd だけの小さなイメージ（`infra/containers/sshd-target/Containerfile`）を渡す。Hyper-V・VirtualBox の VM も 2 台目の対象に使える。
- 第 20 章へ: `infra/k8s/kind/cluster.yaml`、`infra/k8s/base/`、Helm chart と、Hyper-V の VM の手順を IaC の対象として渡す（kind・kubernetes・helm の provider で同じものを宣言する題材）。
- 第 26 章へ: `results.json` の形（3.2）を渡す。比較表はそちらが持つ。

## 13. リスクと未決事項

- wslc の Compose は GA の時点でまだ無い（`wsl compose up` を準備中と公式が書いている）。19.5 は単体の `build`・`run` までにする。WSL の中から `wslc.exe` を呼ぶことは公式の文書に書かれておらず、GA の記事はコミュニティのラッパーに触れるだけ。パスの変換が効かない見込み【未確認】。
- cloud-provider-kind が rootless Podman で Gateway を立てられるか【未確認】。だめなら Envoy Gateway を Helm で入れ、kind の `extraPortMappings` と NodePort で外に出す。
- apt の Podman 5.7.0 は上流の 6 系より古い。6 の新機能（`podman quadlet` の変更など）は動かさず、読み物にする。
- kind のノードの実測のメモリが見込みより大きければ、19.6・19.7 を GitHub Actions に回す案を第 17 章と相談する。
- ユーザーに聞くこと:
  1. Docker の節を「mise の Docker CLI＋Podman のソケット」で進めてよいか。Docker Desktop の WSL 連携を有効にして本物の Docker Engine も比べたいか。
  2. Windows の版（Home か Pro 以上か）と物理メモリの量。Hyper-V マネージャが使えるかと、wslc の VM に割ける RAM が決まる。
  3. `sudo apt install podman uidmap passt` を実行してもらえるか（19.3 以降の前提）。

## 14. 出典

（確認日はすべて 2026-12-09）

- WSL コンテナの一般提供（2026-09-29。`wslc.exe` と別名 `container.exe`、`wsl --update` で入る、Compose は未対応）: <https://blogs.windows.com/windowsdeveloper/2026/09/29/wsl-containers-now-generally-available/>
- 公開プレビュー（2026-06-29、WSL 2.9.3 のプレリリース、`wsl --update --pre-release`）: <https://devblogs.microsoft.com/commandline/wsl-container-is-now-available-for-public-preview>
- WSL container の文書（WSL 2.9.3 以上、2026-10-16 更新）: <https://learn.microsoft.com/en-us/windows/wsl/wsl-container>。入門（`wslc build`・`Containerfile`）: <https://learn.microsoft.com/en-us/windows/wsl/tutorials/wsl-containers>。設定（`settings.yaml`、既定のメモリは 50%、`.wslconfig` は効かない）: <https://learn.microsoft.com/en-us/windows/wsl/wsl-container-settings>
- wslc の構成（`wslservice.exe`・`wslcsession.exe`、HCS、セッションごとの VHD、virtiofs、Consommé）: <https://devblogs.microsoft.com/commandline/wslc-architecture-deep-dive/>。中で動くコンテナのランタイムの名前は【未確認】
- WSL のリリース（3.0.5、2026-11-03）: <https://github.com/microsoft/WSL/releases>。手元の WSL の版は Windows のコマンドを実行しないため【未確認】（`/mnt/c/Program Files/WSL/` のファイルの日付は 2026-10-29）
- WSL2 と Hyper-V（Virtual Machine Platform、VirtualBox との共存）: <https://learn.microsoft.com/en-us/windows/wsl/faq>
- VirtualBox 7.2.22（2026-10-20）: <https://www.virtualbox.org/wiki/Changelog>。WHP の上での制約の詳細は【未確認】
- Podman 6.2.1（2026-11-24）と 6.0.0（2026-06-24）の破壊的変更: <https://github.com/podman-container-tools/podman/releases>。Ubuntu の候補 5.7.0 は `apt-cache policy podman` で確認
- kind 0.33.0（2026-08-26、既定 `kindest/node:v1.37.0`）: <https://github.com/kubernetes-sigs/kind/releases>。rootless の要件: <https://kind.sigs.k8s.io/docs/user/rootless/>
- Kubernetes 1.37（2026-08-26）: <https://kubernetes.io/blog/2026/08/26/kubernetes-v1-37-release/>。最新のパッチ 1.37.4（2026-12-09）: <https://github.com/kubernetes/kubernetes/releases>
- Ingress NGINX の保守終了（2026-03）: <https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/>。Ingress2Gateway 1.0: <https://kubernetes.io/blog/2026/03/20/ingress2gateway-1-0-release>
- Gateway API 1.7.0（2026-10-29）: <https://github.com/kubernetes-sigs/gateway-api/releases>。cloud-provider-kind 0.12.0 と Gateway API の対応: <https://github.com/kubernetes-sigs/cloud-provider-kind>。Envoy Gateway 1.10.0: <https://github.com/envoyproxy/gateway/releases>
- Helm 4.3.3（2026-12-06）: <https://github.com/helm/helm/releases>。k3d 5.9.0・minikube 1.39.0・k3s 1.37.3+k3s1 は比べた上で不採用（k3d と minikube は Docker か Podman が前提、k3s は root が前提）
- Docker Desktop 4.102.0（2026-12-07、Engine 29.10.1・Compose 5.8.1 は 4.101.0）: <https://docs.docker.com/desktop/release-notes/>。Docker Engine 29.10.1: <https://github.com/moby/moby/releases>
- mise の登録と版（`mise registry`・`mise ls-remote`）: kubectl 1.37.3、kind 0.33.0、helm 4.3.3、kustomize 5.8.3、kubeconform 0.8.0、crane 0.22.1、hadolint 2.16.1、dive 0.13.1、docker-cli 29.10.1、docker-compose 5.8.1、podman 6.2.1（remote のみ）
