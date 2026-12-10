# 第 25 章 WebGPU と Three.js — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 1 章（ポータル `src/Astro/portal/`、島の登録 `src/islands/registry.ts`、`IslandFrame.astro`、Python の Playwright）、第 2 章（`/glossary/seed.json` の `terms`・`relations`・`categories`）。第 23 章（LLM の基礎）は読み物で参照するだけ
- 見積もり: 節 7 個、セッション 7 回

## 1. ねらい

- Three.js の最小の構成（シーン・カメラ・レンダラ・ジオメトリ・マテリアル・ライト・描画のループ・`dispose`）を自分で組み、glTF の読み込みとアニメーション、カメラの操作を足せる。
- WebGL と WebGPU の違い（状態機械と明示的なパイプライン、GLSL と WGSL、コンピュートの有無）を、素の WebGPU の三角形とコンピュートを書いて説明できる。
- Three.js の `WebGPURenderer`（`three/webgpu`）と TSL で、粒子をコンピュートで動かし、WebGL 2 へ自動で落ちる様子を確かめられる。
- 各ブラウザの WebGPU の対応の現状を一次情報で読み、使えないときの代わりの表示を設計できる。
- GPU の無い環境（WSL、CI）で、ソフトウェア描画で自動に確かめられる範囲と、人が実機で確かめる範囲を分けられる。
- ブラウザの中で LLM や埋め込みを動かす仕組み（WebLLM、transformers.js）と、その重さ（モデルの取得量）を説明できる。

## 2. 範囲

やること:

- ポータルの島 6 個（Three.js 基礎、glTF、素の WebGPU、TSL の粒子、スキルツリー、ブラウザ内の埋め込み）と、GPU の確認ページ `/lab/gpu-check/`。
- Playwright（headless Chromium、SwiftShader）での自動の検査と、Windows のブラウザでのユーザーの確認の手順。
- 解説、ブラウザの対応表、小演習、用語、Anki。

やらないこと:

- React Three Fiber、Babylon.js、物理エンジン、WebXR、ポストプロセス（`EffectComposer` は `WebGPURenderer` で使えない）。名前と位置づけを解説で触れるだけ。
- GLSL の `ShaderMaterial` の詳説（TSL に寄せる）。
- WebLLM の自動の検査（モデルが数百 MB。13 節）。LLM の API・RAG・評価・注入への対策は第 23 章。GPU のハードウェアの構造は第 22 章。

## 3. 節立て

版は 2026-12-09 に `npm view` と手元の Chromium で確かめた（14 節）。`package.json` には完全な版で固定する（TSL の API は版ごとに変わるため）。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 25.1 Three.js の基礎 | `src/islands/three-basics/ThreeBasics.svelte`・`scene.ts`、`src/lib/gpu.ts`（検出）、`tests/test_25_three.py` | シーン・`PerspectiveCamera`・`WebGLRenderer`、`BoxGeometry` と `MeshStandardMaterial`、`DirectionalLight`・`AmbientLight`、`setAnimationLoop`、`OrbitControls`、リサイズ、`dispose` | three 0.187.0（2026-10-30、MIT、依存 0）、@types/three 0.187.0 |
| 25.2 glTF とアニメーション | `src/islands/three-gltf/`、`public/models/<name>.glb` と出典 | `GLTFLoader`、`AnimationMixer`・`AnimationAction`・`Clock`、PBR、環境光（`RoomEnvironment` と `PMREMGenerator`）、Draco と meshopt の役割（解説だけ） | three 0.187.0（`three/addons/loaders/GLTFLoader.js`） |
| 25.3 素の WebGPU | `src/islands/webgpu-raw/`（`triangle.ts`、`compute.ts`、`*.wgsl`）、`/lab/gpu-check/` | `navigator.gpu`、`requestAdapter`・`adapter.info`・`isFallbackAdapter`、`requestDevice`、`GPUCanvasContext.configure`、レンダーパイプライン、WGSL の `@vertex`・`@fragment`・`@compute`、ストレージバッファ、`dispatchWorkgroups`、`mapAsync` での読み戻し | WebGPU（W3C CRD 2026-11-16）、WGSL（W3C CRD 2026-11-28）、@webgpu/types 0.1.74 |
| 25.4 WebGPURenderer と TSL | `src/islands/tsl-particles/`（粒子 1 万〜10 万個をコンピュートで更新） | `import * as THREE from 'three/webgpu'`、`await renderer.init()`、`forceWebGL`、`renderer.backend.isWebGPUBackend`、TSL の `Fn`・`instancedArray`・`compute()`・`renderer.compute()`、ノードマテリアル。素の WebGPU（25.3）の何を肩代わりしているかの対照表 | three 0.187.0（`three/webgpu`、`three/tsl`）。公式の文書は「まだ実験的な状態」と書く |
| 25.5 スキルツリー | `src/islands/skill-tree/`（`layout.ts`、`SkillTree.svelte`）、`content/showcase/skill-tree.yaml` | `InstancedMesh`、`LineSegments`、`Raycaster` での選択、HTML の重ね書きのラベル、決定的な配置、`prefers-reduced-motion` | three 0.187.0（`WebGLRenderer`） |
| 25.6 ブラウザ内の LLM | `src/islands/browser-embed/`（用語の意味の近さ。押してから読み込む）、`/lab/webllm/`（ユーザーが手で動かす） | ONNX Runtime Web、`device: 'webgpu'` と WASM、量子化（`q8`・`q4`）、モデルのキャッシュ（Cache API）、WebLLM の OpenAI 互換 API と Web Worker | @huggingface/transformers 4.3.2、@mlc-ai/web-llm 0.2.89 |
| 25.7 対応の現状と確かめ方 | `content/chapters/25-webgpu-threejs/browser-support.md`、`manual-check.md`（ユーザーの確認の記録表） | 各ブラウザの出荷状況、セキュアコンテキスト、Baseline、ソフトウェア描画の限界 | MDN の Baseline は「Limited availability」 |

