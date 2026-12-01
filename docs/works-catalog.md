# Worksの作品カタログを更新する

Worksの作品カタログは [content/works-catalog.json](../content/works-catalog.json) で管理します。公開先は既存の `/sawamoto/works/` です。Worksは配列の順を維持します。HOMEは同じデータから完成日の新しい3件を表示します。完成日不明の作品はHOMEの選定では末尾に扱い、同日の作品は配列順を維持します。手編み、レザークラフト、絵画、写真など、同じ配列に登録できます。

## 作品の追加と更新

1. 写真を `assets/images/works/` に置きます。既存の公開写真を使う場合は、その写真の `assets/images/...` パスを参照できます。写真の順番は `images` 配列で指定し、1枚目が代表写真になります。
2. `works` 配列に作品の項目を追加し、固有の `id` と `name` を設定します。既存作品を更新するときは `id` を維持します。未確認や未入力の項目は省略するか `null` を指定します。
3. `python -m pip install -r requirements.txt` で依存関係を準備し、`python build.py` を実行します。
4. `SITE_BASE_PATH=/ python build.py` でローカル用に生成し、`python -m http.server 8000 --directory dist` で [Works](http://localhost:8000/works/) を開きます。写真、価格、詳細の制作時間を確認します。公開用に生成する際は既定のベースパスを使います。

| 項目 | 入力内容 |
| --- | --- |
| `id` | 必須。半角小文字英数字とハイフンで一意のIDを指定します。Works内のリンク先にも使います。 |
| `name` | 必須。作品名。 |
| `category` | 分類名。 |
| `images` | 写真の配列。各写真は `src`（例 `assets/images/works/...`）と `alt`（写真に写る内容）を持ちます。 |
| `completedDate` | 確認できた完成日。YYYY-MM-DD形式。 |
| `material` | 素材・混紡率。 |
| `attributes` | 分野固有の情報を任意で追加するオブジェクト。表示名と文字列の組み合わせで指定します。編み物では `{"使用した毛糸": "アメリー"}` のように書けます。 |
| `color` | 色名。 |
| `dimensions` | 寸法・サイズ。単位を含めます。 |
| `technique` | 制作方法。 |
| `materialCost` | 材料費。0以上の整数、単位は円。 |
| `fixedBasePrice` | 作品ごとに設定する表示価格。0以上の整数、単位は円。 |
| `productionTimeMinimum` | 制作時間が下限（「以上」）なら `true`。 |
| `productionMinutes` | 制作時間。0以上の整数、単位は分。 |
| `costEstimated` | 材料費が概算なら `true`、確定値なら `false`。 |
| `timeEstimated` | 制作時間が概算なら `true`、確定値なら `false`。 |
| `status` | `available`（販売可能）、`sold`（販売済み）、`gifted`（贈呈済み）、`not_for_sale`（非売品）、`null`（未確認）。 |
| `madeToOrder` | `true`（受注制作可）、`false`（受注制作不可）、`null`（未確認）。 |
| `description` | 作品の説明。改行はJSON文字列内で `\n` を使います。 |

実際の取引金額、個別の値引き、購入者や贈呈相手の情報は、公開リポジトリに登録しません。

## 価格と表示

価格は `fixedBasePrice` に個別設定します。制作時間や材料費から自動計算せず、未入力なら「価格未設定」と表示します。制作時間が未設定の作品には項目を表示しません。友人・知人向けの半額は共通説明のみで案内します。

`status` と `madeToOrder` は既存記録として保持しますが、作品カードには表示しません。価格の掲載は販売・受注制作を確約しません。`pricing` の既存データも保持しますが、価格計算には使用しません。

メルちゃんのベストは完成日が不明のため、日付を補っていません。Galleryの制作記録とWorksのカタログは独立し、写真ファイルを共有します。
