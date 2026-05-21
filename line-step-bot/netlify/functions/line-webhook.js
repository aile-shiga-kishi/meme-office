const crypto = require('crypto');
const fetch = require('node-fetch');
const { getStore } = require('@netlify/blobs');
const { DAY0_MESSAGE } = require('./messages');

const CHANNEL_SECRET = '57ff58a3b4c2cfa31131645ddd45f60a';
const CHANNEL_ID = '2009806536';

// アクセストークンを取得
async function getAccessToken() {
  const res = await fetch('https://api.line.me/v2/oauth/accessToken', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `grant_type=client_credentials&client_id=${CHANNEL_ID}&client_secret=${CHANNEL_SECRET}`
  });
  const data = await res.json();
  return data.access_token;
}

// メッセージ送信
async function sendPushMessage(token, userId, text) {
  const res = await fetch('https://api.line.me/v2/bot/message/push', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify({
      to: userId,
      messages: [{ type: 'text', text }]
    })
  });
  return res.status;
}

// 署名検証
function verifySignature(body, signature) {
  const hash = crypto
    .createHmac('SHA256', CHANNEL_SECRET)
    .update(body)
    .digest('base64');
  return hash === signature;
}

exports.handler = async (event) => {
  if (event.httpMethod !== 'POST') {
    return { statusCode: 200, body: 'OK' };
  }

  // 署名検証
  const signature = event.headers['x-line-signature'];
  if (signature && !verifySignature(event.body, signature)) {
    return { statusCode: 403, body: 'Invalid signature' };
  }

  const body = JSON.parse(event.body);
  const events = body.events || [];

  for (const evt of events) {
    // 友だち追加イベント
    if (evt.type === 'follow') {
      const userId = evt.source.userId;
      const followedAt = new Date(evt.timestamp).toISOString();

      // Day 0メッセージを即送信
      const token = await getAccessToken();
      await sendPushMessage(token, userId, DAY0_MESSAGE);

      // フォロワー情報を保存（ステップ配信スケジュール用）
      try {
        const store = getStore('followers');
        const followerData = {
          userId,
          followedAt,
          day1Sent: false,  // 翌日 20:00
          day2Sent: false,  // 2日後 12:00
          day3Sent: false   // 3日後 20:00
        };
        await store.setJSON(userId, followerData);
        console.log(`Saved follower: ${userId} at ${followedAt}`);
      } catch (e) {
        console.error('Failed to save follower:', e);
      }
    }
  }

  return { statusCode: 200, body: 'OK' };
};
