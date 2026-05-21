// 毎日08:00 JST (23:00 UTC前日) に実行
// Day2: フォローから1日後のユーザーに特典②を送信
// Day3: フォローから2日後のユーザーに特典③を送信

const DAY2_MESSAGE = {
  type: 'text',
  text: `おはようございます☀️
きし ゆうき です。

昨日のタイプ診断、やってみましたか？

━━━━━━━━━━━━━
📦 Day2 プレゼント到着！
━━━━━━━━━━━━━

🎁 特典②
タイプ別｜ヒップ・お腹を変える
3つの習慣

昨日の診断結果に合わせた
「あなた専用の改善習慣」をお伝えします👇

▼ 今すぐ見る
https://kishi-gifts.vercel.app/gift-02-type-habits.html

明日は最後のプレゼント、
「7日間プログラム」をお届けしますね！`
};

const DAY3_MESSAGE = {
  type: 'text',
  text: `おはようございます☀️

3日間の最終日！
最後のプレゼントをお届けします🎁

━━━━━━━━━━━━━
📦 Day3 プレゼント到着！
━━━━━━━━━━━━━

🎁 特典③
ヒップ・お腹が変わる
7日間ボディメイクプログラム

1日1つ、チェックするだけ。
7日間で体の変化を実感できます👇

▼ プログラムを始める
https://kishi-gifts.vercel.app/gift-03-7day-program.html

━━━━━━━━━━━━━

3つの特典を全て受け取っていただき
ありがとうございます！

「自分のタイプは分かったけど、
　具体的に何から始めたらいいか分からない…」

そんな方には、
無料のZoom体型診断も行っています。

✅ 完全無料
✅ カメラOFFでOK
✅ 売り込み一切なし
✅ 20〜30分

このトーク画面に「無料相談」と
送るだけでOKです😊`
};

async function getAccessToken() {
  const channelId = process.env.LINE_CHANNEL_ID;
  const channelSecret = process.env.LINE_CHANNEL_SECRET;

  const res = await fetch('https://api.line.me/v2/oauth/accessToken', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `grant_type=client_credentials&client_id=${channelId}&client_secret=${channelSecret}`
  });
  const data = await res.json();
  return data.access_token;
}

async function sendPushMessage(accessToken, userId, messages) {
  const res = await fetch('https://api.line.me/v2/bot/message/push', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${accessToken}`
    },
    body: JSON.stringify({ to: userId, messages })
  });
  return { ok: res.ok, status: res.status };
}

async function getStore() {
  try {
    const { getStore } = await import('@netlify/blobs');
    return getStore('line-step-users');
  } catch {
    return null;
  }
}

export default async () => {
  const store = await getStore();
  if (!store) {
    console.log('[schedule] Netlify Blobs not available');
    return new Response('Blobs not available', { status: 500 });
  }

  const now = new Date();
  const accessToken = await getAccessToken();
  let sent = { day2: 0, day3: 0, cleaned: 0 };

  // 全ユーザーをスキャン
  const { blobs } = await store.list();

  for (const blob of blobs) {
    const userData = await store.getJSON(blob.key);
    if (!userData) continue;

    const followDate = new Date(userData.followDate);
    const daysSinceFollow = Math.floor((now - followDate) / (1000 * 60 * 60 * 24));

    if (daysSinceFollow >= 1 && userData.lastSent === 1) {
      // Day2送信
      const result = await sendPushMessage(accessToken, userData.userId, [DAY2_MESSAGE]);
      if (result.ok) {
        userData.lastSent = 2;
        await store.setJSON(blob.key, userData);
        sent.day2++;
        console.log(`[schedule] Sent Day2 to ${userData.userId}`);
      }
    } else if (daysSinceFollow >= 2 && userData.lastSent === 2) {
      // Day3送信
      const result = await sendPushMessage(accessToken, userData.userId, [DAY3_MESSAGE]);
      if (result.ok) {
        userData.lastSent = 3;
        await store.setJSON(blob.key, userData);
        sent.day3++;
        console.log(`[schedule] Sent Day3 to ${userData.userId}`);
      }
    } else if (userData.lastSent === 3) {
      // 配信完了ユーザーは30日後に削除
      if (daysSinceFollow > 30) {
        await store.delete(blob.key);
        sent.cleaned++;
      }
    }
  }

  console.log(`[schedule] Results: Day2=${sent.day2}, Day3=${sent.day3}, Cleaned=${sent.cleaned}`);
  return new Response(JSON.stringify(sent), {
    status: 200,
    headers: { 'Content-Type': 'application/json' }
  });
};

// 毎日23:00 UTC = 08:00 JST に実行
export const config = {
  schedule: '0 23 * * *'
};
