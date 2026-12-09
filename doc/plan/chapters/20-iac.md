# 第 20 章 IaC — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（`mise.toml`・`mise run check`・`wiki-stdlib`）。20.4 は第 18 章、20.5・20.6 は第 19 章（Podman と 1 ノードの K8s）、20.7 は第 14・17・21 章とつながる
- 見積もり: 節 8 個、セッション 8 回（20.1〜20.4 と 20.7 はコンテナが無くても進められる）

## 1. ねらい

- 宣言的な構成（あるべき姿を書く）と、plan で差分を見てから apply する流れが分かる。state が「コードと実物の対応表」であり、ロック・ドリフト・秘密の置き場の問題がそこから生じることが分かる。
- プロバイダ・リソース・データソース・変数・出力・モジュール・ワークスペースを使い分けられる。
- `terraform test` と `tofu test` で、モックのプロバイダを使い、認証なしでクラウド向けのコードを検査できる。
- Terraform（BUSL 1.1）と OpenTofu（MPL 2.0）の違いを、ライセンス・機能（state の暗号化、`.tofu` ファイル、Terraform Policy など）・互換性の 3 点で説明でき、同じコードを両方で動かして差を確かめられる。
- 第 18・19 章で手で作った構成を IaC で再現し、手作業との違い（再現性、レビュー、ドリフトの検出）が分かる。
- Ansible（構成管理）と Pulumi（汎用言語の IaC）との立ち位置の違いが分かる。

## 2. 範囲

- やること: `infra/iac/` の下に環境ごとの構成・共有モジュール・テスト・ポリシー・比較スクリプトを作る。local・random・terraform_data で完結する節を先に置き、第 18 章の設定ファイルの生成、Podman と K8s の上の wiki-stdlib、Cloudflare のコード（`validate` とモックのテストまで）、GitHub Actions の雛形と手順書を作る。
- やらないこと: クラウドへの apply（ユーザーが手順書で行う）、HCP Terraform・Spacelift などの SaaS、Terragrunt・Terramate・CDKTF、Ansible と Pulumi の実装（解説の対比表と短いコード片だけ）、K8s クラスタそのものの作成（第 19 章）、Cloudflare の各製品の解説（第 21 章）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 20.1 道具と最初の state | `infra/iac/envs/local/`、`infra/iac/scripts/both.py`、mise のタスク | 宣言的な構成、init・plan・apply・destroy、state、ロック、変数と出力、ロックファイル | Terraform 1.17.3、OpenTofu 1.13.11、hashicorp/local 2.9.1、hashicorp/random 3.9.1、`terraform_data`（組み込み） |
| 20.2 モジュール・ワークスペース・ドリフト・テスト | `infra/iac/modules/site-files/`、`envs/local/tests/*.tftest.hcl` | モジュールの入出力、`terraform.workspace`、`-refresh-only`、`-detailed-exitcode`、`run` ブロック・`mock_provider`・`override_resource` | 同上、hashicorp/null 3.3.2（`terraform_data` との対比だけ） |
| 20.3 state の秘密と暗号化 | `infra/iac/envs/secrets/`（`encryption.tofu` を含む）、`envs/remote-state-example/` | state に平文で入る値、sensitive の限界、ephemeral、OpenTofu の state 暗号化（pbkdf2＋aes_gcm）、リモートの state とロック（解説とコード） | OpenTofu の `encryption` ブロック、S3 バックエンドの `use_lockfile` |
| 20.4 第 18 章の構成を生成する | `infra/iac/envs/servers/`、`modules/nginx-site/`・`modules/caddy-site/`・`modules/bastion-ssh/` | `templatefile`、`for_each`、出力で手書きの設定と一致させる。プロバイダが無くても IaC は「ファイルの生成と差分」から使える | hashicorp/local 2.9.1、第 18 章の nginx・Caddy の版に従う |
| 20.5 コンテナを IaC で | `infra/iac/envs/podman/` | Docker の API を話すプロバイダを Podman のソケットに向ける、`check` ブロック、依存の順序 | kreuzwerker/docker 4.7.0、hashicorp/http 3.6.3、Podman（第 19 章） |
| 20.6 K8s を IaC で | `infra/iac/envs/k8s/` | 1 ノードの K8s に Namespace・Deployment・Service を作る。`kubectl apply` との違い、kubeconfig の扱い | hashicorp/kubernetes 3.6.0（OpenTofu のレジストリの最新は 4.0.0-beta1 なので `~> 3.6` に固定）、kind か k3d（第 19 章） |
| 20.7 クラウドのコード・ポリシー・CI | `infra/iac/envs/cloudflare/`、`infra/iac/policy/`、`.github/workflows/iac.yml`（`workflow_dispatch` だけ）、`infra/iac/RUNBOOK-cloudflare.md` | 認証の要らない検査（fmt・validate・モックのテスト・tflint・conftest）、Terraform Policy、OIDC で鍵を置かない apply（解説） | cloudflare/cloudflare 5.30.0、tflint 0.66.0、conftest 0.71.1、hashicorp/aws 6.75.0（OIDC の例だけ） |
| 20.8 解説・対比・カード | `content/chapters/20-iac/`、`content/cards/20-iac/`、用語 | Terraform と OpenTofu の比較表、Ansible・Pulumi との対比 | Pulumi 3.279.0、ansible（`mise registry` では `pypi:ansible`。版は【未確認】） |

