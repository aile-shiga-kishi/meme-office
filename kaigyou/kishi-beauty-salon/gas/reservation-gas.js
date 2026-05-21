/**
 * KISHI BEAUTY SALON 予約受付 - Google Apps Script
 *
 * 機能:
 * 1. 予約データをスプレッドシートに記録
 * 2. LINE Messaging API でオーナーに通知
 *
 * セットアップ手順:
 * 1. Google Drive で新しいスプレッドシートを作成（名前: KISHI BEAUTY SALON 予約管理）
 * 2. スプレッドシートのIDをSPREADSHEET_IDに設定
 * 3. Google Apps Script (script.google.com) で新しいプロジェクトを作成
 * 4. このコードを貼り付け
 * 5. LINE_CHANNEL_ACCESS_TOKEN を設定
 * 6. デプロイ → ウェブアプリ → アクセス: 全員 → デプロイ
 * 7. 表示されたURLをreserve.htmlのGAS_ENDPOINTに設定
 */

// ===== 設定 =====
const SPREADSHEET_ID = ''; // スプレッドシートのIDを入れる
const SHEET_NAME = '予約一覧';
const LINE_CHANNEL_ACCESS_TOKEN = ''; // LINE Messaging APIのトークン
const LINE_OWNER_USER_ID = 'U0236588aa420abdbe4f38529c710cb75'; // きしゆうきのユーザーID

// ===== POST受信 =====
function doPost(e) {
  try {
    const data = JSON.parse(e.postData.contents);

    // スプレッドシートに記録
    saveToSheet(data);

    // LINE通知
    sendLineNotification(data);

    return ContentService
      .createTextOutput(JSON.stringify({ status: 'ok' }))
      .setMimeType(ContentService.MimeType.JSON);

  } catch (error) {
    console.error('Error:', error);
    return ContentService
      .createTextOutput(JSON.stringify({ status: 'error', message: error.toString() }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

// ===== CORS対応 =====
function doGet(e) {
  return ContentService
    .createTextOutput(JSON.stringify({ status: 'ok', message: 'KISHI BEAUTY SALON Reservation API' }))
    .setMimeType(ContentService.MimeType.JSON);
}

// ===== スプレッドシート記録 =====
function saveToSheet(data) {
  const ss = SpreadsheetApp.openById(SPREADSHEET_ID);
  let sheet = ss.getSheetByName(SHEET_NAME);

  // シートがなければ作成してヘッダーを入れる
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
    sheet.appendRow([
      '受付日時', 'ステータス', 'ご来院', 'メニュー',
      '第1希望日', '第2希望日', '希望時間',
      'お名前', 'フリガナ', '電話番号', 'メール', 'ご要望'
    ]);
    // ヘッダー行の装飾
    const headerRange = sheet.getRange(1, 1, 1, 12);
    headerRange.setBackground('#b8965a');
    headerRange.setFontColor('#ffffff');
    headerRange.setFontWeight('bold');
    sheet.setFrozenRows(1);
  }

  const now = Utilities.formatDate(new Date(), 'Asia/Tokyo', 'yyyy/MM/dd HH:mm:ss');

  sheet.appendRow([
    now,
    '未確認',
    data.visitType || '',
    data.menu || '',
    data.date1 || '',
    data.date2 || '',
    data.time || '',
    data.name || '',
    data.kana || '',
    data.tel || '',
    data.email || '',
    data.note || ''
  ]);
}

// ===== LINE通知 =====
function sendLineNotification(data) {
  if (!LINE_CHANNEL_ACCESS_TOKEN || !LINE_OWNER_USER_ID) return;

  const message = [
    '--- 新規予約 ---',
    '',
    'KISHI BEAUTY SALON',
    '',
    '[ご来院] ' + (data.visitType || ''),
    '[メニュー] ' + (data.menu || ''),
    '[第1希望] ' + (data.date1 || '') + ' ' + (data.time || ''),
    '[第2希望] ' + (data.date2 || '-'),
    '',
    '[お名前] ' + (data.name || ''),
    '[フリガナ] ' + (data.kana || ''),
    '[電話] ' + (data.tel || ''),
    '[メール] ' + (data.email || '-'),
    '[ご要望] ' + (data.note || '-'),
    '',
    '--- スプレッドシートで確認 ---'
  ].join('\n');

  const payload = {
    to: LINE_OWNER_USER_ID,
    messages: [{
      type: 'text',
      text: message
    }]
  };

  UrlFetchApp.fetch('https://api.line.me/v2/bot/message/push', {
    method: 'post',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + LINE_CHANNEL_ACCESS_TOKEN
    },
    payload: JSON.stringify(payload)
  });
}

// ===== テスト用 =====
function testReservation() {
  const testData = {
    visitType: '初回',
    menu: '小顔美容整体コース',
    date1: '2026-05-10',
    date2: '2026-05-11',
    time: '14:00',
    name: 'テスト太郎',
    kana: 'テストタロウ',
    tel: '090-0000-0000',
    email: 'test@example.com',
    note: 'テスト予約です'
  };

  saveToSheet(testData);
  console.log('テストデータをスプレッドシートに記録しました');
}
