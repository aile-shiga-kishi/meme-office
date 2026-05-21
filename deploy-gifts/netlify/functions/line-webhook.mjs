import crypto from 'crypto';

// LINE特典メッセージ定義
const DAY1_MESSAGE = {
  type: 'text',
  text: `━━━━━━━━━━━━━
📦 Day1 プレゼント到着！
━━━━━━━━━━━━━

🎁 特典①
ヒップ・お腹がたるむ原因
タイプ診断

6つの質問に答えるだけで、
あなたのたるみの「原因タイプ」が分かります👇

▼ 今すぐ診断する
https://kishi-gifts.vercel.app/gift-01-type-shindan.html`
};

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

// ウェルカムメッセージ（あいさつ）
const WELCOME_MESSAGE = {
  type: 'text',
  text: `はじめまして！

美容整体師の きし ゆうき です。

友だち追加ありがとうございます☺️

登録のお礼に、
ヒップ・お腹のたるみを改善するための
【3大プレゼント】を用意しました🎁

今日から3日間、
1日1つずつお届けしますね！`
};

const PREVIEW_MESSAGE = {
  type: 'text',
  text: `━━━━━━━━━━━━━
🎁 3日間で届く無料プレゼント
━━━━━━━━━━━━━

📦 Day1（今日届きます）
→ ヒップ・お腹タイプ診断

📦 Day2（明日届きます）
→ タイプ別｜体が変わる3つの習慣

📦 Day3（明後日届きます）
→ 7日間ボディメイクプログラム

全て無料です！
楽しみにしていてくださいね✨`
};

// Netlify Blobs的な簡易ストレージ（KV Store代替）
// Netlify Blobsが使えない場合のフォールバックとして
// LINE webhook内でユーザーデータを管理
async function getStore() {
  try {
    const { getStore } = await import('@netlify/blobs');
    return getStore('line-step-users');
  } catch {
    return null;
  }
}

async function saveUser(userId, followDate) {
  const store = await getStore();
  if (store) {
    const data = { userId, followDate, lastSent: 1 };
    await store.setJSON(userId, data);
    return true;
  }
  return false;
}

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
  return res.ok;
}

function verifySignature(body, signature, channelSecret) {
  const hash = crypto.createHmac('SHA256', channelSecret)
    .update(body)
    .digest('base64');
  return hash === signature;
}

export default async (req, context) => {
  // GET request = webhook URL verification
  if (req.method === 'GET') {
    return new Response('OK', { status: 200 });
  }

  if (req.method !== 'POST') {
    return new Response('Method not allowed', { status: 405 });
  }

  const channelSecret = process.env.LINE_CHANNEL_SECRET;
  const body = await req.text();

  // 署名検証
  const signature = req.headers.get('x-line-signature');
  if (signature && channelSecret) {
    if (!verifySignature(body, signature, channelSecret)) {
      return new Response('Invalid signature', { status: 403 });
    }
  }

  let parsed;
  try {
    parsed = JSON.parse(body);
  } catch {
    return new Response('Invalid JSON', { status: 400 });
  }

  const events = parsed.events || [];

  for (const event of events) {
    if (event.type === 'follow') {
      const userId = event.source?.userId;
      if (!userId) continue;

      try {
        const accessToken = await getAccessToken();
        const now = new Date().toISOString();

        // ウェルカム + プレビュー + Day1を即時送信
        await sendPushMessage(accessToken, userId, [
          WELCOME_MESSAGE,
          PREVIEW_MESSAGE,
          DAY1_MESSAGE
        ]);

        // ユーザーをストレージに保存（Day2/Day3用）
        await saveUser(userId, now);

        console.log(`[follow] Sent Day1 to ${userId}`);
      } catch (err) {
        console.error(`[follow] Error for ${userId}:`, err.message);
      }
    }
  }

  return new Response(JSON.stringify({ status: 'ok' }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' }
  });
};

export const config = {
  path: '/.netlify/functions/line-webhook'
};
