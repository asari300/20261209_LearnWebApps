# 第 8 章 Python のフレームワーク — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`seed.json`・契約テスト・ポート）、第 1 章（島の埋め込み）、第 2 章（用語の分類）、第 3 章（カードの集計）、第 26 章（比較の結果）
- 見積もり: 節 6 個、セッション 6 回

## 1. ねらい

- WSGI と ASGI の違いを、同じお題を 3 つのフレームワークと 1 つのサーバ（Granian）で動かして説明できる。
- 「型から検証と文書を作る」（FastAPI）、「最小から足す」（Flask）、「全部入りを使いこなす」（Django）の設計の違いを、同じ L0〜L2 のコードの差で言える。
- 生の SQL（`sqlite3`）、SQLAlchemy 2.1、Django ORM の 3 つで同じ表を扱い、N+1 とマイグレーションの扱いの差が分かる。
- uv でアプリごとに Python の版・依存・ロックを固定し、`uv sync --locked` で再現できる。
- Streamlit（毎回の再実行）と marimo（セルの依存グラフによる反応的な再計算）の実行モデルの違いが分かる。
- marimo を WASM（Pyodide）に書き出し、静的なファイルだけでポータルの島に載せる手順と制約（Python の版、重さ、CSP）が分かる。

## 2. 範囲

やること:

- `src/Python/wiki-{fastapi,flask,django}/`: 共通お題の L0〜L2。HTML と JSON の両方。
- `src/Python/dash-{streamlit,marimo}/`: 同じデータの学習ダッシュボード。marimo は WASM の書き出しまで。
- 解説（WSGI/ASGI、uv、型と Pydantic、Jinja2 と DTL、ORM、管理画面、非同期）、小演習、用語、カード。

やらないこと:

- L3〜L5（第 14・16・23・24 章。候補の提案だけ 12 章に書く）。
- 本番のデプロイ、リバースプロキシ、コンテナ（第 18・19 章）。ORM・マイグレーション・REST の一般論（第 6 章）。CSRF の攻撃の一般論（第 13 章）。
- Streamlit の静的化（stlite）、Flask の拡張の網羅（Flask-SQLAlchemy は使わない）、Django REST framework、Django の非同期 ORM の深掘り。

## 3. 節立て

版はどれも PyPI で 2026-12-09 に確認。全依存が Python 3.15 の x86_64 manylinux の wheel だけで解決することを `uv pip compile --python-version 3.15 --only-binary :all:` で確かめた（実行時の動作は各セッションで確かめる）。

| 節 | 作るもの | そのフレームワークならではの学び | 使う技術と版 |
| --- | --- | --- | --- |
| 8.1 FastAPI | `wiki-fastapi`（ポート 8101） | 型ヒントと Pydantic のモデルから、入力の検証（422）と `/openapi.json` が自動で出る。契約の OpenAPI と突き合わせる | fastapi 0.166.0、pydantic 2.14.4（core 2.50.5）、starlette 1.10.0、uvicorn 0.56.0、sqlalchemy 2.1.10、jinja2 3.1.6 |
| 8.2 Flask | `wiki-flask`（8102） | 最小の 1 ファイルから始め、Blueprint・アプリファクトリ・CSRF（Flask-WTF）を 1 つずつ足す。DB は標準ライブラリの `sqlite3` で生の SQL | flask 3.1.3、werkzeug 3.1.9、flask-wtf 1.3.0、jinja2 3.1.6 |
| 8.3 Django | `wiki-django`（8103） | モデル 1 つからマイグレーション・管理画面・フォームの検証・CSRF が揃う。6.1 の fetch modes（`FETCH_PEERS`）で N+1 を減らす | django 6.1.4、asgiref 3.13.0 |
| 8.4 WSGI と ASGI | 8.1〜8.3 の起動の差（コードは足さない） | 同じ Granian で Flask を `--interface wsgi`、FastAPI を `asgi`、Django を両方で起動し、同期と非同期の違いを見る | granian 2.8.10 |
| 8.5 Streamlit | `dash-streamlit`（8501） | 入力のたびにスクリプト全体が上から再実行される。`st.cache_data` で読み込みを省く | streamlit 1.68.0、altair 6.4.0、pandas 3.1.2 |
| 8.6 marimo | `dash-marimo`（2718）と WASM の書き出し | セルの依存グラフで、変わったセルの下流だけが再計算される。同じ `.py` がアプリ・スクリプト・WASM になる | marimo 0.26.1、altair 6.4.0、polars 2.2.0、Pyodide 314.0.0（CPython 3.14.2） |

