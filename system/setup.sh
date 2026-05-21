#!/bin/bash
# AI社長室コマンドセンター セットアップスクリプト

echo "🏢 AI社長室コマンドセンター セットアップ"
echo "========================================"
echo ""

# Python確認
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 が見つかりません"
    echo "   brew install python でインストールしてください"
    exit 1
fi
echo "✅ Python3: $(python3 --version)"

# pipでanthropic インストール
echo ""
echo "📦 必要なパッケージをインストール中..."
pip3 install anthropic --quiet

if [ $? -eq 0 ]; then
    echo "✅ anthropic パッケージをインストールしました"
else
    echo "❌ パッケージのインストールに失敗しました"
    exit 1
fi

# APIキー確認
echo ""
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "⚠️  ANTHROPIC_API_KEY が設定されていません"
    echo ""
    echo "以下のコマンドでAPIキーを設定してください:"
    echo ""
    echo '  export ANTHROPIC_API_KEY="your-api-key-here"'
    echo ""
    echo "永続化するには:"
    echo ""
    echo '  echo '\''export ANTHROPIC_API_KEY="your-api-key-here"'\'' >> ~/.zshrc'
    echo '  source ~/.zshrc'
    echo ""
else
    echo "✅ ANTHROPIC_API_KEY が設定されています"
fi

# 完了
echo ""
echo "========================================"
echo "🎉 セットアップ完了！"
echo ""
echo "使い方:"
echo "  python3 ceo.py --morning        # 朝のブリーフィング"
echo "  python3 ceo.py -i               # 対話モード"
echo "  python3 ceo.py \"指示内容\"       # 全部門に指示"
echo ""
