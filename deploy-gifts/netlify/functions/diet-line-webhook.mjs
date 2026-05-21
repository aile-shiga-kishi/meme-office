import crypto from 'crypto';

// あいさつメッセージ（3吹き出し）
const WELCOME_MSG = {
  type: 'text',
  text: `{name}さん、はじめまして！

整骨院12店舗の副代表
きし ゆうき です。

友だち追加ありがとうございます☺️

こちらでは、
あなたの体に合った「次の一歩」を
一緒に見つける

【無料Zoomダイエット相談】

のご案内をしています。`
};

const BENEFITS_MSG = {
  type: 'text',
  text: `━━━━━━━━━━━━━
🔍 無料Zoomダイエット相談で
　 わかること
━━━━━━━━━━━━━

① あなたの体の「現在地」
→ 数千人の体と向き合ってきた
　 プロの目で丁寧に分析します

② あなた専用の「改善ロードマップ」
→ タイプ×生活習慣に合わせた
　 具体的なステップをお伝えします

③ 「これだけやればいい」の明確化
→ 情報が多すぎて迷っている方に、
　 あなたの優先順位を整理します

✅ 完全無料
✅ カメラOFFでOK
✅ 売り込み一切なし
✅ 約20〜30分`
};

const FLOW_MSG = {
  type: 'text',
  text: `━━━━━━━━━━━━━
📋 相談までの流れ
━━━━━━━━━━━━━

Step1
このトーク画面に「無料相談」と送る

Step2
かんたんなヒアリングに回答
（お名前・気になる部位・希望日時）

Step3
日程確定 → Zoomリンクをお届け

━━━━━━━━━━━━━

「自分に合ったダイエット法が
　わからない…」
「何から始めればいいか知りたい」

そんな方はお気軽に、
「無料相談」と送ってくださいね😊

平日夜・土日もOKです🙏`
};

// 応答メッセージ（「無料相談」キーワード）
const CONSULTATION_REPLY = {
  type: 'text',
  text: `ご連絡ありがとうございます！

無料Zoomダイエット相談のお申し込みですね😊

以下の情報を教えていただけますか？

━━━━━━━━━━━━━
📋 かんたんヒアリング
━━━━━━━━━━━━━

①お名前（ニックネームでOK）

②一番気になっている部位は？
 → ヒップ / お腹 / 両方 / その他

③ご希望の日時（候補を2〜3つ）
 → 平日夜・土日もOKです

━━━━━━━━━━━━━

上記を送っていただければ、
日程を確定してZoomリンクをお送りします。

※ 完全無料・売り込みなしなので
　ご安心ください🙏`
};

const CHANNEL_ID = '2009828102';
const CHANNEL_SECRET_ENV = 'DIET_LINE_CHANNEL_SECRET';

async function getAccessToken() {
  const secret = process.env[CHANNEL_SECRET_ENV];
  const res = await fetch('https://api.line.me/v2/oauth/accessToken', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `grant_type=client_credentials&client_id=${CHANNEL_ID}&client_secret=${secret}`
  });
  const data = await res.json();
  return data.access_token;
}

async function getProfile(accessToken, userId) {
  try {
    const res = await fetch(`https://api.line.me/v2/bot/profile/${userId}`, {
      headers: { 'Authorization': `Bearer ${accessToken}` }
    });
    if (res.ok) {
      const data = await res.json();
      return data.displayName || '';
    }
  } catch {}
  return '';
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

function replaceNamePlaceholder(msg, name) {
  return { ...msg, text: msg.text.replace('{name}', name || 'あなた') };
}

export default async (req) => {
  if (req.method === 'GET') {
    return new Response('OK', { status: 200 });
  }

  if (req.method !== 'POST') {
    return new Response('Method not allowed', { status: 405 });
  }

  const channelSecret = process.env[CHANNEL_SECRET_ENV];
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
    const userId = event.source?.userId;
    if (!userId) continue;

    try {
      const accessToken = await getAccessToken();

      if (event.type === 'follow') {
        // フォロー時 → あいさつメッセージ3吹き出し
        const name = await getProfile(accessToken, userId);
        await sendPushMessage(accessToken, userId, [
          replaceNamePlaceholder(WELCOME_MSG, name),
          BENEFITS_MSG,
          FLOW_MSG
        ]);
        console.log(`[diet-follow] Sent greeting to ${userId} (${name})`);
      }

      if (event.type === 'message' && event.message?.type === 'text') {
        const text = event.message.text.trim();
        // 「無料相談」「無料」「相談」「申し込み」キーワード
        if (/無料相談|無料.*相談|相談.*申し込み|申し込み|申込/.test(text)) {
          await sendPushMessage(accessToken, userId, [CONSULTATION_REPLY]);
          console.log(`[diet-keyword] Sent consultation reply to ${userId}`);
        }
      }
    } catch (err) {
      console.error(`[diet-webhook] Error:`, err.message);
    }
  }

  return new Response(JSON.stringify({ status: 'ok' }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' }
  });
};

export const config = {
  path: '/.netlify/functions/diet-line-webhook'
};
