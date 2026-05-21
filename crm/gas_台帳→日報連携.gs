/**
 * ====================================================
 * AILE SHIGA 台帳 → 日報 自動連携スクリプト
 * ====================================================
 *
 * 【設置方法】
 * 1. 台帳スプレッドシートを開く
 * 2. メニュー「拡張機能」→「Apps Script」をクリック
 * 3. このコードを全て貼り付けて保存
 * 4. 初回のみ: メニュー「実行」→「initialSetup」を実行（権限を許可）
 * 5. 完了！以降は台帳を編集するたびに自動で日報に反映されます
 *
 * 【手動同期】
 * 台帳スプレッドシートのメニューに「AILE連携」が追加されます
 * 「AILE連携」→「全日一括同期」で全日分を一括同期
 * 「AILE連携」→「今日の日報を同期」で本日分のみ同期
 */

// ========== 設定 ==========
const DAILY_REPORT_SS_ID = '1xWHZsviekjupuywqYTxASZ9VObQRNJaRfRHYStFDEs8';

// ========== メニュー追加 ==========
function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('AILE連携')
    .addItem('今日の日報を同期', 'syncToday')
    .addItem('全日一括同期', 'syncAllDays')
    .addSeparator()
    .addItem('初期セットアップ', 'initialSetup')
    .addToUi();
}

// ========== 初期セットアップ ==========
function initialSetup() {
  // トリガー設定
  const triggers = ScriptApp.getProjectTriggers();
  triggers.forEach(t => ScriptApp.deleteTrigger(t));

  ScriptApp.newTrigger('onEditSync')
    .forSpreadsheet(SpreadsheetApp.getActive())
    .onEdit()
    .create();

  SpreadsheetApp.getUi().alert(
    'セットアップ完了！\n\n' +
    '台帳を編集すると自動的に日報に反映されます。\n' +
    'メニュー「AILE連携」からも手動同期できます。'
  );
}

// ========== 自動同期（編集時トリガー） ==========
function onEditSync(e) {
  try {
    const sheet = e.source.getActiveSheet();
    const sheetName = sheet.getName();

    // 「○日」シートかチェック
    const dayMatch = sheetName.match(/^(\d{1,2})日$/);
    if (!dayMatch) return;

    const day = parseInt(dayMatch[1]);
    if (day < 1 || day > 31) return;

    // 少し待ってから同期（連続入力対応）
    Utilities.sleep(500);
    syncDay(day);
  } catch (err) {
    console.log('onEditSync error: ' + err.message);
  }
}

// ========== 今日を同期 ==========
function syncToday() {
  const today = new Date().getDate();
  syncDay(today);
  SpreadsheetApp.getUi().alert(today + '日の日報を同期しました！');
}

// ========== 全日一括同期 ==========
function syncAllDays() {
  const ui = SpreadsheetApp.getUi();
  const response = ui.alert('全日一括同期', '1日〜31日の全日分を日報に同期します。\n少し時間がかかります。実行しますか？', ui.ButtonSet.YES_NO);
  if (response !== ui.Button.YES) return;

  let count = 0;
  for (let day = 1; day <= 31; day++) {
    try {
      const ledger = SpreadsheetApp.getActive();
      const sheetName = day + '日';
      if (ledger.getSheetByName(sheetName)) {
        syncDay(day);
        count++;
      }
    } catch (e) {
      console.log(day + '日の同期エラー: ' + e.message);
    }
  }

  ui.alert(count + '日分の日報を同期しました！');
}

// ========== メイン同期処理 ==========
function syncDay(day) {
  const ledger = SpreadsheetApp.getActive();
  const sheetName = day + '日';
  const ledgerSheet = ledger.getSheetByName(sheetName);
  if (!ledgerSheet) return;

  const reportSS = SpreadsheetApp.openById(DAILY_REPORT_SS_ID);
  const reportSheet = reportSS.getSheetByName(sheetName);
  if (!reportSheet) return;

  // ===== 台帳からデータ読み取り =====
  const data = readLedgerData(ledgerSheet);

  // ===== 日報に書き込み =====
  writeDailyReport(reportSheet, data);
}

