# 編み図を掲載する

1. `docs/pattern-example.json` を `content/patterns/<slug>.json` にコピーする。サンプルは架空の入力例なので、未記録の値や工程は削除する。写真から編み方を推測しない。
2. `id` と `slug` はそれぞれ重複しない半角小文字・数字・単語間のハイフンで指定する。`plans` は予約済み。初版は `version: 1`。以後もIDとURL用のslugは維持する。
3. 制作予定だけなら次のデータで登録できる。予定日は省略可。日付未定は最後に並ぶ。

```json
{"id":"winter-star","slug":"winter-star","title":"冬の星","version":1,"status":"制作予定","planned":"2027-11-01","season":"クリスマス"}
```

4. 設計したら同じファイルに `groups` を追加し、`status` を更新する。予定一覧には `planned` のある作品と制作予定を表示する。予定から外すときは日付を削除する。公開状態はチェック操作では変化しない。

| status | 用途 |
|---|---|
| 制作予定 | 未設計。予定一覧のみ |
| 未検証 | 設計済みでまだ編んでいない |
| 制作中 | 試作中 |
| 制作確認済み | 記載の工程で制作できた |
| 要改善 | 制作で課題が見つかった |
| 編み図未登録 | 既存作品で工程の記録がない |

## 一覧の並び順

制作日は関連する手仕事の投稿で最も早い制作日を使う。写真のない作品など、制作日を直接記録する場合は `completed`（YYYY-MM-DD）を指定するとそちらを優先する。制作日不明の制作済み作品は制作済みの末尾、未制作の作品はその後に `planned` の早い順で並ぶ。登録日や更新日は使わない。写真があっても、工程が未検証なら「未検証」と表示する。

## 工程と記録

- `groups` は前身頃・後身頃・左右の袖・襟・仕立てなどの順序付き配列。輪編みや往復編みの区別は `name` に記載する。同じ部品を複数編むときは個別にチェックできるよう部品ごとに分ける。
- `steps` に作品内で一意の固定 `id` と編み方 `text` を指定する。表示用の段 `row` と、1段の目数 `stitches` は任意。複数段なら `"row":"2〜5","rows":4,"stitches":12` で48目。増減がある段は分ける。段数や目数が不明な工程、縫い合わせなどは `stitches` を省略する。合計には既知分だけを足し、未集計を表示する。
- `method` は棒針編み・かぎ針編み、`category` は衣類・小物・季節飾り・玩具など。`tags` と `techniques` は文字列の配列。AI共同設計は `"ai":true` を指定する。
- 毛糸名・太さ・素材・色・使用重量・針・完成寸法は順に `yarn`、`thickness`、`material`、`color`、`weight`、`needles`、`size` に単位込みの文字列で記録する。制作時間は `minutes` に正の整数、概算なら `approximate` を true にする。
- 仕上げは `finish`、感想は `thoughts`、改善点は `improvements`。作成日と更新日は `created` と `updated` に YYYY-MM-DD で記録できる。

## 写真と改訂

通常どおりギャラリーの大人の作品に投稿し、`content/galleries/<UUID>.json` のIDを `galleryIds` 配列に追加する。先頭の有効な投稿の1枚目が代表写真となる。投稿ごとに相互リンクが生成される。写真を削除または別分類に移動した場合は警告を確認し、参照も取り除く。

改訂時は既存の工程IDを維持し、追加工程には未使用のIDを付ける。`version` を増やし、`updated` と `history` の版・日付・変更内容・理由を更新する。過去版は `git log -p -- content/patterns/<slug>.json` で確認できる。チェックは同じブラウザ内で作品ID・版・工程内容の組み合わせごとに保存される。改訂後に以前のチェックは引き継がれない。

## 確認

```sh
python -m pip install -r requirements.txt
python scripts/check_writing.py
python -m unittest discover -s tests -p 'test_*.py'
python build.py
python scripts/check_seo.py
node tests/patterns.browser.cjs
```

最後の確認にはPlaywrightとChromiumが必要。必要に応じて CHROMIUM_PATH を指定する。公開前に `dist/patterns/` の一覧・予定・詳細と写真の対応を確認する。

## 詳細ページの短い表記

工程の原文は `text` に残し、必要に応じて同じ工程に表示用の `short` を加える。段の合計目数は目数欄に任せ、増減の位置や繰り返し回数は残す。作り鎖の行は `row` に「鎖」、次の段は「1」と記録する。グループの短い見出しは `shortName`、共通の注意事項は `tip`、作品の短い仕上げは `shortFinish`。短い表記がなければ原文が表示される。

これらの表示用項目だけの変更では進捗はリセットされない。実際の工程を改訂するときは原文と短い表記の両方を確認し、版も更新する。目数が不明な工程を含む作品は、総目数を表示せず工程数で進捗を示す。

## 完成イメージと実物写真

未制作で工程が「未検証」の作品は、色・形・編み方に合わせてAIで生成した正方形のWebPを
`assets/images/patterns/<slug>.webp` に置き、編み図に `"previewImage": "assets/images/patterns/star.webp"` のように指定する。
一覧と詳細の両方に「完成イメージ」と表示する。生成画像はギャラリーに投稿しない。

完成したら本人撮影の手仕事写真を `galleryIds` に指定し、不要な `previewImage` と画像ファイルを削除する。
両方ある場合は有効な写真を優先する。制作日が分かれば `completed` を指定する。制作日がある場合は写真がなくても生成画像を表示しない。
画像だけの追加・差し替えでは工程や版を変えず、写真だけで工程を制作確認済みと判断しない。