共通の道具: uv 0.13.6（手元）、ruff 0.17.6、pytest、httpx（FastAPI の検査）。

3.1 uv の構成: アプリごとに独立させる（workspace にしない）。

- 理由: 1 セッション = 1 アプリで並行に進めるので、共有の `uv.lock` は衝突の元になる。Streamlit と marimo は依存が重く、Wiki の 3 つと版を揃える利点が無い。GlobeMode も独立（`fastapi_fmt`・`streamlit`）で運用できている。
- 各アプリは `pyproject.toml`（`[tool.uv] package = false`、`requires-python = ">=3.15"`。marimo だけ `>=3.14`）、`uv.lock`（コミットする）、`.python-version`、`README.md`（起動・検査・依存の表: 名前 / 版 / ライセンス / 出典 URL / 確認日）を持つ。
- ルートの `pyproject.toml` と `.python-version`（3.15）は触らない。共有のコードは作らない（`seed.json` の読み込みは各アプリで 20 行ほど書く。差を見せるのも教材の一部）。
- 3.15 で実行時に失敗する依存が出たら、そのアプリの `.python-version` だけを 3.14 にし、README に理由と戻す条件を書く。

3.2 各アプリの中身（Wiki の 3 つ）。

| 項目 | FastAPI | Flask | Django |
| --- | --- | --- | --- |
| 入口 | `wiki_fastapi/main.py` の `app` | `wiki_flask/__init__.py` の `create_app()` | `wiki_django/`（project）と `terms/`（app） |
| DB | SQLAlchemy 2.1 の ORM（同期の `Session`、`def` の端点。スレッドプールで動くことを解説する） | `sqlite3` と `?` のプレースホルダ | Django ORM とマイグレーション |
| 画面 | `Jinja2Templates` | `render_template`（Jinja2） | DTL（6.0 の template partials を一覧の行に使う） |
| L2 の検証 | Pydantic のモデル（JSON）と同じモデルでフォーム | 手書きの関数 + Flask-WTF のフォーム | `ModelForm` |
| CSRF | 組み込みが無い。`SessionMiddleware` に token を置き、フォームの hidden と照合する依存関数を書く。JSON は `Content-Type: application/json` と `Origin` の照合 | `CSRFProtect` | `CsrfViewMiddleware`（既定） |
| 起動 | `uv run fastapi dev wiki_fastapi/main.py --port 8101` | `uv run flask --app wiki_flask run --port 8102` | `uv run python manage.py runserver 8103` |
| 初期データ | DB が空なら起動時に `seed.json` を読む | `uv run flask --app wiki_flask init-db` | `uv run python manage.py migrate && uv run python manage.py loadseed` |

- DB のファイルは各アプリの `var/wiki.sqlite3`（環境変数 `WIKI_DB` で変える。`var/` はアプリの `.gitignore` に入れる）。`seed.json` の場所は環境変数 `WIKI_SEED`（既定はリポジトリの `spec/wiki/seed.json`）。
- 各アプリの `tests/` に、フレームワークのテストクライアントで L0〜L2 を 1 往復ずつ通す検査を置く（契約テストとは別に、起動せずに回せるもの）。

3.3 ダッシュボード（8.5・8.6 で同じ 4 枚）。

