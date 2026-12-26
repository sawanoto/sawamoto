# 検索での発見とサイトマップ

公開記事は `content/writing/` の `draft` を外して main に反映すると、既存の GitHub Pages ワークフローで HTML と `sitemap.xml` に追加されます。記事一覧から詳細へは通常の HTML リンクを出力します。記事の `published`（更新時は `updated`）をサイトマップの `lastmod` に使います。原稿の訪問日や制作日を公開日として扱いません。

公開前に `python build.py` と `python scripts/check_seo.py` を実行してください。検査はサイトマップの XML、URL の重複、ページの存在、タイトル・説明・canonical・言語・noindex、トップからの HTML リンク到達性を確認します。PR と公開ワークフローでも同じ検査を行います。

Google Search Console では `https://sawanoto.github.io/sawamoto/` の URL プレフィックス プロパティを選び、サイトマップに `https://sawanoto.github.io/sawamoto/sitemap.xml` を送信します。以前の送信が「取得できませんでした」のままなら、詳細画面で最終取得日時とエラーを確認し、現行の URL を再送信してください。代表的な記事は URL 検査のライブテストで、クロール可・ページ取得成功・canonical を確認します。送信はクロールや登録を保証しません。

### XML の取得ステータスが失敗したままの場合

2026年12月26日、公開 XML は HTTP 200 で正常に解析でき、114件の URL が含まれていました。Search Console の公開 URL テストでもページ取得が成功し、クロール可能でしたが、サイトマップのレポートでは取得失敗が継続していました。原因は未確定です。