### 3.1 ディレクトリと mise（20.1 で作る）

```text
infra/iac/
  README.md                 # 節ごとの入口、どの env がコンテナを要するか
  scripts/both.py           # 同じ env を terraform と tofu で動かし plan を比べる
  modules/{site-files,nginx-site,caddy-site,bastion-ssh}/
  envs/{local,secrets,remote-state-example,servers,podman,k8s,cloudflare}/
    main.tf variables.tf outputs.tf versions.tf tests/*.tftest.hcl
  policy/*.rego             # conftest で plan の JSON を検査する
```

- ルートの `mise.toml` の `[tools]` に `terraform = "1.17.3"`、`opentofu = "1.13.11"`、`tflint = "0.66.0"`、`conftest = "0.71.1"` を足す（どれも aqua の配布バイナリ）。`[env]` に `TF_PLUGIN_CACHE_DIR`（`~/.cache/iac-plugins`。無ければタスクで作る）を置き、env の間でプロバイダを使い回す。
- タスク: `iac:fmt`（`tofu fmt -check -recursive infra/iac`）、`iac:check`（コンテナの要らない env の全部に、両方の道具で `init -backend=false`・`validate`・`test`）、`iac:both <env>`（`python3 -I infra/iac/scripts/both.py <env>`）。`check` に `iac:fmt` と `iac:check` を足す。
- 正の道具は OpenTofu とし（13 の問 2）、`.terraform.lock.hcl` は tofu が作ったものをコミットする。`both.py` は env を一時ディレクトリへ `terraform/` と `tofu/` の 2 つに写し（`.terraform*` と state を除く）、それぞれで `init`・`plan -out`・`show -json` を行い、`resource_changes` の `address` と `change.actions` を並べて比べる。差が無ければ終了コード 0、あれば差を表で出して 1。
- tofu 専用の機能は `*.tofu` に書く（同じ名前の `.tf` があると tofu は `.tofu` を優先し、terraform は `.tofu` を読まない）。これで 1 つの env を両方で動かしたまま差を見せる。

### 3.2 各節の作り（作業者向け）