### 3.1 置き場所と共通の決まり

- 島はすべて第 1 章の方式に従う: `src/Astro/portal/src/islands/<slug>/` に置き、`registry.ts` に 1 行、`content/showcase/<slug>.yaml`（`kind: client`）を 1 枚。`/lab/<slug>/` は `IslandFrame.astro` が `client:only="svelte"` で描く。
- three は島の中で `await import('three')` か `await import('three/webgpu')` で遅延して読む（GlobeMode の ADR-0043 と同じ。初回の束を増やさない）。
- `src/lib/gpu.ts` に検出の関数を 1 つだけ置く: `detectGpu(): Promise<{ webgpu: { vendor, architecture, isFallbackAdapter } | null, webgl2: boolean }>`。島はこれで分岐し、最上位の要素に `data-backend="webgpu|webgl2|none"` と `data-status="ready|fallback|error"` を付ける。検査はこの属性を見る。
- 島を離れるときは `renderer.dispose()`・geometry・material・texture を破棄する（GlobeMode と同じ）。
- `?test=1` のときは粒子の数を 1/10 にし、自動回転を止める（ソフトウェア描画で時間が掛かるため）。

### 3.2 代わりの表示（決定）

| 島 | 第 1 の道 | WebGPU が無いとき | WebGL も無いとき |
| --- | --- | --- | --- |
| three-basics、three-gltf、skill-tree | `WebGLRenderer` | 影響なし（WebGPU を使わない） | サムネイルの PNG と説明。skill-tree は用語の一覧（分類ごとの `<ul>`）を出す |
| tsl-particles | `WebGPURenderer`（WebGPU） | 同じ部品が WebGL 2 に落ちる。帯に「WebGL 2 で表示中」。コンピュートが WebGL 2 で動かなければ粒子の更新を CPU に替え、数を 1/10 にする | 静止画 |
| webgpu-raw | WebGPU | 「このブラウザでは WebGPU が使えません」と、期待される結果の静止画、コンピュートの結果の表（事前に計算した値） | 同左 |
| browser-embed | `device: 'webgpu'` | `device: 'wasm'` に替えて動かし、所要時間を並べて出す | WASM で動く |

- スキルツリーは章の主役で、どの環境でも見えることを優先して `WebGLRenderer` にする。WebGPU は 25.3・25.4 で学ぶ。
- ソフトウェアのアダプタ（`isFallbackAdapter: true`）のときは帯に「ソフトウェア描画」と出す。

### 3.3 自動の検査でできること（2026-12-09 に手元で確かめた）

手元の Playwright の Chromium（Chrome for Testing 156.0.8078.4、`~/.cache/ms-playwright/chromium-1248`）を headless で起こし、`file://` のページで確かめた。