比較用として、同じ公開対象 URL を1行1件の UTF-8 テキストにした [sitemap.txt](https://sawanoto.github.io/sawamoto/sitemap.txt) をビルドで生成します。Google の[テキストサイトマップの仕様](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap?hl=ja#text)に従い、XML は従来どおり残します。本番反映後にテキスト版の HTTP 200 と XML と同じ URL 集合を確認してから、Search Console の同じ URL プレフィックスプロパティで `sitemap.txt` を追加送信してください。XML の削除やサイト構造の変更は不要です。テキスト版の受理も検索結果への登録を保証しません。

Google が参照するホスト直下の [robots.txt](https://sawanoto.github.io/robots.txt) は、ユーザーサイトの [sawanoto/sawanoto.github.io](https://github.com/sawanoto/sawanoto.github.io) で管理しています。同じホストの全プロジェクトのクロールを許可し、澤本公式サイトのサイトマップを案内します。`/sawamoto/robots.txt` は直接取得できますが、Google のクロール規則はホスト直下のファイルが決めます。

## 人物情報と構造化データ

人物情報は `content/site.json` にまとめ、About の `ProfilePage` で `Person` を定義します。`links`・`about_links` のうち、本人の公開プロフィールとして確認したリンクに `"profile": true` を設定すると `sameAs` にも反映されます。トップの `WebSite`、記事の `BlogPosting`、作品の `CreativeWork` などは同じ人物 ID を参照します。

記事・作品ページの JSON-LD は既存の原稿情報から生成します。記事の更新日は `updated` があるときに出力します。記事で紹介する本人制作の実物作品は、記事内に登場する作品名を `featured_work` に指定できます。ブラウザーで動く作品には `schema_type: "SoftwareApplication"`、制作史に含まれるシリーズには `collection_parts` を使えます。公開 HTML と構造化データの言語は日本語です。トップを英語表示に切り替えると、同じ URL 上の表示とタイトル・説明・OGP が切り替わります。

反映後は Search Console の URL 検査でトップ、About、代表記事、作品をライブテストし、取得した HTML 内の JSON-LD とユーザー指定 canonical を確認します。インデックス登録後は Google が選んだ canonical も確認できます。Google の対応する検索機能は [リッチリザルト テスト](https://search.google.com/test/rich-results) で About と代表記事を、一般の Schema.org の型とプロパティは [Schema Markup Validator](https://validator.schema.org/) でトップと作品を確認できます。

## 記事・編み図の自動整理

- [福島市の訪問記](https://sawanoto.github.io/sawamoto/writing/support-center-visits/)は既存の連載URLを使います。公開原稿の `series_id` が `support-center-visits` の場合、`center`、`visit_date`、`activity` から施設別の索引を生成します。活動の索引には `play_type` と `tags` も使います。施設の名称は原稿にある表記が基準です。出張先は日付順の一覧と記事に残し、施設の索引では主催元にまとめます。名前が似ている施設は自動で同一視しません。
- 記事末尾には手動の関連記事と重複しない同一施設の訪問記を最大3件表示します。候補がなければ活動名が同じ訪問記を探します。検索用タイトルや説明が指定済みなら優先します。
- [季節の行事](https://sawanoto.github.io/sawamoto/events/)は記事のタイトル・活動名・タグと工程のある編み図の `season` から生成します。`discovery.py` の8行事のうち、2件以上の公開記録がある行事のみ掲載し、各ページの末尾からも行き来できます。本文中で言及しただけの行事は拾いません。記事のタグと編み図の季節名には「クリスマス」などの行事名を使うと確実です。
- 編み図の構造化データは表示中の工程表、材料、針、仕上げ、関連写真を使います。未記録の道具や写真は省きます。HowTo は意味を伝えるための記述で、Googleの手順リッチリザルトの表示は見込みません。検証には Schema Markup Validator を使います。
- 公開後は施設索引、記事、編み図、行事まとめをそれぞれ1件ずつURL検査してください。予定一覧、投稿案内、既存の転送ページは検索対象外のままです。

## 管理者向けの初期確認

このリポジトリには Google の所有権確認ファイルと GA4 測定ID `G-V2C8N1DQLS` があり、通常ページの共通テンプレートは1回の読み込みにつき一度だけ config を実行します。確認ファイルの存在だけでは所有者権限、サイトマップの受理、GA4とのリンク、計測成功は判定できません。管理画面の名称は表示言語・権限・レポートの構成で異なる場合があります。

1. [Search Console](https://search.google.com/search-console/) の左上で URL プレフィックス `https://sawanoto.github.io/sawamoto/` を選び、「設定」→「所有権の確認」を確認します。未登録なら「プロパティを追加」→「URL プレフィックス」を選択します。HTMLファイル方式では、対象アカウントに指定されたファイルと公開ファイルが一致するか確認します。別の所有者の確認ファイルは削除しません。
2. 「インデックス作成」→「サイトマップ」で `sitemap.xml` のステータスと最終読み込みを確認します。成功後に投稿ごとの再送信は不要です。「ページ」で意図しない除外がないか確認します。
3. [Google アナリティクス](https://analytics.google.com/) の「管理」→「データ ストリーム」→対象ウェブストリームで測定IDとURLを確認します。別のタブで公開ページを1回開き、「レポート」→「リアルタイム」で到達を確認します。二重計測が疑われる場合はブラウザのネットワークで同一ページの `page_view` 発生回数を確認します。
4. GA4「管理」→「サービス間のリンク設定」→「Search Console のリンク」で既存の組み合わせを確認します。未連携なら「リンク」から対象プロパティとウェブストリームを選び、確認して送信します。GA4の編集者とSearch Consoleの確認済み所有者の権限が必要です。レポートに見当たらない場合は「レポート」→「ライブラリ」から Search Console コレクションを公開します。

### 自分の閲覧を除外する

- 固定のグローバルIPを使える場合は「管理」→「データ ストリーム」→対象ウェブストリーム→「タグ設定を行う」→「すべて表示」→「内部トラフィックの定義」でルールを作成します。`traffic_type` は `internal` とし、実際に使用するIPv4・IPv6を必要最小限で指定します。共有回線の家族なども除外されるため対象を確認してください。
- 「管理」→「データの収集と修正」→「データフィルタ」で内部トラフィックの除外条件を確認し、最初は「テスト」にします。処理後に「探索」の「テストデータのフィルタ名」で自宅回線と別回線を比較します。意図した通信だけが該当すると確認してから「有効」にします。有効化後に除外したデータは復元できず、過去のデータには適用されません。
- IPが変わるスマートフォンや共有回線では広いIP範囲を除外しないでください。対応ブラウザでは[公式オプトアウト アドオン](https://tools.google.com/dlpage/gaoptout)も選択肢です。他のサイトのGoogle Analyticsにも作用します。全端末で自分の閲覧を完全に識別できるとは限りません。IPや認証情報は公開ファイルに書きません。

### 30日ごとの比較

最初の記録は表示回数468回、前期間406回、増加62回（15.27%）。同じ人の再表示も含みます。変更日と内部除外の有効化日を記録し、直近の完了した30日間とその前の30日間を同じ条件で比較します。

| 知りたいこと | 確認方法 |
|---|---|
| 外部から来た人数の目安 | 内部除外後に「探索」→「自由形式」で「総ユーザー数」「アクティブユーザー」「セッション」を確認。同一ブラウザ・端末識別や同意の影響があり、実人数とは一致しません。 |
| Google検索やSNSからの訪問 | 「レポート」→「集客」→「トラフィック獲得」で「セッションの参照元 / メディア」と「セッションのデフォルト チャネル グループ」を使用。`google / organic`、Organic Social、Referral、Direct を比較します。初回の獲得経路は「ユーザー獲得」で別に確認します。 |
| ページごとの閲覧 | 「エンゲージメント」→「ページとスクリーン」で「ページパスとスクリーン クラス」を選びます。クエリなしのパスで比較し、タイトル変更による行の分割やUTMの違いを避けます。過去に収集したタイトルは書き換わりません。 |
| 次に読まれたページ | 「探索」→「経路データ探索」で開始点を訪問記一覧や編み図のページパスにし、次のステップもページパスで比較します。チェック操作は別のページ表示として送信していません。 |
| 検索で見つかった語句 | Search Console「検索パフォーマンス」→「検索結果」でページを絞り、「クエリ」の表示回数・クリック数・CTR・平均掲載順位を比較します。検索クリックとGA4のセッションは計測条件が異なります。 |

SNS投稿で使うリンク例は `https://sawanoto.github.io/sawamoto/patterns/star/?utm_source=instagram&utm_medium=social&utm_campaign=christmas_2026&utm_content=star` です。媒体名は小文字で統一し、別の投稿は content を変えます。GA4の「トラフィック獲得」でセッションのキャンペーンを確認します。個人情報を入れず、内部リンクやcanonicalにはUTMを付けません。

参考資料は [GA4 内部トラフィックの除外](https://support.google.com/analytics/answer/10104470?hl=ja)、[Search Console との連携](https://support.google.com/analytics/answer/10737381?hl=ja)、[キャンペーンURL](https://support.google.com/analytics/answer/10917952?hl=ja) です。