- 20.1: `envs/local` は `random_pet` で名前を作り、`local_file` で `out/<workspace>/index.html` と `site.json` を書き、`terraform_data` の `triggers_replace` で内容の変化に反応させる。変数は `site_title`（`validation` ブロックつき）、出力は生成したパスと内容の SHA-256。ロックの実演: `terraform_data` に `local-exec` の `sleep 20` を付けた変数 `slow = true` で apply を流し、別の端末の `plan` が「Error acquiring the state lock」で落ちることを解説の再現手順に書く。
- 20.2: 20.1 のファイル生成を `modules/site-files` に移し、`moved` ブロックで state を壊さずに移す。`workspace new dev`・`prod` で出力先が分かれることを見せる。ドリフト: 生成した `index.html` を手で書き換え、`plan -detailed-exitcode` が 2 を返すこと、`apply -refresh-only` との違い。テスト: `tests/unit.tftest.hcl`（`command = plan`、`mock_provider "local"`、`expect_failures = [var.site_title]`）と `tests/apply.tftest.hcl`（実際に一時ファイルを作って消す）。
- 20.3: `random_password` を `local_file` に渡すと、`sensitive` を付けても state には平文で残ることを `grep` で見せる。`encryption.tofu` に `key_provider "pbkdf2"`（パスフレーズは環境変数 `TF_VAR_state_passphrase` から）と `method "aes_gcm"` を書き、tofu で apply した state から同じ `grep` が 0 件になること、terraform はその state を読めないこと（互換の限界）を見せる。Terraform 側の対策として ephemeral 値と write-only の引数を解説する（local・random のどのリソースが対応するかは作業時に確かめる）。`remote-state-example` は S3 互換のバックエンド（`use_lockfile = true`、Cloudflare R2 に向ける例）のコードだけで、`init` しない。
- 20.4: 第 18 章の手書きの `nginx.conf`・`Caddyfile`・`ssh_config`（踏み台の `ProxyJump`）を `templatefile` で生成し、`out/` と第 18 章の正のファイルを `diff -u` で比べて差 0 にする。サイトの一覧を `map(object)` の変数にし、`for_each` で 1 サイト足すと 3 種の設定が揃って増えることを見せる。第 18 章が nginx・Caddy を入れていれば `nginx -t -c`・`caddy validate` も通す（無ければ飛ばす）。
- 20.5: `provider "docker" { host = var.docker_host }`（既定は `unix:///run/user/<uid>/podman/podman.sock`）。`docker_image` は第 19 章が作った `localhost/wiki-stdlib:<tag>` を `keep_locally = true` で参照し、`docker_container` を `127.0.0.1:18080` に出す。`check "healthz"` で `data "http"` から `/healthz` が 200 かを見る。`docker_network` と volume で SQLite のファイルを外に出す。
- 20.6: `provider "kubernetes" { config_path = var.kubeconfig, config_context = var.context }`。`kubernetes_namespace_v1`・`kubernetes_deployment_v1`（replicas 1、`readiness_probe` に `/healthz`）・`kubernetes_service_v1`（NodePort）。イメージは第 19 章の手順でクラスタに読み込み済みとする。`kubectl apply -f` で同じものを作った場合との違い（削除の追跡、ドリフト）を解説する。
- 20.7: `envs/cloudflare` は DNS レコード、R2 のバケット、Workers のルートの 3 つ程度（中身は第 21 章と合わせる）。トークンは変数で受け、コードに書かない。`tests/mock.tftest.hcl` で `mock_provider "cloudflare"` を使い `command = plan` だけを回す。`policy/` には「`cloudflare_dns_record` は `proxied = true`」「`local_file` の出力先は `out/` の下」の 2 本の Rego を書き、`tofu show -json plan.out | conftest test -p infra/iac/policy -` で確かめる。Terraform 1.17 で GA になった Terraform Policy（`-policies`）は解説で触れる。`.github/workflows/iac.yml` は `workflow_dispatch` だけで、両方の道具で fmt・validate・test を回す（apply しない）。OIDC の例は `envs/remote-state-example` に AWS の `assume_role_with_web_identity` を書く解説だけにする。`RUNBOOK-cloudflare.md` はユーザーがトークンを作り `plan`→`apply`→`destroy` する手順書。

## 4. 共通お題との関係

- 用語集 Wiki の新しい実装は作らない。代わりに第 0 章の基準実装 `wiki-stdlib`（第 19 章でコンテナにしたもの）を IaC で起動し、20.5・20.6 の完了の条件に `mise run wiki:test` の L0 を当てる（`run.py` に「起動済みの URL に当てる」動きがあればそれを使い、無ければ `curl -fsS <url>/healthz` で代える）。
- 20.1・20.2 の `site-files` は `seed.test.json` の用語の数と名前を読んで静的な一覧 HTML を作る（`jsondecode(file(...))`）。データの取り込みを IaC の側で見せる小さな題材にする。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| 第 20 章 IaC | 同じコードを Terraform と OpenTofu で動かし、ファイルからコンテナ・K8s・クラウドまで宣言で作る。 | `both.py` の比較表を撮ったもの |
| iac-podman | Podman のソケットに Docker のプロバイダを向け、用語集 Wiki を宣言だけで起動して検査する。 | `terraform graph` の図 |

- 島の案: plan の JSON（`show -json`）を読み、リソースごとの作成・変更・削除を色分けした表を出す小さな島。20.2 のドリフトの前後の 2 つの JSON を並べる。
- 1.16 で入った `terraform graph` の Mermaid 出力【未確認: 引数の名前】を章ページの図に使う。

## 6. 用語の候補