| 枚 | 中身 | データ |
| --- | --- | --- |
| 用語の関係 | 選んだ用語から深さ 1〜2 の関係図（Streamlit は `st.graphviz_chart` に DOT の文字列、marimo は `mo.mermaid`） | `seed.json` |
| 分類別の件数 | 棒グラフ（altair） | `seed.json` |
| カードの枚数 | 章ごと・種類（穴埋め / 選択）ごとの枚数 | 第 3 章の集計（12 章の依頼） |
| 比較の結果 | 実装ごとの起動時間・メモリ・行数 | 第 26 章の結果（無ければ「未生成」と表示） |

## 4. 共通お題との関係

- Wiki の 3 つは L0〜L2 を作り、第 0 章の契約テストを通す。L3〜L5 は作らない。
- 段階 2（縦に 1 本）の候補として FastAPI を推す。`/openapi.json` を契約の OpenAPI（`spec/wiki/`）と突き合わせる検査が、契約そのものの誤りも見つけるため。
- Streamlit と marimo は Wiki を作らず、同じ `seed.json` を読むダッシュボードにする（README 2.1 のとおり）。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイルに写すもの |
| --- | --- | --- |
| Wiki — FastAPI | 型ヒントと Pydantic から検証と OpenAPI が自動で出る、ASGI の用語集 Wiki | 用語の詳細ページと右下のフレームワーク名 |
| Wiki — Flask | 1 ファイルから始め、Blueprint と CSRF を足して育てた WSGI の用語集 Wiki | 検索の結果の一覧 |
| Wiki — Django | モデル 1 つから管理画面とマイグレーションが揃う、全部入りの用語集 Wiki | 管理画面の用語の一覧 |
| ダッシュボード — Streamlit | 入力のたびに上から再実行されるしくみで、用語とカードの数を眺める画面 | 分類別の件数の棒グラフ |
| ダッシュボード — marimo | 変わったセルだけを再計算するノートブックを WASM でブラウザだけで動かす | 用語の関係図 |

島: marimo だけを島にする。`uv run marimo export html-wasm dash.py -o <出力> --mode run` の出力を `src/Astro/portal/public/islands/dash-marimo/` に置き、ポータルは `iframe`（`loading="lazy"`、「起動する」ボタンを押してから `src` を入れる）で開く。起動に 10 秒以上、ブラウザの RSS が約 1 GiB かかる（GlobeMode の S102 の実測）ため、自動では起動しない。出力は生成物としてコミットせず、ポータルのビルドの前に作る。Streamlit はサーバが要るので、サムネイルと起動手順だけにする。

## 6. 用語の候補

`wsgi` WSGI、`asgi` ASGI、`uv` uv、`uv-lock` uv.lock、`pyproject-toml` pyproject.toml、`python-version-file` .python-version、`type-hint` 型ヒント、`pydantic` Pydantic、`fastapi` FastAPI、`starlette` Starlette、`uvicorn` Uvicorn、`granian` Granian、`dependency-injection-fastapi` FastAPI の依存性注入（Depends）、`flask` Flask、`werkzeug` Werkzeug、`application-factory` アプリファクトリ、`blueprint` Blueprint、`flask-wtf` Flask-WTF、`jinja2` Jinja2、`django` Django、`django-template-language` Django テンプレート言語、`template-partials` テンプレートの部分（partials）、`django-orm` Django ORM、`django-admin` Django の管理画面、`django-migrations` Django のマイグレーション、`model-form` ModelForm、`fetch-modes` フェッチモード、`n-plus-one` N+1 問題、`sqlalchemy` SQLAlchemy、`asyncio` asyncio、`threadpool-offload` スレッドプールへの逃がし、`streamlit` Streamlit、`marimo` marimo、`reactive-notebook` 反応的なノートブック、`pyodide` Pyodide、`ruff` Ruff（計 36 語）

関係の例:

