# tiritara.dev

tiritara.dev の開発者サイト（GitHub Pages）。アプリ・Web サービスの一覧と、それぞれの詳細ページを静的 HTML で公開しています。

## 構成

- `index.html` — トップページ（アプリ / Web サービス / ツール）
- `apps/<slug>/` — アプリ詳細ページ（Google Play・App Store へのリンク付き）
- `web/<slug>/` — Web サービス詳細ページ
- `data/projects.json` — 掲載するアプリ・Web サービス・ツールの一覧（手で編集する）
- `data/news.json` — ヘッダーの「お知らせ」ボタンから開くカード（と、`app` を指定したアプリのページ）に出すお知らせ・キャンペーン（手で編集する。書き方は下の「お知らせ・キャンペーンの更新」）
- `data/store.json` — ストアから取得した説明文・バージョンなど（自動生成）
- `data/i18n/<言語>.json` — 英語（`en`）・簡体字（`zh-Hans`）・繁体字（`zh-Hant`）・韓国語（`ko`）のページの訳文（日本語の文 → その言語）。`<言語>/` の下のページは `tools/build.py` がこれを使って作る
- `assets/apps/<slug>/` — ストアから取得したアイコンとスクリーンショット（自動生成）
- `assets/site.css` — 全ページ共通のスタイル

`index.html`・`apps/`・`web/`・`sitemap.xml` は生成物です。直接編集せず、下の手順で作り直してください。

## 更新手順

アプリを追加するときは `data/projects.json` の `apps` に項目を足します（`play` は Android のパッケージ名、`ios` は App Store の ID。片方だけでも可）。

```bash
python3 tools/fetch_store_data.py   # ストアの説明文・画像を取り直す
python3 tools/build.py              # ページを生成する
```

文言やデザインだけを変えたときは `tools/build.py` だけで構いません。Python 3 の標準ライブラリだけで動きます。

## ほかの言語のページ

`tools/build.py` は日本語のページを作ったあと、`data/i18n/<言語>.json` で文を置き換えて `<言語>/` にその言語のページを作ります。日本語の文を変えたり、アプリを追加したりして訳がない文があると、その文は日本語のまま出て、`訳のない文が … 件あります` と一覧が表示されます。その文の訳を各言語の JSON の `text` に足してください。同じ一覧を `data/untranslated.json` にも書き出し、お知らせの投稿ページに件数と文を出します（自動で作るファイルなので、手で直さない）。お知らせと問い合わせフォームは、日本語のページだけに出します。

言語を足すときは、同じ形の JSON を置くだけで、ページと言語メニューに加わります。

## お知らせの投稿ページ（管理者専用）

`workers/admin/` は、スマホからお知らせを出すためのページです（Cloudflare Workers）。`data/news.json` を GitHub 上で書き換えると、下の GitHub Actions がページを作り直します。Worker の名前は `tiritara-admin` で、許可したアドレスでログインした人だけが開けます。予約中のお知らせはホームページには出ませんが、`data/news.json` と変更履歴では誰でも読めます。

手元で試すときは `cd workers/admin && npm run dev` で http://localhost:8787 を開きます。GitHub の代わりに `data/` の写しを使うので、本物のお知らせは変わりません。確認は `npm test`。

直したら `npx wrangler deploy` で公開します。動かすには、Cloudflare Access の設定と、`wrangler secret put` での `GITHUB_TOKEN`（`tiritara-dev` のアカウントで作る。このリポジトリの Contents だけ書き込み可。共同編集者のアカウントの鍵では書き込めない）・`ACCESS_TEAM`・`ACCESS_AUD`・`ADMIN_EMAIL`（カンマ区切りで複数可）の登録が要ります。ログイン関係の3つのどれかが欠けていると、誰も開けません。鍵の期限が切れたら、作り直して登録し直します。

## お知らせ・キャンペーンの更新

`data/news.json` を GitHub の画面（ブラウザやスマホアプリ）で編集して main に保存すると、GitHub Actions（`.github/workflows/build.yml`）がページを作り直して公開します。数分で反映されます。

- `start` 〜 `until`（日本時間、両端を含む）が期間です。`start` より前は表示されず、`until` を過ぎると自動で「終了しました」になります（毎日 0:05 に作り直し）。
- 期間の途中で終えるときは `closed` を `true` にします。
- `app` にアプリの slug を書くと、そのアイコンが付き、アプリのページにも表示されます。
- `web` に Web サービスの slug を書くと、その `icon` が付き、「紹介を見る」ボタンが出ます。
- `link` が X のポストなら X のマーク、それ以外は地球のマークのボタンになります。`x` に X のポストの URL を書くと「X のポストを見る」ボタン、`video` に動画の URL を書くと「動画を見る」ボタンが出ます（Web サービスの `video` は紹介ページのボタンになります）。
