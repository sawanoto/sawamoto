# 仮想茶室の改修

記事は `content/writing/2027-01-02-virtual-tearoom.md`。本文中の `<!-- tearoom -->` は1個残し、制作記録には変更日と変更点を追記する。初回公開日と slug は維持する。

## 部材と視点

`assets/tearoom/scene.js` の単位は m。畳の中心を原点に、上は +Y、床の間は −Z、障子は −X。初版は半畳の一辺 0.91、室内 2.73 四方、天井高 2.35、目線は正座 0.81 と立位 1.54 の仮設計。実測値や流派の規定ではない。

- `layout` で基準寸法、炉の中心、目線を設定。`floor` の配列は畳の中心座標、長さ、90度回転の有無。座標と長さは半畳の一辺を単位とする。寸法を変える場合、開口部と初期視点の固定値も見直す。
- `shell` は土壁、柱と天井。`windowScreen` は障子、`crawlDoor` は躙口。`alcove` が床の間で、`scroll` が掛軸。茶花などは別の関数で作成し、`build` で呼び出す。
- `materials` はシード固定の自作テクスチャ。`kettle` は炉縁、炉内の暗部と回転体の釜。炉は平面に近い表現で、畳を実際に掘り込んではいない。
- `daylight` は固定光。光源や影を落とす物を動かすときは `renderer.shadowMap.needsUpdate = true` と再描画が必要。
- `controls.js` の `reset` で初期視点、`move` で壁際・柱と炉の立入制限を調整。露地を追加する場合は現在の矩形制限を見直す。
- `panel.html` と `room.css` が記事内の操作画面。初期表示用の `poster.jpg` は自作の初期視点を Chromium の幅1280、高さ820、DPR 1 で描画し、canvas のみ JPEG 品質89で保存したもの。意匠変更時には撮り直す。

## 依存と再現

Three.js 0.180.0（MIT、同梱の LICENSE-three.txt）から使用する API をまとめた ES モジュールを配信する。モデル・画像の外部取得は不要。通常のサイトビルドに Node.js は不要。再生成する場合はリポジトリ直下から次を実行する。

```sh
work=$(mktemp -d)
npm install --prefix "$work" --no-audit --no-fund three@0.180.0 esbuild@0.25.10
cat > "$work/entry.js" <<'JS'
export {BoxGeometry,CanvasTexture,DirectionalLight,HemisphereLight,LatheGeometry,Mesh,MeshBasicMaterial,MeshStandardMaterial,PointLight,SRGBColorSpace,Scene,TorusGeometry,Vector2,WebGLRenderer,PerspectiveCamera,PCFShadowMap} from 'three'
JS
"$work/node_modules/.bin/esbuild" "$work/entry.js" --bundle --minify --format=esm --outfile=assets/tearoom/three.js
cp "$work/node_modules/three/LICENSE" assets/tearoom/LICENSE-three.txt
```

通常の検証に加え、既定のパスでビルド後に Playwright と Chromium で `node tests/tearoom.browser.cjs` を実行する。必要なら CHROMIUM_PATH を指定する。テストはローカル生成物を読み込み、SwiftShader で操作前後の画像を比較する。計測時間は実機の通信速度や GPU 性能を示すものではない。
