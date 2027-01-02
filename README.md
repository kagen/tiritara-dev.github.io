# tiritara.dev

tiritara.dev の開発者サイト（GitHub Pages）。アプリ・Web サービスの一覧と、それぞれの詳細ページを静的 HTML で公開しています。

## 構成

- `index.html` — トップページ（アプリ / Web サービス / ツール）
- `apps/<slug>/` — アプリ詳細ページ（Google Play・App Store へのリンク付き）
- `web/<slug>/` — Web サービス詳細ページ
- `data/projects.json` — 掲載するアプリ・Web サービス・ツールの一覧（手で編集する）
- `data/news.json` — ヘッダーの「お知らせ」ボタンから開くカード（と、`app` を指定したアプリのページ）に出すお知らせ・キャンペーン（手で編集する。書き方は下の「お知らせ・キャンペーンの更新」）
- `data/store.json` — ストアから取得した説明文・バージョンなど（自動生成）
- `data/i18n/en.json` — 英語ページの訳文（日本語の文 → 英語）。`en/` の下のページは `tools/build.py` がこれを使って作る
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

## 英語ページ

`tools/build.py` は日本語のページを作ったあと、`data/i18n/en.json` で文を置き換えて `en/` に英語のページを作ります。日本語の文を変えたり、アプリを追加したりして訳がない文があると、英語ページにはその文が日本語のまま出て、`訳のない文が … 件あります` と一覧が表示されます。その文の訳を `en.json` の `text` に足してください。お知らせと問い合わせフォームは、日本語のページだけに出します。

ほかの言語を足すときは、同じ形の `data/i18n/<言語>.json`（例: `zh-Hans.json`）を置きます。

## お知らせ・キャンペーンの更新

`data/news.json` を GitHub の画面（ブラウザやスマホアプリ）で編集して main に保存すると、GitHub Actions（`.github/workflows/build.yml`）がページを作り直して公開します。数分で反映されます。

- `start` 〜 `until`（日本時間、両端を含む）が期間です。`start` より前は表示されず、`until` を過ぎると自動で「終了しました」になります（毎日 0:05 に作り直し）。
- 期間の途中で終えるときは `closed` を `true` にします。
- `app` にアプリの slug を書くと、そのアイコンが付き、アプリのページにも表示されます。
- `web` に Web サービスの slug を書くと、その `icon` が付き、「紹介を見る」ボタンが出ます。
- `link` が X のポストなら X のマーク、それ以外は地球のマークのボタンになります。`x` に X のポストの URL を書くと「X のポストを見る」ボタン、`video` に動画の URL を書くと「動画を見る」ボタンが出ます（Web サービスの `video` は紹介ページのボタンになります）。