- `uvicorn` —仕様→ `asgi`、`werkzeug` —仕様→ `wsgi`
- `asgi` —代替→ `wsgi`
- `fastapi` —前提→ `starlette`、`fastapi` —関連→ `pydantic`
- `django-orm` —代替→ `sqlalchemy`（どちらも 上位 `orm`。`orm` は第 6 章が足す）
- `marimo` —関連→ `pyodide`、`streamlit` —代替→ `marimo`

## 7. Anki のカードの例

目標 40 枚（穴埋め 28、穴埋め選択 12）。置き場は `content/cards/08-python/`。

```yaml
cards:
- id: Z-PY-001
  text: Python の Web サーバとアプリの間の同期の取り決めを[[WSGI]]、非同期の取り決めを[[ASGI]]という。
- id: Z-PY-002
  text: FastAPI は、端点の引数の型ヒントと[[Pydantic]]のモデルから、入力の検証と OpenAPI の文書を作る。
- id: Z-PY-003
  text: Django で自作のモデルを管理画面に出すには、admin.py で admin.site.[[register]] を呼ぶ。
```

```yaml
cards:
- id: Q-PY-001
  question: Flask が土台にしている WSGI のツールキットは [[]] である。
  choices:
  - Werkzeug
  - Starlette
  - Uvicorn
  - asgiref
  answer: 1
- id: Q-PY-002
  question: marimo のノートブックを WASM のページに書き出すコマンドは marimo export [[]] である。
  choices:
  - wasm
  - pyodide
  - html-wasm
  - static
  answer: 3
```

## 8. 小演習の案

1. FastAPI: 用語に `aliases: list[str]`（最大 10 個、各 40 字まで）の検証を足し、違反で 422 が返ることと `/openapi.json` の差分を確かめる。
2. Flask: 検索に `?category=` の絞り込みを足す。文字列の連結で SQL を作った版と `?` の版を並べ、`' OR 1=1 --` で差を確かめる。
3. Django: 管理画面に `list_filter` と `search_fields` を足す。一覧で関連の用語を出すときのクエリ数を `assertNumQueries` で測り、`FETCH_PEERS` か `prefetch_related` で 2 回に減らす。
4. FastAPI: 一覧の端点を `async def` にしたまま同期の SQLAlchemy を呼ぶと、同時の要求で何が起きるかを測り、`def` に戻すか async のエンジンに替える。
5. marimo: 関係の深さのスライダーを足し、どのセルが再計算されるかを確かめる。Streamlit で同じことをしたときの再実行の範囲と比べる。

## 9. 前提と環境

- 要るもの: uv（ある。0.13.6）、CPython 3.15.2（uv の管理下にある）。marimo の検査に CPython 3.14（`uv python install 3.14`。uv が取る）。WASM の検査に Playwright の Chromium（`uv run playwright install chromium`）。
- RAM 7 GB: 同時に起動するアプリは 2 個まで。marimo の WASM の検査（Chromium と Pyodide で約 1 GiB）は単独で回す。Django と Streamlit の起動はそれぞれ 100〜200 MB の見込み【未確認】。
- **エージェントができること**: uv の操作、`uv python install`、Chromium の取得、アプリの起動と検査、`marimo export`、ポータルへの出力の配置。
- **ユーザーが行うこと**: Playwright の `install-deps`（sudo が要る場合）、ブラウザでの見た目の確認、ポータルを公開するかどうかの判断。クラウドは使わない。

## 10. セッション分割

| 順 | `<topic>` | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `py-wiki-fastapi` | 8.1。段階 2 の縦の 1 本を兼ねてよい | 第 0 章の契約が固まった後。単独 |
| 2 | `py-wiki-flask` | 8.2 | 2〜3 は並行できる |
| 3 | `py-wiki-django` | 8.3 | 2〜3 は並行できる |
| 4 | `py-dash-streamlit` | 8.5 | 第 2 章の `seed.json` の後。4〜5 は並行できる |
| 5 | `py-dash-marimo` | 8.6 と WASM の書き出し、島への受け渡し | 第 1 章の島の仕組みの後 |
| 6 | `py-guide` | 8.4 の解説、全体の解説、小演習の解答例、用語、カード | 1〜5 の後 |