- WebGL 2: フラグ無しで使える。レンダラは `ANGLE (… SwiftShader Device (Subzero) …)`。
- WebGPU: フラグ無しでは `requestAdapter()` が `null`。`--enable-unsafe-webgpu` だけを付けると、`vendor: google`・`architecture: swiftshader`・`isFallbackAdapter: true` のアダプタと device が取れ、WGSL のコンピュート（256 要素を 2 倍）の読み戻しが正しかった（`chrome --headless=new`）。`chrome-headless-shell` でもアダプタは取れた。
- `--use-angle=swiftshader` などを足すと、かえってアダプタが `null` になった。フラグは `--enable-unsafe-webgpu` の 1 つだけにする。

これに沿って、検査を 2 段に分ける。

- `tests/conftest.py` に、`@pytest.mark.webgpu` の試験だけ `args=["--enable-unsafe-webgpu"]` で Chromium を起こすフィクスチャを足す。印の無い試験はフラグ無しで動くので、そのまま「WebGPU の無いブラウザ」の試験になる。
- 判定は画像の一致ではなく、数と DOM で行う: (1) `data-status`・`data-backend` の値、(2) コンピュートの結果を `<output data-testid="compute-result">` に書かせ、CPU で計算した値と一致、(3) canvas の要素のスクリーンショットを Pillow で読み、背景色と違う画素が 1% 以上（真っ黒・真っ白でない）、(4) `page.on("console")` と `pageerror` で error が 0 件。
- 期待画像との画素の比較はしない（SwiftShader と実機の GPU で結果がずれるため）。
- Firefox と WebKit の Playwright で WebGPU が動くかは【未確認】。自動の検査は Chromium だけにし、WebKit は「WebGL が描ける」だけを確かめる。

### 3.4 ユーザーの確認（Windows 側）

1. エージェントが WSL で `pnpm build && pnpm preview` を起こす（ポート 4321）。
2. ユーザーが Windows の Chrome・Edge（と、あれば Firefox 141 以上）で `http://localhost:4321/lab/gpu-check/` を開く。`localhost` はセキュアコンテキストなので WebGPU が使える。
3. `gpu-check` はアダプタの情報、`features` の数、各島の `data-status` を表にし、「記録をコピー」ボタンで 1 行の JSON を出す。ユーザーはそれをチャットに貼る。
4. エージェントが `content/chapters/25-webgpu-threejs/manual-check.md` の表（日付・ブラウザと版・アダプタ・各島の OK/NG・気づき）に書き写す。
5. スクリーンショットはユーザーが撮りたいときだけ `log/local/`（コミットしない）に置く。ポータルのサムネイルは第 1 章の `shoot.py` が SwiftShader で撮ったものを使う（WebGPU の島は `--enable-unsafe-webgpu` を付けて撮る）。

### 3.5 スキルツリーの形

- データ: 第 2 章の `/glossary/seed.json` の `terms`（`slug`・`ja`・`category`・`chapters`）、`relations`（`{from, type, to}`）、`categories`。進捗は第 1 章の `showcase` の集計から、章ごとの完了（`/progress.json`。12 節で依頼）。
- 配置（`layout.ts`、純粋な関数、依存なし）: 高さ y は語の最小の章番号（学ぶ順に下から積み上がる木）、方位角は分類（11 個を等分）、同じ分類・同じ章の語は小さな円周に並べる。乱数と力学の計算は使わず、同じ入力から同じ座標を返す。
- 描き方: 節点は `InstancedMesh`（球）、辺は `LineSegments`（`broader` と `requires` だけ。`related` は選んだ語のときだけ出す）。点灯は、`chapters` のどれかが完了した語を分類の色、それ以外を灰色にする。分類の色は第 15 章の CSS 変数を `getComputedStyle` で読む。
- 操作: ドラッグで回転、ホイールで拡大、ポインタを乗せると名前、クリックで `/glossary/<slug>/` へ移る。キーボードの利用者のために、canvas の横に同じ語の一覧（リンク）を置く。

## 4. 共通お題との関係

共通お題（L0〜L5）の実装は作らない。代わりに、共通お題のデータ（`seed.json` の用語と関係）を 3D で見せるスキルツリーを作る。ブラウザ内の埋め込み（25.6）は L5 の「用語への質問」の、サーバ無しの小さな版として位置づける（RAG の本体は第 23 章）。

