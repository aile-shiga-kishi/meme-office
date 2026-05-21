# 🏢 AI社長室 コマンドセンター

AILE SHIGA の3部門（SNS部・整体仕組み化部・集客部）を同時並行で動かすCLIツール

## 🚀 クイックスタート

### 1. 必要なもの
- Python 3.8以上
- Anthropic APIキー

### 2. セットアップ

```bash
# 1. パッケージをインストール
pip install anthropic

# 2. APIキーを設定（まだの場合）
export ANTHROPIC_API_KEY="your-api-key-here"

# または .zshrc に追加
echo 'export ANTHROPIC_API_KEY="your-api-key-here"' >> ~/.zshrc
source ~/.zshrc
```

### 3. 使い方

```bash
cd ~/Documents/ai-ceo-center

# 全部門に一斉指示
python ceo.py "今週の優先タスクを教えて"

# 特定部門に指示
python ceo.py --dept sns "Instagram投稿案を3つ考えて"
python ceo.py --dept seitai "CRM設計の次のステップは？"
python ceo.py --dept marketing "MEO改善案を出して"

# 朝のブリーフィング（毎朝これを実行！）
python ceo.py --morning

# 対話モード（連続で指示を出せる）
python ceo.py -i
```

## 📂 フォルダ構成

```
ai-ceo-center/
├── ceo.py              # メインスクリプト
├── departments/        # 各部門のシステムプロンプト
│   ├── sns.md          # AI SNS部
│   ├── seitai_ops.md   # AI整体仕組み化部
│   └── marketing.md    # AI集客部
├── outputs/            # 実行結果の保存先
│   └── report_*.md     # 自動生成されるレポート
└── README.md
```

## 🎯 部門一覧

| 部門 | キー | 担当領域 |
|------|------|----------|
| 📱 AI SNS部 | `sns` | Instagram・LINE運用、投稿企画 |
| ⚙️ AI整体仕組み化部 | `seitai` | CRM・カルテ・オペレーション改善 |
| 📣 AI集客部 | `marketing` | MEO・広告・口コミ対策 |

## 💡 便利な使い方

### 朝のルーティン
```bash
# 毎朝これを実行するだけ！
python ceo.py --morning
```

### 対話モードでの部門指定
```bash
python ceo.py -i

CEO > @sns 今日の投稿案を3つ
CEO > @seitai 離脱予防の仕組みを考えて
CEO > @marketing MEOのキーワード見直しを
CEO > @all 今週の目標を整理して
CEO > quit
```

### 結果の確認
```bash
# 最新のレポートを開く
open outputs/report_*.md
```

## ⚙️ カスタマイズ

### 部門を追加する

1. `departments/` に新しい `.md` ファイルを作成
2. `ceo.py` の `DEPARTMENTS` に追加

```python
DEPARTMENTS = {
    # 既存の部門...
    "newdept": {
        "name": "AI新部門",
        "emoji": "🆕",
        "color": "\033[94m",
        "prompt_file": "departments/newdept.md",
        "description": "新しい部門の説明"
    }
}
```

### システムプロンプトを編集する

`departments/*.md` を直接編集すればOK！

## 🔧 トラブルシューティング

### APIキーが見つからない
```bash
# 設定を確認
echo $ANTHROPIC_API_KEY

# 設定されていなければ
export ANTHROPIC_API_KEY="sk-ant-..."
```

### anthropic パッケージがない
```bash
pip install anthropic
```

### Python 3 が見つからない
```bash
# macOSの場合
brew install python
```

## 📈 今後の拡張予定

- [ ] Slack通知連携
- [ ] 定期実行（cron/launchd）
- [ ] Webダッシュボード
- [ ] 部門間の連携（SNS→集客の自動連携など）

---

Made with ❤️ for AILE SHIGA
