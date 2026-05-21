#!/bin/bash
# Day2 ステップ配信スクリプト（2026-05-02 08:00 JST）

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
      "text": "おはようございます☀️\nきし ゆうき です。\n\n昨日のタイプ診断、やってみましたか？\n\n━━━━━━━━━━━━━\n📦 Day2 プレゼント到着！\n━━━━━━━━━━━━━\n\n🎁 特典②\nタイプ別｜ヒップ・お腹を変える\n3つの習慣\n\n昨日の診断結果に合わせた\n「あなた専用の改善習慣」をお伝えします👇\n\n▼ 今すぐ見る\nhttps://kishi-gifts.vercel.app/gift-02-type-habits.html\n\n明日は最後のプレゼント、\n「7日間プログラム」をお届けしますね！"
    }
  ]
}'

echo "[$(date)] Day2 sent" >> /Users/kishiyuuki/Documents/Claudeプロジェクトファイル/ai-ceo-center/deploy-gifts/step-delivery.log
