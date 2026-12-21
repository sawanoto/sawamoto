# 1分似顔絵を外部ツールから登録する

**公開範囲に注意**　このAPIは新規登録専用です。成功すると画像、コメント、出典、制作日などが公開GitHubリポジトリに入り、Pagesの更新後に一般公開されます。削除してもGit履歴に残ります。元写真も公開できる素材だけを選び、依頼者が投稿を明示したときだけ送信してください。下書き機能はありません。

従来の `/api/items` はメールで本人確認したAccess JWTに加え、書き込みに同一Originと専用ヘッダーを要求します。画像を含むフォームは受け付けますが、一覧・編集・削除も扱う管理画面用です。外部にブラウザのCookieを渡さず、新しい経路で専用のAccess Service Tokenを使います。画像の並び、作品形式、入力検証、採番、保存には管理画面と同じ仕組みを使います。

## 最短の使い方

- **スマホのChatGPTまたはDot** で画像を仕上げたら、完成画像と必要な元写真を端末に保存します。いつもの認証済み投稿画面で「1分似顔絵」を選び、似顔絵、任意の元写真の順に選択して「投稿する」を押します。この方法はAPIの初期設定が不要です。
- **PCで画像ファイルを扱える場合** は以下の初期設定後、Pythonコマンド1回で登録できます。Codexで実行する場合も同じです。

### 送信側の準備

Python 3.10以上の専用環境を用意します。Pillowはこのサンプルだけで使います。サイトのビルドには不要です。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade Pillow
# 実際の投稿画面のオリジンに置換。公開サイトや他人のサーバーを指定しない
export GALLERY_ORIGIN=https://sawamoto-gallery.YOUR-SUBDOMAIN.workers.dev
# Bashで履歴に値を残さず入力。常用時はOSの資格情報管理から注入する
read -rs -p "Access Client ID " CF_ACCESS_CLIENT_ID && echo
read -rs -p "Access Client Secret " CF_ACCESS_CLIENT_SECRET && echo
export CF_ACCESS_CLIENT_ID CF_ACCESS_CLIENT_SECRET
```

### 画像付きの実行例

```bash
# 変換だけ。通信なし。認証情報も不要
python scripts/post_portrait.py drawing.png --reference person.jpg

# 似顔絵1枚を公開。制作日は日本時間の今日
python scripts/post_portrait.py drawing.png --publish

# 別作品の例。2枚を公開
python scripts/post_portrait.py sketch.png --reference model.png \
  --date 2026-01-12 --comment '目元の形に注目' --source 'ChatGPTで生成した架空の人物' --publish