## 5. ポータルへの載せ方

| slug | タイトル | 概要（40〜60 字） | サムネイルに写すもの |
| --- | --- | --- | --- |
| `skill-tree` | スキルツリー | 用語の関係を 3D の木に描き、終えた章の語が分類の色で点灯していく学習の地図 | 斜め上から見た木の全体 |
| `three-basics` | Three.js の基礎 | シーン・カメラ・ライト・マテリアルの最小の組み合わせを、つまみを動かして確かめる | 光の当たった立方体と球 |
| `three-gltf` | glTF とアニメーション | glTF のモデルを読み込み、AnimationMixer で動きを切り替えてカメラで眺める | 動いているモデル |
| `webgpu-raw` | 素の WebGPU | Three.js を使わず、WGSL で三角形を描きコンピュートで配列を計算する最小の例 | 三角形と結果の表 |
| `tsl-particles` | TSL の粒子 | WebGPURenderer と TSL のコンピュートで多数の粒子を動かし、WebGL 2 との差を見る | 渦を巻く粒子 |
| `browser-embed` | ブラウザ内の埋め込み | 小さなモデルをブラウザで動かし、用語の意味の近さを WebGPU と WASM で比べる | 近い語の一覧と所要時間 |

スキルツリーは第 1 章のトップの「27 マスのスタンプ帳」の横に小さく埋める案を第 1 章に出す（初版は `/lab/skill-tree/` だけ）。

## 6. 用語の候補

`threejs`（Three.js）、`webgl`（WebGL）、`webgl2`（WebGL 2）、`webgpu`（WebGPU）、`wgsl`（WGSL）、`glsl`（GLSL）、`gpu-adapter`（アダプタ）、`gpu-device`（デバイス）、`render-pipeline`（レンダーパイプライン）、`compute-shader`（コンピュートシェーダ）、`workgroup`（ワークグループ）、`storage-buffer`（ストレージバッファ）、`bind-group`（バインドグループ）、`vertex-shader`（頂点シェーダ）、`fragment-shader`（フラグメントシェーダ）、`scene-graph`（シーングラフ）、`perspective-camera`（透視投影カメラ）、`mesh`（メッシュ）、`pbr`（物理ベースレンダリング）、`gltf`（glTF）、`skeletal-animation`（スケルタルアニメーション）、`instancing`（インスタンシング）、`raycasting`（レイキャスト）、`orbit-controls`（OrbitControls）、`webgpu-renderer`（WebGPURenderer）、`tsl`（TSL）、`node-material`（ノードマテリアル）、`swiftshader`（SwiftShader）、`angle`（ANGLE）、`fallback-adapter`（フォールバックアダプタ）、`secure-context`（セキュアコンテキスト）、`webllm`（WebLLM）、`transformers-js`（Transformers.js）、`onnx-runtime-web`（ONNX Runtime Web）、`quantization`（量子化）、`text-embedding`（埋め込み）

関係の例:

- `wgsl` 関連 `webgpu`、`glsl` 代替 `wgsl`
- `webgpu-renderer` 仕様 `webgpu`（`implements`）、`webgpu-renderer` 前提 `threejs`
- `tsl` 前提 `node-material`、`compute-shader` 前提 `workgroup`
- `webgpu` 代替 `webgl2`、`webgl2` 上位 `webgl`
- `webllm` 前提 `webgpu`、`transformers-js` 前提 `onnx-runtime-web`

## 7. Anki のカードの例

目標 40 枚（穴埋め 28、穴埋め選択 12）。原稿は `content/cards/25-webgpu-threejs/`。記法は第 3 章の検証器に合わせる。

```yaml
- text: WebGPU で、GPU の実体を選ぶために最初に呼ぶメソッドは navigator.gpu.[[requestAdapter]]() である。
- text: WGSL で、コンピュートシェーダの入口の関数に付ける属性は [[@compute]] である。
- text: Three.js の WebGPURenderer を使うには、three ではなく [[three/webgpu]] から読み込む。
- question: WebGPURenderer で、WebGPU が使えても WebGL 2 の裏側を使わせる設定は [[]] である。
  choices: [forceWebGL, preferWebGL, useLegacy, webgl2Only]
  answer: forceWebGL
- question: glTF のアニメーションを再生するために Three.js が用意するクラスは [[]] である。
  choices: [AnimationMixer, AnimationLoop, Timeline, Tween]
  answer: AnimationMixer
```