// ========== 台帳データ読み取り ==========
function readLedgerData(sheet) {
  const result = {
    // ヘッダー集計値（Row 2-7）
    kanrihi: toNum(sheet.getRange('G2').getValue()),        // 管理費
    jihi: toNum(sheet.getRange('N2').getValue()),            // 自費施術合計
    genkin: toNum(sheet.getRange('G3').getValue()),          // 現金
    credit: toNum(sheet.getRange('N3').getValue()),          // 総クレジット
    kaiinhi: toNum(sheet.getRange('G4').getValue()),         // 会員費
    ginko: toNum(sheet.getRange('N4').getValue()),           // 銀行預け入れ
    kure: toNum(sheet.getRange('G5').getValue()),            // クレ
    paypay: toNum(sheet.getRange('G6').getValue()),          // PAYPAY
    goukei: toNum(sheet.getRange('G7').getValue()),          // 合計売上

    // 構成比（Row 7）
    kyo: toNum(sheet.getRange('K7').getValue()),             // 矯
    h: toNum(sheet.getRange('L7').getValue()),               // H
    raku: toNum(sheet.getRange('M7').getValue()),            // 楽
    b: toNum(sheet.getRange('N7').getValue()),               // B
    kaiin: toNum(sheet.getRange('O7').getValue()),           // 会員
    ib: toNum(sheet.getRange('P7').getValue()),              // IB

    // 新患No
    shinkanNo: sheet.getRange('A5').getValue() || '',
    shinkanSu: toNum(sheet.getRange('B4').getValue()) || 0, // 新患行の近く

    // 個別患者データ（Row 11〜44）
    patients: [],

    // 集計用
    totalVisits: 0,
    newPatients: 0,
    sources: { HP: 0, existing: 0, shokai: 0, tori: 0, HPB: 0, other: 0 },

    // 施術種別カウント
    kubi: 0, koshi: 0, neko: 0, hCount: 0, rakuCount: 0, biyou: 0, kaiinCount: 0, ibCount: 0,

    // 売上詳細
    cashTotal: 0, kaiinhiTotal: 0, creditTotal: 0, paypayTotal: 0,
  };

  // Row 11〜44: 患者データ
  const dataRange = sheet.getRange(11, 1, 34, 20).getValues();

  for (let i = 0; i < dataRange.length; i++) {
    const row = dataRange[i];
    const num = row[0];    // A: 人数（番号）
    const route = row[1];  // B: 経路
    const karteNo = row[2]; // C: 番号
    const name = row[3];   // D: 名前
    const staff = row[4];  // E: 担当
    const mgmt = row[5];   // F: 管理費
    const gaku = row[6];   // G: 学/きんでん
    const memo = row[7];   // H: メモ
    const kubi = row[8];   // I: 頸
    const koshi = row[9];  // J: 腰
    const neko = row[10];  // K: 猫
    const hVal = row[11];  // L: H
    const rakuVal = row[12]; // M: 楽
    const biyouVal = row[13]; // N: 美容
    const kaiinVal = row[14]; // O: 会員
    const ibVal = row[15]; // P: IB
    const cash = row[16];  // Q: 現金
    const kaiinFee = row[17]; // R: 会員費
    const cre = row[18];   // S: クレ
    const pay = row[19];   // T: PAYPAY

    // 名前が空 or #N/A なら来院なし
    if (!name || name === '#N/A' || name === '' || String(name).trim() === '') continue;

    result.totalVisits++;

    // 経路から新患判定・集計
    if (route) {
      const r = String(route).trim();
      if (r === 'HP' || r === 'ＨＰ') { result.sources.HP++; result.newPatients++; }
      else if (r === '既' || r === '既存') result.sources.existing++;
      else if (r === '紹' || r === '紹介') { result.sources.shokai++; result.newPatients++; }
      else if (r === '通' || r === '通りがかり') { result.sources.tori++; result.newPatients++; }
      else if (r === 'HPB' || r === 'ＨＰＢ') { result.sources.HPB++; result.newPatients++; }
      else if (r) { result.sources.other++; result.newPatients++; }
    }

    // 施術チェック
    if (kubi === true || kubi === 'TRUE') result.kubi++;
    if (koshi === true || koshi === 'TRUE') result.koshi++;
    if (neko === true || neko === 'TRUE') result.neko++;
    if (hVal === true || hVal === 'TRUE') result.hCount++;
    if (rakuVal === true || rakuVal === 'TRUE') result.rakuCount++;
    if (biyouVal === true || biyouVal === 'TRUE') result.biyou++;
    if (kaiinVal === true || kaiinVal === 'TRUE') result.kaiinCount++;
    if (ibVal === true || ibVal === 'TRUE') result.ibCount++;

    // 売上集計
    result.cashTotal += toNum(cash);
    result.kaiinhiTotal += toNum(kaiinFee);
    result.creditTotal += toNum(cre);
    result.paypayTotal += toNum(pay);

    result.patients.push({
      num, route, karteNo, name, staff, mgmt, memo,
      kubi, koshi, neko, h: hVal, raku: rakuVal, biyou: biyouVal,
      kaiin: kaiinVal, ib: ibVal, cash, kaiinFee, cre, pay
    });
  }

  // 既存患者数 = 総来院数 - 新患数
  result.existingPatients = result.totalVisits - result.newPatients;

  return result;
}

