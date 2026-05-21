#!/bin/bash
# Day3 ステップ配信スクリプト（2026-05-03 08:00 JST）

ACCESS_TOKEN=$(curl -s -X POST 'https://api.line.me/v2/oauth/accessToken' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d "grant_type=client_credentials&client_id=${LINE_CHANNEL_ID}&client_secret=${LINE_CHANNEL_SECRET}" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))")

curl -s -X POST 'https://api.line.me/v2/bot/message/broadcast' \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
  "messages": [
    {
      "type": "text",
      "text": "おはようございます☀️\n\n3日間の最終日！\n最後のプレゼントをお届けします🎁\n\n━━━━━━━━━━━━━\n📦 Day3 プレゼント到着！\n━━━━━━━━━━━━━\n\n🎁 特典③\nヒップ・お腹が変わる\n7日間ボディメイクプログラム\n\n1日1つ、チェックするだけ。\n7日間で体の変化を実感できます👇\n\n▼ プログラムを始める\nhttps://kishi-gifts.vercel.app/gift-03-7day-program.html\n\n━━━━━━━━━━━━━\n\n3つの特典を全て受け取っていただき\nありがとうございます！\n\n「自分のタイプは分かったけど、\n　具体的に何から始めたらいいか分からない…」\n\nそんな方には、\n無料のZoom体型診断も行っています。\n\n✅ 完全無料\n✅ カメラOFFでOK\n✅ 売り込み一切なし\n✅ 20〜30分\n\nこのトーク画面に「無料相談」と\n送るだけでOKです😊"
    }
  ]
}'

echo "[$(date)] Day3 sent" >> /Users/kishiyuuki/Documents/Claudeプロジェクトファイル/ai-ceo-center/deploy-gifts/step-delivery.log