## 8. 小演習の案

1. three-basics の `MeshStandardMaterial` を `MeshPhysicalMaterial` に替え、`clearcoat` のつまみを足す。`dispose` の漏れが無いことを `renderer.info.memory` の数で確かめる。
2. webgpu-raw のコンピュートを「2 倍」から「前の要素との和（隣の差）」に変え、`workgroup_size` を 64 から 128 にしたときの `dispatchWorkgroups` の数を直す。試験の期待値も直す。
3. tsl-particles の粒子に重力を TSL の `Fn` で足し、`forceWebGL: true` の版と並べて、帯の表示と動きを比べる。
4. スキルツリーの `layout.ts` に「選んだ語の前提（`requires`）を推移的にたどって光らせる」関数を足し、閉路の無い小さな入力で単体試験を書く。
5. browser-embed で `dtype` を `q8` から `q4` に替え、取得量・所要時間・近い語の順位の違いを表にする。

## 9. 前提と環境

- ツール: 追加なし。node 24・pnpm、uv と Python の playwright（第 1 章）。Chromium は第 1 章が入れたもの（`chromium-1248` が手元にある）。npm の依存は portal の `package.json` に足す（three、@types/three、@webgpu/types、@huggingface/transformers、@mlc-ai/web-llm）。
- RAM 7 GB: SwiftShader は CPU で描くので重い。試験は `?test=1` で粒子を減らし、Playwright の worker は 1 にする（`-p no:xdist`、並列にしない）。transformers.js のモデルは自動の試験では取得しない（`LWA_LLM_TEST=1` のときだけ）。
- glTF のモデルは Khronos の glTF-Sample-Assets から CC0 か CC-BY のものを 1 つ選び、出典とライセンスを `public/models/README.md` に書く（1 MB 以下）。
- **エージェントができること**: 実装、Playwright の試験（WebGL は SwiftShader、WebGPU は `--enable-unsafe-webgpu` のフォールバックアダプタ）、サムネイルの撮影、`pnpm preview` の起動、解説とカード。
- **ユーザーが行うこと**: Windows のブラウザでの見た目の確認（3.4）、実機の GPU での WebGPU の確認、WebLLM のモデルの取得と実行（数百 MB）、Safari（Mac・iPhone）があればその確認。

## 10. セッション分割

| 順 | `<topic>` の候補 | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `threejs-basics` | 25.1 と `src/lib/gpu.ts`、`conftest.py` の印 | 第 1 章の 1.4（島）の後。最初に単独 |
| 2 | `threejs-gltf` | 25.2 | 1 の後。3 と並行できる |
| 3 | `webgpu-raw` | 25.3 と `/lab/gpu-check/` | 1 の後。2 と並行できる |
| 4 | `threejs-webgpu-tsl` | 25.4 | 3 の後（検出と WebGPU の試験の仕組みを使う） |
| 5 | `skill-tree` | 25.5 | 1 の後。第 2 章の 2.4（`seed.json`）の後。2〜4 と並行できる |
| 6 | `browser-llm` | 25.6 | 3 の後 |
| 7 | `webgpu-lesson` | 25.7、解説・小演習・用語・カードの仕上げ、ユーザーの確認の依頼 | すべての後 |

各セッションは自分の節の解説の下書き（`content/chapters/25-webgpu-threejs/<節>.md`）まで書く。触るファイルは自分の `src/islands/<slug>/` と `registry.ts` の 1 行、`content/showcase/<slug>.yaml`、`tests/test_25_<slug>.py` に限る（並行のときの衝突を避ける）。

## 11. 完了の定義

`src/Astro/portal/` で次がすべて成り立つ。

- `pnpm install --frozen-lockfile && pnpm check && pnpm build` が終了コード 0。`astro check` の error が 0 件。
- `pnpm test` が通る。少なくとも `layout.ts`（同じ入力で同じ座標、語の数と節点の数が一致、存在しない slug を指す関係を捨てて数える）と、`gpu.ts` の分岐の試験がある。
- `pnpm preview` を起こし、`uv run pytest tests/ -k "25"` が通る:
  - 印なし（WebGPU 無し）: three-basics・three-gltf・skill-tree が `data-status="ready"`・`data-backend="webgl2"`、canvas の非背景の画素が 1% 以上。webgpu-raw が `data-status="fallback"` で静止画を出す。tsl-particles が `data-backend="webgl2"`。
  - `webgpu` 印: webgpu-raw のコンピュートの結果が CPU の値と一致、tsl-particles が `data-backend="webgpu"`、`gpu-check` が `isFallbackAdapter: true` を表に出す。
  - すべての試験で console の error と `pageerror` が 0 件。three-gltf は 1 秒後と 2 秒後の canvas の画素が違う（動いている）。