## 11. 完了の定義

各アプリのディレクトリで次がすべて通ること。

- 共通: `uv sync --locked`、`uv run ruff check .`、`uv run ruff format --check .`、`uv run pytest` が終了コード 0。
- Wiki の 3 つ: アプリを起動し、第 0 章の契約テスト（L0〜L2）を `WIKI_BASE_URL=http://127.0.0.1:810x` で当てて全件通る。サムネイルが生成される。
- FastAPI: `tests/` に、`/openapi.json` の path と method の組が `spec/wiki/` の OpenAPI と一致する検査がある。
- Django: `uv run python manage.py check` と `uv run python manage.py makemigrations --check --dry-run` が通る。
- 8.4: `uv run granian --interface wsgi`（Flask、Django）と `--interface asgi`（FastAPI、Django）で起動し、`/healthz` が 200 を返す（`py-guide` の手順書に起動のコマンドを並べ、手で 1 回ずつ確かめる）。
- Streamlit: `streamlit.testing.v1.AppTest` でアプリを実行し、例外が無く、用語の件数の表示が `seed.json` の件数と一致する。
- marimo: `uv run marimo check dash.py`、`uv run python dash.py`（全セルを実行）、`uv run --python 3.14 python dash.py` が通る。`marimo export html-wasm` が成功し、検査のスクリプト（GlobeMode の `wasm_check.py` を手本にする）が Chromium で開いて、用語の件数が一致し、ブラウザの RSS の合計が 2 GiB 未満。
- 解説: ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。カード: 検証の ERROR が 0 件。

## 12. 他章との分担と依頼

| 相手 | 依頼・受け取るもの |
| --- | --- |
| 第 0 章 | 契約テストの実行コマンドと `WIKI_BASE_URL` の名前、`/healthz` の応答の形、JSON の書き込みで契約テストが CSRF をどう通すか（token を取る端点か、`Origin` の照合か）、SQLite の表名を全実装で揃えるか（Django は `Meta.db_table` で合わせる）、ポートの割り当て（案: 8101〜8103、8501、2718）、サムネイルを撮るコマンド |
| 第 1 章 | 静的なディレクトリ（約 40〜50 MiB）を `iframe` の島として載せる部品と、ビルドの前に生成物を置く手順 |
| 第 2 章 | `seed.json` に分類（category）の欄を持たせること |
| 第 3 章 | 章ごと・種類ごとの枚数の集計（案: `dist/cards-summary.json`） |
| 第 26 章 | 比較の結果の置き場と形（JSON）。Python の 3 実装の起動時間・メモリを測る対象に入れる |
| 第 6・13 章 | ORM とマイグレーションの一般論、CSRF の攻撃の解説は任せ、この章はフレームワークの使い方だけを書く。FastAPI の自作の CSRF は第 13 章に点検してもらう |
| 第 14・16・23・24 章 | 代表の候補として提案: L3 は Django（組み込みの認証と権限）、L4 は FastAPI（WebSocket）、L5 と MCP は FastAPI（Pydantic と非同期） |
| 第 17 章 | CI でアプリごとに `uv sync --locked` と検査を回すジョブ（marimo の WASM の検査は重いので手動の起動にする案） |

## 13. リスクと未決事項

- 3.15 での実行時の不具合: 解決は wheel だけで通ったが、実行は各セッションで確かめる。Flask・Werkzeug・Jinja2 は分類子に 3.15 を書いていない（版の上限も無い）。
- marimo の WASM は Pyodide 314.0.0（CPython 3.14.2）で動く。手元の 3.15 の文法を使うと書き出しでだけ壊れるので、`uv run --python 3.14` の検査を完了の条件に入れた。Pyodide 315 は alpha（npm の `next` が 315.0.0-alpha.3）。
- WASM で `seed.json` をどう読むか: marimo の `mo.notebook_location()` と書き出しへの `public/` の同梱で読む案【未確認】。altair が Pyodide の上で描けるか【未確認】（pure Python なので入る見込み）。
- Streamlit の `AppTest` が 1.68 で同じ API か【未確認】。`st.graphviz_chart` が graphviz の実行ファイル無しで DOT の文字列を描けるか【未確認】。
- FastAPI の CSRF は自作になるため、誤ると L2 の安全の見本として逆効果になる。第 13 章の点検を通すまで「見本」と書かない。