`infrastructure-as-code`（IaC）、`declarative-configuration`（宣言的な構成）、`terraform`、`opentofu`、`hcl`、`provider`（プロバイダ）、`resource`（リソース）、`data-source`、`terraform-state`（state）、`state-locking`（state のロック）、`remote-state`（リモートの state）、`state-encryption`（state の暗号化）、`execution-plan`（plan）、`apply`、`configuration-drift`（ドリフト）、`refresh-only`、`module`（モジュール）、`input-variable`、`output-value`、`workspace`（ワークスペース）、`dependency-lock-file`（`.terraform.lock.hcl`）、`provider-registry`、`terraform-test`、`mock-provider`、`check-block`、`moved-block`、`import-block`、`sensitive-value`、`ephemeral-value`、`policy-as-code`、`open-policy-agent`、`rego`、`tflint`、`bsl-license`（BUSL 1.1）、`mpl-2-0`、`immutable-infrastructure`、`ansible`、`pulumi`、`gitops`、`oidc-workload-identity`。

関係の例: `opentofu` alternative `terraform`／`state-locking` prerequisite `terraform-state`／`configuration-drift` related `refresh-only`／`rego` broader `policy-as-code`／`mock-provider` broader `terraform-test`。

## 7. Anki のカードの例

目標 36 枚（穴埋め 24、穴埋め選択 12）。

```yaml
- id: Z-F20-001
  text: terraform plan に -detailed-exitcode を付けると、差分があるときの終了コードは [[2]] になる。
- id: Z-F20-002
  text: OpenTofu は同じ名前の .tf と .tofu があると [[.tofu]] のほうだけを読む。
- id: Z-F20-003
  text: Terraform は 1.6 から、ライセンスを MPL 2.0 から [[BUSL 1.1]] に変えた。
- id: S-F20-001
  question: state を暗号化する機能を本体に持つのは[[]]である。
  choices: ["OpenTofu", "Terraform", "Ansible", "kubectl"]
  answer: 1
- id: S-F20-002
  question: 実物を変えずに、手作業による変更を state に取り込むだけの操作は[[]]である。
  choices: ["apply -refresh-only", "plan -destroy", "state rm", "init -upgrade"]
  answer: 1
```

## 8. 小演習の案

1. `envs/local` の `site_title` に「40 字以内」の `validation` を足し、`tests/unit.tftest.hcl` に `expect_failures` の `run` を 1 つ足して両方の道具で通す。
2. `modules/site-files` に `count` ではなく `for_each` でページを増やす変数を足し、1 ページ消したときに他のページが作り直されない理由を plan で示す。
3. 20.4 の `sites` に 1 サイト足し、nginx・Caddy・ssh_config の 3 つが揃って増えることを `diff` で確かめる。
4. `policy/` に「`docker_container` の `ports` は `127.0.0.1` だけに出す」Rego を足し、`0.0.0.0` にした plan が落ちることを確かめる。
5. `envs/secrets` の暗号化のパスフレーズを変える（`fallback` で古い鍵から移す）手順を書いて実行する。

## 9. 前提と環境

- エージェントができること: mise での terraform・tofu・tflint・conftest の導入、`init`（レジストリからのプロバイダの取得。認証は要らない）、local・random・terraform_data・docker・kubernetes の手元での apply と destroy、`validate`・`test`（モック）・ポリシーの検査、手順書の作成。
- ユーザーが行うこと: Cloudflare の API トークンの作成と `plan`・`apply`・`destroy`（`RUNBOOK-cloudflare.md`）、R2 や S3 にリモートの state を置くかどうか、AWS などで OIDC のロールを作ること、GitHub Actions の有効化と Secrets・Environments の設定、Podman と K8s の導入で sudo が要る部分（第 19 章の手順）。
- RAM 7 GB: 20.6 は K8s のノード 1 個とアプリ 1 個だけ。20.5 と 20.6 を同時に動かさない。各節の最後に `destroy` して、`podman ps`・`kubectl get all -n wiki` が空であることを確かめる。
- 手元にコンテナの実行環境が無い。20.5・20.6 は第 19 章のセッションが終わるまで着手しない。順序は 20.1→20.2→20.3→20.4→20.7 を先に、20.5・20.6 を後にする。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `iac-local-basics` | 20.1 | 単独（mise の版と `both.py` を決める） |
| 2 | `iac-modules-tests` | 20.2 | 1 のあと |
| 3 | `iac-state-secrets` | 20.3 | 2 のあと。4 と並行できる |
| 4 | `iac-servers-config` | 20.4 | 第 18 章の設定ファイルが main にあってから。3 と並行できる |
| 5 | `iac-cloud-policy-ci` | 20.7 | 2 のあと。第 21 章のリソースの案があると良い |
| 6 | `iac-podman` | 20.5 | 第 19 章の Podman の節のあと |
| 7 | `iac-k8s` | 20.6 | 6 のあと（RAM のため並行しない） |
| 8 | `iac-docs-cards` | 20.8 | 最後。解説はそれまでの各節が下書きを残す |

