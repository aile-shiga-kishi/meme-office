# KISHI BEAUTY SALON - プロジェクトルール

## 【必須】自動デプロイルール

**このフォルダ内のファイル（HTML/CSS/JS/画像など）を編集・追加・削除した場合、作業完了後に必ず Netlify に本番デプロイすること。**

### デプロイコマンド
```bash
cd "/Users/kishiyuuki/Documents/Claudeプロジェクトファイル/ai-ceo-center/kaigyou/kishi-beauty-salon" && netlify deploy --prod --dir .
```

### ルール詳細
- ファイル変更後、追加の確認なしで即デプロイを実行する
- 複数ファイルを連続編集する場合は、全ての編集が完了した後に1回だけデプロイする
- デプロイ後、公開URLを報告する

### サイト情報
- **公開URL**: https://kishi-beauty-salon.netlify.app
- **管理画面**: https://app.netlify.com/projects/kishi-beauty-salon
- **Site ID**: d703db0a-860b-4dbe-b450-cade77b6a3ab
- **ホスティング**: Netlify

### 対象ファイル
このフォルダ配下の全ファイル（index.html, reserve.html, images/, menu/, manual/, monshin/, gas/ など）