// ========== 日報書き込み ==========
function writeDailyReport(sheet, data) {
  // --- 本日 来院数 (Row 10-12) ---
  // 総来院数
  sheet.getRange('C10').setValue(data.totalVisits);            // 本日 総来院数
  sheet.getRange('H10').setValue(data.existingPatients);       // 既存
  // 再診 = 既存と同じ意味で使用されている場合

  // --- 新患 (Row 13) ---
  sheet.getRange('C13').setValue(data.newPatients);             // 新患合計
  sheet.getRange('E13').setValue(data.sources.HP);              // HP
  sheet.getRange('G13').setValue(data.sources.existing);        // 既（再診の既存）
  sheet.getRange('I13').setValue(data.sources.shokai);          // 紹介
  sheet.getRange('K13').setValue(data.sources.tori);            // 通りがかり
  sheet.getRange('M13').setValue(data.sources.HPB);             // HPB
  sheet.getRange('O13').setValue(data.sources.other);           // 他

  // --- 売上 本日 (Row 21-31) ---
  sheet.getRange('C21').setValue(data.kanrihi);                 // 管理費
  sheet.getRange('C22').setValue(data.jihi);                    // 自費施術
  sheet.getRange('C23').setValue(data.kure + data.paypay);      // クレ（クレ+PayPay）
  // 物販・小顔/美鍼・楽トレ・育毛・O脚・美容・会員は構成比から
  // sheet.getRange('C24').setValue(...); // 物販 → 台帳に項目なし
  // 構成比の数値をそのまま反映
  sheet.getRange('C31').setValue(data.goukei);                  // 計（合計売上）

  // --- 構成比 (Row 5-6) ---
  // 本日の構成比数値（Row 6はラベルのみ、Row 5に数値入力不要なら）
  // 構成比はK(矯正),A,H,楽,小/美,発,巻,美容の人数
  // 台帳の構成比行(Row7)の値を日報の構成比行に反映
  sheet.getRange('D6').setValue(data.kyo);   // K（矯正）
  sheet.getRange('F6').setValue(0);           // A（鍼）→ 台帳に対応なし
  sheet.getRange('H6').setValue(data.h);      // H
  sheet.getRange('J6').setValue(data.raku);   // 楽
  sheet.getRange('L6').setValue(data.b);      // 小/美
  sheet.getRange('N6').setValue(0);           // 発 → 台帳に対応なし
  sheet.getRange('P6').setValue(0);           // 巻 → 台帳に対応なし
  sheet.getRange('R6').setValue(data.biyou);  // 美容

  // --- 現金管理 (Row 44-48) ---
  sheet.getRange('C45').setValue(data.cashTotal);               // 現金過不足(+)相当
  sheet.getRange('C47').setValue(data.creditTotal + data.paypayTotal); // クレジット
  sheet.getRange('V45').setValue(data.ginko);                   // 銀行預入
}

// ========== ユーティリティ ==========
function toNum(val) {
  if (val === null || val === undefined || val === '' || val === '#N/A' || val === '#REF!') return 0;
  const n = Number(String(val).replace(/[¥,円]/g, ''));
  return isNaN(n) ? 0 : n;
}