```

サンプルはJPEG、PNG、静止WebPを各40MB・4000万画素まで受け付け、EXIF回転・透過の白背景化・縮小・JPEG圧縮を行います。HTTPSのリダイレクトには追従しません。環境変数は信頼できる手元のプロセスだけに渡し、作業後に `unset CF_ACCESS_CLIENT_ID CF_ACCESS_CLIENT_SECRET` で解除してください。

送信前に表示されるIDを控えてください。タイムアウト時は投稿一覧で結果を確認し、不明なら元のコマンドに `--id 発行済みのUUID` を追加して再送します。新しいIDでは別作品になります。同じIDが登録済みなら409になり、上書きしません。削除後までIDを予約する仕組みはありません。

## API仕様 v1

`POST /api/v1/submissions` を投稿WorkerのHTTPSオリジンに送ります。リクエストは `multipart/form-data` で、境界文字列を含め全体で3,100,000バイトまで。認証ヘッダーは毎回送信します。

| ヘッダー | 値 |
| --- | --- |
| CF-Access-Client-Id | 専用Service TokenのClient ID |
| CF-Access-Client-Secret | 同じトークンのClient Secret |
| Idempotency-Key | 作品ごとに生成する小文字UUID v4。作品IDにも使用 |

| フォーム名 | 必須 | 内容 |
| --- | --- | --- |
| category | 必須 | 現在は `portrait` のみ |
| drawing | 必須 | 似顔絵のファイル本体。1枚目 |
| reference | 任意 | 元写真のファイル本体。2枚目 |
| date | 任意 | 実在する日付 YYYY-MM-DD。省略時は受付日の日本時間 |
| comment | 任意 | コメント。2000 UTF-16コード単位以内 |
| source | 任意 | 出典名やURLの文字列。500 UTF-16コード単位以内。リンクとしては扱わない |

各キーは1回だけ。任意項目は不要なら省きます。未知の項目、番号指定、編集用version、削除指定、画像URL、Base64文字列は受け付けません。画像は各1,500,000バイト以内、JPEGまたはPNGの実データと一致するMIME型、4000万画素以下。Imagesで長辺1920px以内の静止JPEGに変換し、変換後も各1,500,000バイトまで。共通保存処理でメタデータを除去します。カテゴリー追加時は external.js の許可リスト、画像の役割と項目の対応、共通validate、公開側の表示・テストを一緒に見直します。

成功時は **201** で次の形式を返します。番号はサーバーが採番します。公開ページへの反映は別途Pagesの成功後です。

```json
{"id":"12345678-1234-4234-8234-123456789abc","number":42,"commit":"<commit SHA>"}
```

Workerの失敗応答は `{"error":"説明"}` です。400は入力不備、401/403は認証・権限、405はメソッド、409は既存IDまたは更新競合、413は容量、415は形式、422は変換失敗、502はGitHub障害、503は設定不足などです。Access側で遮断された場合はログインへの転送やHTMLになることがあります。201とJSONの作品ID・番号を照合してください。

全画像の変換後にGitHubへの保存を開始します。画像、作品JSON、番号カウンターを1つのコミットに入れ、mainを強制更新せずに進めます。途中失敗時にmainへ作品の一部だけが反映されることはありません。未参照のGitオブジェクトが残る場合や、更新後の通信断で応答だけ失われる場合があります。

## 公開担当者の初期設定とデプロイ

1. [既存設定](gallery-setup.md)のメール認証、Accessの保護対象、WorkerのSecretsは維持します。新しい経路も同じAccessアプリの保護範囲に含めます。BypassやEveryoneは追加しません。
2. Cloudflare Zero Trustで、投稿専用の期限付き[Service Token](https://developers.cloudflare.com/cloudflare-one/access-controls/service-credentials/service-tokens/)を作成します。Client Secretは送信側の資格情報管理だけに保存します。Git、チャット、スクリーンショット、コマンド引数に貼らないでください。
3. 既存Accessアプリに **Service Auth** ポリシーを追加し、Includeを作成したService Tokenのみに絞ります。既存の本人用Allowは残します。Accessが署名した[アプリケーションJWT](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/application-token/)の発行元、AUD、有効期限、RS256署名をWorkerで確認します。外部用にはさらに type=app、空のsub、common_nameと設定済みClient IDの一致を要求します。生のIDヘッダーだけでは通りません。外部用JWTは従来の管理画面、一覧、編集、削除には使用できません。
4. [Images binding](https://developers.cloudflare.com/images/optimization/binding/)と[料金・残り枠](https://developers.cloudflare.com/images/pricing/)を確認します。wrangler.jsonc が IMAGES を宣言します。外部投稿では各画像につき info と変換を1回ずつ呼びます。infoは無料、変換は利用枠の対象で、保存に失敗しても変換分を消費し得ます。既存のブラウザ投稿はこの変換を使いません。
5. **PRを承認・マージした後**、Deploy GitHub Pages成功を確認し、[Deploy private gallery service](https://github.com/sawanoto/sawamoto/actions/workflows/gallery-service.yml) → Run workflow → main を実行します。Workerの Settings → Variables and Secrets に `SUBMISSION_CLIENT_ID` を **Secret** として追加し、専用トークンのClient IDを保存・デプロイします。Client SecretやGitHubトークンを入力する欄ではありません。未設定なら外部投稿は無効です。再デプロイ後もSecretの存在を確認してください。
6. 本人ログインと既存の一覧取得、認証なしでの遮断を確認します。公開許可のある作品でのみ上記サンプルを実行し、201、採番、Pages成功、似顔絵→元写真の順を確認します。停止時はトークンを失効させ、専用ポリシーとWorkerの SUBMISSION_CLIENT_ID を削除します。現在の許可IDは1つです。複数端末へ同じSecretを配る場合は漏洩時に一括交換が必要なので、信頼できる送信端末1台に限定する方法を推奨します。

## ChatGPT・Codex・Dotの接続条件

| 環境 | 画像を渡す方法と認証 | 今回確認できた範囲 |
| --- | --- | --- |
| Codex | 実行環境から読めるファイルパスを指定し、上記コマンドを実行。実行時の環境変数とWorker宛HTTPS通信が必要 | ローカルで実ファイルから送信データを作成し、Workerの処理へ渡した。クラウドでは添付のプレビューだけ、セットアップ時限定のSecret、送信先制限では実行できない。手元のCodexで実行するのが簡単 |
| 通常のChatGPT | 生成・レタッチした画像を保存して投稿画面か上記コマンドに渡す | このPRだけでは通常の会話から直接投稿できない。別の会話やツールのファイルが自動で共有される前提にはしない |
| ChatGPT内のDot | 画像を端末へ書き出せれば同じ手順が使える | 今回のChatGPTアプリ検索ではDotの接続仕様を特定できず、バイナリ送信、秘密ヘッダー、外部ツール呼び出しは未確認。Dotに認証情報を貼らない |

Codexでは[実行設定](https://developers.openai.com/codex/config-reference/)のネットワークとシェル環境変数の許可を確認します。信頼できる作業環境で「drawing.png を似顔絵、person.jpg を元写真にして、両方の公開を許可します。scripts/post_portrait.py で投稿してください」のように役割と公開の意思を指定できます。

### 会話からの直接投稿を追加するなら

- [GPT Actionsのファイル送信](https://developers.openai.com/api/docs/actions/sending-files/)を使えるカスタムGPTでは、ファイル参照 `openaiFileIdRefs` と一時ダウンロード情報を扱う中継が必要です。対象の生成画像をファイルとして渡せるかは利用環境で確認します。参照をこのAPIのmultipartに直接送信することはできません。
- [ChatGPT Apps SDK](https://developers.openai.com/apps-sdk/build/mcp-server/)や[Codex MCP](https://developers.openai.com/codex/mcp/)も候補です。ローカルMCPなら専用フォルダ内のパスだけを受け取ってサンプルを呼び出せます。リモートMCPはユーザーの端末パスを読めないため、専用の画像選択・アップロードか、ホストから明示的に渡されるファイル参照が必要です。
- 中継を設ける場合は本人限定のOAuth、許可した配布元だけからの期限付きファイル取得、容量制限、2枚の役割と公開確認を実装し、中継側でService Tokenを付与します。任意URLをダウンロードする機能は追加しません。今回は中継・MCPサーバー・カスタムGPTの公開は行っていません。

## 検証範囲

Workerテストでは署名付きテストJWT、WranglerのオフラインImagesシミュレーター、模擬GitHub APIを使用。1枚・2枚、日付省略と指定、コメントと出典、ID競合、異なる利用者・別Service Token、未設定、画像不正・過大、未知・重複項目を確認しました。Python側ではテスト用PNGとJPEGから作ったmultipartをローカルの外部投稿処理に渡し、JPEG 1920×1280と800×1200への変換、順序と日本語項目を確認しました。実際のCloudflare Access、課金対象の本番変換、GitHubへの作品登録、ChatGPT・Dotからの直接送信は未検証です。