## 11. 完了の定義

- 全節: `mise run iac:fmt` が 0。`mise run md:lint` の警告 0。作業記録の「完了の定義の結果」がすべて ○ か対象外。
- 20.1: 新しい worktree で `mise install --locked && mise run iac:check` が 0。`mise run iac:both infra/iac/envs/local` が 0（2 つの道具の plan の差が 0）。`apply` のあと `out/default/site.json` があり、`destroy` のあと無い。
- 20.2: `tofu test` と `terraform test` が両方 pass。`index.html` を書き換えたあと `plan -detailed-exitcode` が 2、`apply` のあと 0。`moved` の適用で作り直しが 0 件（plan の `actions` に `delete` が無い）。
- 20.3: 暗号化なしの state に `random_password` の値が `grep -c` で 1 件以上、`encryption.tofu` ありの state で 0 件。`envs/remote-state-example` は `validate` だけが通る（`init -backend=false`）。
- 20.4: 生成物と第 18 章の正のファイルの `diff -u` が空。サイトを 1 つ足した plan の `create` がちょうど 3 件。
- 20.5: `apply` のあと `curl -fsS http://127.0.0.1:18080/healthz` が `"status":"ok"`、`check` の警告 0。`destroy` のあと `podman ps -a` に該当のコンテナが無い。
- 20.6: `kubectl rollout status deploy/wiki -n wiki` が成功し、NodePort 経由の `/healthz` が 200。`destroy` のあと Namespace が無い。
- 20.7: `envs/cloudflare` で両方の道具の `validate` と `test`（モック）が pass。環境変数に Cloudflare のトークンが無い状態で回す。`conftest test` が正しい plan で 0、違反の plan（演習 4 の形）で 1。`actionlint` などで workflow の構文を確かめる手段があれば通す【未確認: 第 17 章の選ぶ道具】。
- 20.8: ポータルのビルドが通り、リンク切れと用語の参照切れが 0。カードの検証の ERROR が 0。

## 12. 他章との分担と依頼

- 第 0 章へ: `mise.toml` に 3.1 の道具と `TF_PLUGIN_CACHE_DIR` を足してよいか。`run.py` に「起動済みの URL に契約テストを当てる」入口（例 `run.py test --url`）があると 20.5・20.6 の検査が契約テストで揃う。
- 第 14 章へ: GitHub Actions の OIDC の解説を持ってほしい。この章は「IaC の apply を鍵なしで行う」使い道として `remote-state-example` の AWS の例と、Cloudflare が OIDC を受けない場合【未確認】の代わり（Environments の保護つきの Secrets）を書く。
- 第 17 章へ: `iac.yml` を第 17 章の CI の作りに合わせて引き取るか、差分検査（`ci_plan.py`）で `infra/iac/` の変更を拾う行を足してほしい。
- 第 18 章へ: nginx・Caddy・踏み台の正の設定ファイルを `infra/` のどこに置くかを決めてほしい（20.4 が `diff` の相手にする）。テンプレートに変える変数（ドメイン、上流のポート、踏み台のホスト名）をコメントで示してほしい。
- 第 19 章へ: Podman の rootless のソケットの場所、`wiki-stdlib` のイメージ名とタグ、K8s を kind か k3d のどちらにするか、イメージをクラスタに入れる手順、kubeconfig の context 名を決めてほしい。
- 第 21 章へ: Cloudflare のリソースは IaC のコードをこの章が書き、製品の解説と wrangler での操作は第 21 章が持つ。両者の対応表（wrangler の設定と provider のリソース）を第 21 章に置いてほしい。

## 13. リスクと未決事項