ユーザーに聞くこと:

1. 段階 2 の縦の 1 本を FastAPI で行ってよいか（ほかの言語の章と取り合いになる）。
2. marimo の島は `--offline`（Pyodide とパッケージを同梱、約 50 MiB、外への要求 0 件）と CDN 読み込み（小さいが jsdelivr・PyPI へ要求が出る）のどちらにするか。
3. Streamlit をポータルではサムネイルと起動手順だけにし、stlite（ブラウザ版）は扱わないでよいか。

## 14. 出典

確認日はすべて 2026-12-09。

- PyPI の JSON（版、公開日、`requires_python`、wheel の tag）: <https://pypi.org/pypi/fastapi/json>、<https://pypi.org/pypi/flask/json>、<https://pypi.org/pypi/django/json>、<https://pypi.org/pypi/streamlit/json>、<https://pypi.org/pypi/marimo/json>、<https://pypi.org/pypi/pydantic/json>、<https://pypi.org/pypi/pydantic-core/json>、<https://pypi.org/pypi/sqlalchemy/json>、<https://pypi.org/pypi/jinja2/json>、<https://pypi.org/pypi/uvicorn/json>、<https://pypi.org/pypi/granian/json>、<https://pypi.org/pypi/werkzeug/json>、<https://pypi.org/pypi/flask-wtf/json>、<https://pypi.org/pypi/starlette/json>、<https://pypi.org/pypi/altair/json>、<https://pypi.org/pypi/polars/json>、<https://pypi.org/pypi/pandas/json>、<https://pypi.org/pypi/ruff/json>
- FastAPI のリリースノート（0.166.0、Python 3.15 の対応、3.10 の打ち切り、Pydantic v1 の処理の削除）: <https://github.com/fastapi/fastapi/blob/master/docs/en/docs/release-notes.md>
- Django 6.1 のリリースノート（Python 3.12〜3.15、6.1.3 から 3.15、fetch modes、DEP 20 による暦の版。7.0 は Django 2028 になる）: <https://docs.djangoproject.com/en/6.1/releases/6.1/>
- Django 6.0 のリリースノート（CSP、template partials、Background Tasks、Python 3.12 未満の打ち切り）: <https://docs.djangoproject.com/en/6.1/releases/6.0/>
- marimo の WASM の文書（使えるパッケージ、制限）: <https://docs.marimo.io/guides/wasm/>
- marimo の frontend が使う Pyodide の版（`"pyodide": "314.0.0"`）: <https://github.com/marimo-team/marimo/blob/main/frontend/package.json>
- Pyodide の変更履歴（314.0.0 は Python 3.14.2、Emscripten 5.0.3、sqlite3 を同梱）: <https://pyodide.org/en/stable/project/changelog.html>
- npm の Pyodide の版（latest 314.0.8、next 315.0.0-alpha.3）: <https://registry.npmjs.org/pyodide>
- 手元での解決の確認: uv 0.13.6 の `uv pip compile --python-version 3.15 --python-platform x86_64-manylinux_2_28 --only-binary :all:`（6 組の依存がすべて解決）
- 手本: GlobeMode の `doc/web-apps.md`、`doc/research/marimo-wasm-2026-11-02.md`（marimo 0.25.1 の WASM の書き出し、RSS 約 1 GiB、`--offline` と CSP の実測）、`src/Python/{fastapi_fmt,streamlit,marimo}/`
