const fetch = require('node-fetch');
const { getStore } = require('@netlify/blobs');
const { DAY1_MESSAGE, DAY2_MESSAGE, DAY3_MESSAGE } = require('./messages');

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
  console.log(`Push to ${userId}: status ${res.status}`);
  return res.status;
}

// 日本時間(JST = UTC+9)の現在時刻を取得
function getJSTNow() {
  const now = new Date();
  // UTC時刻にJSTオフセット(+9時間)を加算
  return new Date(now.getTime() + 9 * 60 * 60 * 1000);
}

// followedAtからの経過時間と現在のJST時刻に基づいて送信判定
function shouldSendDay1(followedAt, jstNow) {
  // Day 1: 翌日 20:00 JST
  const followed = new Date(followedAt);
  const followedJST = new Date(followed.getTime() + 9 * 60 * 60 * 1000);

  // 翌日の20:00 JSTを計算
  const targetDate = new Date(followedJST);
  targetDate.setDate(targetDate.getDate() + 1);
  targetDate.setHours(20, 0, 0, 0);

  // 現在時刻がターゲット時刻を過ぎているか
  return jstNow >= targetDate;
}

function shouldSendDay2(followedAt, jstNow) {
  // Day 2: 2日後 12:00 JST
  const followed = new Date(followedAt);
  const followedJST = new Date(followed.getTime() + 9 * 60 * 60 * 1000);

  const targetDate = new Date(followedJST);
  targetDate.setDate(targetDate.getDate() + 2);
  targetDate.setHours(12, 0, 0, 0);

  return jstNow >= targetDate;
}

function shouldSendDay3(followedAt, jstNow) {
  // Day 3: 3日後 20:00 JST
  const followed = new Date(followedAt);
  const followedJST = new Date(followed.getTime() + 9 * 60 * 60 * 1000);

  const targetDate = new Date(followedJST);
  targetDate.setDate(targetDate.getDate() + 3);
  targetDate.setHours(20, 0, 0, 0);

  return jstNow >= targetDate;
}

// 15分ごとに実行（cron: every 15 minutes）
exports.handler = async (event) => {
  console.log('Step scheduler triggered at', new Date().toISOString());

  const store = getStore('followers');
  const jstNow = getJSTNow();
  let token = null;

  try {
    // 全フォロワーを取得
    const { blobs } = await store.list();
    console.log(`Found ${blobs.length} followers to check`);

    for (const blob of blobs) {
      try {
        const follower = await store.get(blob.key, { type: 'json' });
        if (!follower) continue;

        let updated = false;

        // Day 1チェック
        if (!follower.day1Sent && shouldSendDay1(follower.followedAt, jstNow)) {
          if (!token) token = await getAccessToken();
          await sendPushMessage(token, follower.userId, DAY1_MESSAGE);
          follower.day1Sent = true;
          updated = true;
          console.log(`Sent Day 1 to ${follower.userId}`);
        }

        // Day 2チェック（Day 1が送信済みの場合のみ）
        if (follower.day1Sent && !follower.day2Sent && shouldSendDay2(follower.followedAt, jstNow)) {
          if (!token) token = await getAccessToken();
          await sendPushMessage(token, follower.userId, DAY2_MESSAGE);
          follower.day2Sent = true;
          updated = true;
          console.log(`Sent Day 2 to ${follower.userId}`);
        }

        // Day 3チェック（Day 2が送信済みの場合のみ）
        if (follower.day2Sent && !follower.day3Sent && shouldSendDay3(follower.followedAt, jstNow)) {
          if (!token) token = await getAccessToken();
          await sendPushMessage(token, follower.userId, DAY3_MESSAGE);
          follower.day3Sent = true;
          updated = true;
          console.log(`Sent Day 3 to ${follower.userId}`);
        }

        // 更新があれば保存
        if (updated) {
          await store.setJSON(blob.key, follower);
        }
      } catch (e) {
        console.error(`Error processing follower ${blob.key}:`, e);
      }
    }
  } catch (e) {
    console.error('Scheduler error:', e);
  }

  return { statusCode: 200, body: 'OK' };
};