- 2 つの道具の差: プロバイダのレジストリ（`registry.terraform.io` と `registry.opentofu.org`）が違うので、ロックファイルのハッシュと解決する版がずれることがある（kubernetes は 3.6.0 と 4.0.0-beta1）。`versions.tf` は `~>` で上限を切り、`both.py` で検出する。
- Podman と kreuzwerker/docker の相性（ビルド、ネットワーク、rootless のポート）は【未確認】。イメージのビルドは IaC でせず第 19 章の `podman build` に任せる。
- Terraform Policy が HCP Terraform なしで手元だけで使えるかは【未確認】。使えなければ解説だけにして、手元の検査は conftest で行う。
- state の暗号化を使うと、その state を terraform で読めなくなる。暗号化は `envs/secrets` だけに閉じ込める。
- ユーザーに聞くこと:
  1. クラウドへの apply の対象は Cloudflare だけでよいか（AWS の S3 と OIDC は解説とコードだけにする）。
  2. 正の道具（ロックファイルと既定のコマンド）を OpenTofu にしてよいか。Terraform は `both.py` での比較と、Terraform にしかない機能の解説に使う。
  3. リモートの state を Cloudflare R2 に置く手順書まで書くか（置くならユーザーがバケットとトークンを作る）。

## 14. 出典

- （確認日はすべて 2026-12-09）Terraform 1.17.3（2026-12-02）、1.17.0（2026-10-21、Terraform Policy の GA、`-minimal-refresh`、`mock_provider` の ephemeral 対応）: <https://github.com/hashicorp/terraform/releases>、<https://raw.githubusercontent.com/hashicorp/terraform/v1.17/CHANGELOG.md>
- Terraform 1.16（destroy 時の actions、子モジュールの import、graph の Mermaid 出力）: <https://www.hashicorp.com/en/blog/terraform-116-completes-actions-lifecycles-and-brings-imports-into-child-modules>（検索結果の要約で確認。本文は【未確認】）
- OpenTofu 1.13.11（2026-11-30）、1.13 の変更（`convert`・`assume…` 関数、実験の `-lint`、winrm の削除、1.13.x の保守は 2027-08-01 まで）: <https://github.com/opentofu/opentofu/releases>、<https://raw.githubusercontent.com/opentofu/opentofu/v1.13/CHANGELOG.md>。1.13.0 の公開日は資料により 2026-09-30 とあるが【未確認】
- ライセンス: Terraform の `LICENSE` は Business Source License（<https://github.com/hashicorp/terraform/blob/main/LICENSE>）、OpenTofu は MPL 2.0（<https://github.com/opentofu/opentofu/blob/main/LICENSE>）。BUSL への変更が 1.6 からであることは一次情報で再確認していない【未確認】
- OpenTofu の CNCF Sandbox 入り（2025-04-23）: <https://www.cncf.io/projects/opentofu/>
- OpenTofu の state 暗号化（pbkdf2・aws_kms・gcp_kms・openbao・external、aes_gcm、fallback）: <https://opentofu.org/docs/language/state/encryption/>
- OpenTofu の `.tofu` 拡張子の優先: <https://opentofu.org/docs/language/files/>。ephemeral: <https://opentofu.org/docs/language/ephemerality/>
- テストとモック: <https://opentofu.org/docs/cli/commands/test/>、<https://developer.hashicorp.com/terraform/language/tests/mocking>、<https://developer.hashicorp.com/terraform/cli/commands/test>
- S3 バックエンドの `use_lockfile`: <https://developer.hashicorp.com/terraform/language/backend/s3>。R2 での互換の設定は【未確認】
- GitHub Actions での自動化: <https://developer.hashicorp.com/terraform/tutorials/automation/github-actions>（setup-terraform・setup-opentofu の版は【未確認】）
- プロバイダの版（Terraform のレジストリ `https://registry.terraform.io/v1/providers/<ns>/<name>` と OpenTofu のレジストリ `https://api.opentofu.org/registry/docs/providers/<ns>/<name>/index.json`）: local 2.9.1、random 3.9.1、null 3.3.2、http 3.6.3、kreuzwerker/docker 4.7.0、kubernetes 3.6.0（OpenTofu 側の最新は 4.0.0-beta1）、cloudflare 5.30.0、aws 6.75.0
- 道具の版は `mise ls-remote` で確認: terraform 1.17.3、opentofu 1.13.11、tflint 0.66.0、conftest 0.71.1、kind 0.33.0、kubectl 1.37.3、k3d 5.9.0、podman 6.2.1、pulumi 3.279.0。`mise registry` で terraform は `aqua:hashicorp/terraform`、opentofu は `aqua:opentofu/opentofu`、ansible は `pypi:ansible`