- 初回に読む JS に three が入っていない（`dist/client/_astro/` で three を含む塊が `/lab/` のページからだけ読まれることを `test/bundle.test.mjs` が確かめる）。
- `content/chapters/25-webgpu-threejs/manual-check.md` に、ユーザーが確認した行が 1 行以上ある（Chrome か Edge、WebGPU のアダプタが実機）。
- markdownlint が `content/chapters/25-webgpu-threejs/` で警告 0 件。カードの検証の ERROR が 0 件。

## 12. 他章との分担と依頼

- **第 1 章へ**: (1) 章ごとの完了を静的な `/progress.json`（`{ chapters: [{ n, done }] }`）で出してほしい（スキルツリーが読む）。(2) `tests/conftest.py` に、印ごとに Chromium の起動の引数を変えるフィクスチャを置いてよいか。(3) `shoot.py` で `kind: client` の WebGPU の島を撮るときに `--enable-unsafe-webgpu` を付けてほしい。
- **第 2 章へ**: `seed.json` の `terms[].chapters`・`terms[].category`・`relations[{from, type, to}]`・`categories[].id` の形をスキルツリーの入力として使う。変えるときは知らせてほしい。この章の用語は 6 節の slug で `glossary-candidates.tsv` に入れる。
- **第 15 章へ**: 分類の色を CSS 変数（`--category-<id>`）で持ってほしい。3D の点灯の色に使う。
- **第 17 章へ**: GitHub Actions のランナーにも GPU が無いので、3.3 の 2 段の検査（`--enable-unsafe-webgpu` の印）をそのまま CI に載せてほしい。
- **第 22 章へ**: GPU のハードウェアの構造（SIMT、VRAM）はそちらで扱い、この章からリンクする。
- **第 23 章へ**: ブラウザ内の LLM（WebLLM・transformers.js）はこの章が持つ（README 4.1）。第 23 章からはリンクだけにしてほしい。逆に、埋め込み・RAG の概念はこの章から第 23 章へリンクする。
- **第 0 章へ**: 第三者の資産（glTF のモデル、モデルの重み）のライセンスの記録先（GlobeMode の `doc/licenses.md` に当たるもの）を決めてほしい。

## 13. リスクと未決事項

- `WebGPURenderer` は公式の文書で「まだ実験的」とされ、TSL の API は版ごとに変わる（r187 でもコンピュートの `count` と `dispatchSize` の併用がエラーになった）。three は完全な版で固定し、上げるときは 25.4 の試験を通してから。
- `WebGPURenderer` の WebGL 2 の裏側で TSL のコンピュートがどこまで動くか【未確認】。セッション 4 の最初に `forceWebGL: true` で確かめ、動かなければ 3.2 の CPU の更新に替える。
- `--enable-unsafe-webgpu` で SwiftShader のアダプタが出るのは Chrome for Testing 156 での観察で、公式の文書の約束ではない。Playwright を上げて取れなくなったら、`webgpu` 印の試験は skip して理由を出し、ユーザーの確認（3.4）に寄せる。headless-shell と `--virtual-time-budget` の組では、コンピュートの読み戻しが終わらなかった（Playwright の `wait_for_function` で待てば済むか、セッション 3 で確かめる）。
- WSL の `localhost` が Windows のブラウザから届くか（WSL のネットワークの設定に依る）【未確認】。届かなければ `pnpm preview --host` と WSL の IP を使う。その場合 `http://` の IP はセキュアコンテキストでないので WebGPU が使えない。ポートの転送か `localhost` で開く方法をユーザーと決める。
- transformers.js で日本語を扱える小さな埋め込みのモデル（候補は多言語の e5 の small 版）の取得量【未確認】。100 MB を超えるなら、英語名（`en`）だけを埋め込む小さなモデルに替える。
- WebLLM の最小のモデルの取得量と、Windows の GPU での VRAM の要件【未確認】。

ユーザーに聞くこと:

