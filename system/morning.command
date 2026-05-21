#!/bin/bash
# 朝のブリーフィング実行スクリプト
# ダブルクリックで実行できるショートカット

cd "$(dirname "$0")"

echo ""
echo "🌅 おはようございます！"
echo "   AI社長室 朝のブリーフィングを開始します..."
echo ""

python3 ceo.py --morning

echo ""
echo "📁 レポートは outputs/ フォルダに保存されました"
echo ""
read -p "Enterキーで終了..."