1. 確かめられるブラウザと機器はどれか（Windows の Chrome・Edge・Firefox、Mac か iPhone の Safari 26 の有無）。対応表の「実機で確認」の列をどこまで埋めるかが決まる。
2. ブラウザ内の LLM のモデルの取得をどこまで許すか。案は、埋め込みのデモは 100 MB 以下を押してから取得、WebLLM は解説とユーザーが手で動かすページだけ（数百 MB〜）。
3. スキルツリーの点灯の単位: 案は「語が出てくる章のどれかが完了したら点灯」。「最初に出てくる章が完了したら」でもよい。

## 14. 出典

確認日はすべて 2026-12-09。

- three 0.187.0（2026-10-30、MIT、依存 0、`exports` に `./webgpu`・`./tsl`）、@types/three 0.187.0、@webgpu/types 0.1.74、@huggingface/transformers 4.3.2、@mlc-ai/web-llm 0.2.89（2026-11-17）、playwright 1.65.2（`npm view`）: <https://www.npmjs.com/package/three>
- three r187 のリリースノート（描画のパイプラインの追加、コンピュートの `count` と `dispatchSize` の併用でエラー、r177 で非推奨のものを削除）: <https://github.com/mrdoob/three.js/releases/tag/r187>
- three の `WebGPURenderer` の解説（「still in an experimental state」、WebGL 2 への自動の切り替え、`forceWebGL`、`three/webgpu`、`await renderer.init()`、`ShaderMaterial` と `EffectComposer` は非対応）: <https://threejs.org/manual/pages/webgpurenderer.html>
- three 0.187.0 の `src/renderers/webgpu/WebGPURenderer.js`（`getFallback` で WebGLBackend に替える）と `Renderer.js`（`renderAsync` は r181 で非推奨）: npm の tarball を読んで確かめた
- WebGPU（W3C Candidate Recommendation Draft、2026-11-16）: <https://www.w3.org/TR/webgpu/>
- WGSL（W3C Candidate Recommendation Draft、2026-11-28）: <https://www.w3.org/TR/WGSL/>
- 実装の状況（Chrome 113 で Windows・Mac・ChromeOS、Android 121、Linux は Intel Gen12+ が 144・NVIDIA の Wayland が 147、Firefox は Windows 141・macOS 147・Linux は Nightly、Safari 26 で既定で有効）: <https://github.com/gpuweb/gpuweb/wiki/Implementation-Status>
- MDN の WebGPU API（Baseline は Limited availability、セキュアコンテキストが必要、Worker で使える）: <https://developer.mozilla.org/en-US/docs/Web/API/WebGPU_API>
- Chrome の WebGPU のトラブルシューティング（アダプタが `null` になる 6 つの理由、`enable-unsafe-webgpu`）: <https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips>
- headless Chrome での WebGPU と WebGL の試験: <https://developer.chrome.com/blog/supercharge-web-ai-testing>。SwiftShader（WebGL の `--enable-unsafe-swiftshader`、自動の切り替えは非推奨）: <https://chromium.googlesource.com/chromium/src/+/da170c2267b2201954efe1c8fa5d2d89ab09f7bf/docs/gpu/swiftshader.md>
- 手元での観察（Chrome for Testing 156.0.8078.4 と chrome-headless-shell、`chromium-1248`）: フラグ無しで WebGL 2 は SwiftShader、WebGPU は `null`。`--enable-unsafe-webgpu` で `isFallbackAdapter: true` のアダプタが取れ、WGSL のコンピュートの結果が正しい
- Transformers.js（`device: 'webgpu'`、既定は WASM、`dtype` の `fp32`・`fp16`・`q8`・`q4`、ONNX Runtime）: <https://huggingface.co/docs/transformers.js/index>
- WebLLM（WebGPU で加速、OpenAI 互換 API、Web Worker と Service Worker）: <https://github.com/mlc-ai/web-llm>
- 手本: GlobeMode の ADR-0043（three 0.187.0 を動的 import、`dispose`、WebGL が無いときの文、headless の Chromium は SwiftShader で WebGL が動く、3D の塊は gzip 約 195 kB）
- 【未確認】WebGPURenderer の WebGL 2 の裏側でのコンピュート、Firefox・WebKit の Playwright での WebGPU、WebLLM が WebGPU 無しで動くか、各モデルの取得量、glTF のサンプルの各ライセンス
