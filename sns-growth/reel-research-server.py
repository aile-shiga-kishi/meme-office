#!/usr/bin/env python3
"""
SNSグロース部 リサーチ自動化サーバー
リールURL → ダウンロード → 文字起こし → 分析を全自動で実行
"""

import os
import sys
import json
import tempfile
import re
import traceback
from pathlib import Path
from datetime import datetime, timedelta

# Flask
from flask import Flask, request, jsonify
from flask_cors import CORS

# yt-dlp
import yt_dlp

# Whisper
import whisper

app = Flask(__name__)
CORS(app)

# Whisperモデル（初回起動時にダウンロード）
print("Whisperモデルを読み込み中（初回は数分かかります）...")
model = whisper.load_model("base")
print("Whisperモデル準備完了！")

TEMP_DIR = tempfile.mkdtemp(prefix="reel_research_")


def get_ydl_opts(output_path=None, extract_only=False):
    """yt-dlpオプションを生成（クッキー自動検出）"""
    opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': extract_only,
    }

    if output_path:
        opts['outtmpl'] = output_path
        opts['format'] = 'bestaudio/best'
        opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '128',
        }]

    # クッキー: cookies.txtがあればそれを使用
    cookie_file = os.path.join(os.path.dirname(__file__), 'cookies.txt')
    if os.path.exists(cookie_file):
        opts['cookiefile'] = cookie_file
    else:
        # Chromeのクッキーを試行（ログイン済みの場合）
        try:
            opts['cookiesfrombrowser'] = ('chrome',)
        except Exception:
            pass

    return opts


def download_reel(url):
    """Instagramリールをダウンロードしてファイルパスとメタデータを返す"""
    output_path = os.path.join(TEMP_DIR, "%(id)s.%(ext)s")
    ydl_opts = get_ydl_opts(output_path=output_path)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

        # ダウンロードされたファイルを探す
        video_id = info.get('id', 'unknown')
        mp3_path = os.path.join(TEMP_DIR, f"{video_id}.mp3")

        if not os.path.exists(mp3_path):
            for f in os.listdir(TEMP_DIR):
                if f.startswith(video_id):
                    mp3_path = os.path.join(TEMP_DIR, f)
                    break

        metadata = {
            'title': info.get('title', ''),
            'uploader': info.get('uploader', ''),
            'uploader_id': info.get('uploader_id', ''),
            'view_count': info.get('view_count', 0),
            'like_count': info.get('like_count', 0),
            'comment_count': info.get('comment_count', 0),
            'duration': info.get('duration', 0),
            'upload_date': info.get('upload_date', ''),
            'description': info.get('description', ''),
        }

        return mp3_path, metadata


def get_reel_metadata(url):
    """リールのメタデータのみ取得（ダウンロードなし）"""
    ydl_opts = get_ydl_opts()
    ydl_opts['skip_download'] = True

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return {
            'url': url,
            'title': info.get('title', ''),
            'uploader': info.get('uploader', ''),
            'uploader_id': info.get('uploader_id', ''),
            'view_count': info.get('view_count', 0),
            'like_count': info.get('like_count', 0),
            'comment_count': info.get('comment_count', 0),
            'duration': info.get('duration', 0),
            'upload_date': info.get('upload_date', ''),
            'description': info.get('description', ''),
            'thumbnail': info.get('thumbnail', ''),
        }


def transcribe_audio(audio_path):
    """Whisperで音声を文字起こし"""
    result = model.transcribe(
        audio_path,
        language="ja",
        fp16=False,
    )
    return result["text"]


def analyze_script(script, metadata=None):
    """台本を深掘り分析 — なぜ伸びたかの土台を特定する"""
    lines = [l.strip() for l in re.split(r'[。！!？?\n]+', script) if l.strip()]
    total_chars = len(script)
    hook = lines[0] if lines else ''
    duration = (metadata or {}).get('duration', 0) or 0
    views = (metadata or {}).get('view_count', 0) or 0
    likes = (metadata or {}).get('like_count', 0) or 0

    # ========================================
    # 1. フック深掘り分析（冒頭3秒 = 最重要）
    # ========================================
    hook_chars = len(hook)
    hook_has_question = bool(re.search(r'[？?]|ですか|ませんか|知ってる|知ってた', hook))
    hook_has_number = bool(re.search(r'\d+', hook))
    hook_has_negative = bool(re.search(r'やめて|ダメ|間違い|逆効果|NG|やばい|危険|注意|禁止', hook))
    hook_has_benefit = bool(re.search(r'簡単|たった|だけ|すぐ|一瞬|秒で|驚き|激変|劇的', hook))
    hook_has_authority = bool(re.search(r'プロ|専門|整体師|医師|年間|万人|実績', hook))
    hook_has_you = bool(re.search(r'あなた|みんな|してる人|やってない|実は', hook))

    # フック分類（より細かく）
    hook_type = 'その他'
    hook_type_detail = ''
    if hook_has_question and hook_has_you:
        hook_type = '共感・問いかけ型'
        hook_type_detail = '視聴者に「自分のこと？」と思わせて離脱を防ぐ'
    elif hook_has_negative:
        hook_type = '意外性・常識破壊型'
        hook_type_detail = '「え、ダメなの？」という驚きで手を止めさせる'
    elif hook_has_number and hook_has_benefit:
        hook_type = '数字×即効性型'
        hook_type_detail = '具体的な数字と「簡単さ」で期待値を上げる'
    elif hook_has_number:
        hook_type = '数字・結果提示型'
        hook_type_detail = '具体的な数字で信頼感と期待値を演出'
    elif hook_has_question:
        hook_type = '問いかけ型'
        hook_type_detail = '質問で視聴者の思考を止め、答えが気になって見続ける'
    elif hook_has_benefit:
        hook_type = 'メリット訴求型'
        hook_type_detail = '得られる結果を冒頭で見せて興味を引く'
    elif hook_has_authority:
        hook_type = '権威性型'
        hook_type_detail = '専門家の立場から語ることで信頼→視聴継続'
    elif re.search(r'変わった|痩せた|ビフォー|アフター|before|after', hook, re.I):
        hook_type = 'ビフォーアフター型'
        hook_type_detail = '変化の結果を先に見せて「どうやって？」を引き出す'
    elif re.search(r'方法|やり方|コツ|ポイント|簡単|秘密', hook):
        hook_type = 'How To 型'
        hook_type_detail = '具体的なノウハウの予告で「知りたい」を刺激'

    # フック強度スコア（10点満点）
    hook_score = 3  # ベース
    if hook_has_question: hook_score += 1
    if hook_has_number: hook_score += 2
    if hook_has_negative: hook_score += 2
    if hook_has_benefit: hook_score += 1
    if hook_has_authority: hook_score += 1
    if hook_has_you: hook_score += 1
    if hook_chars <= 25: hook_score += 1  # 短いフックは強い
    hook_score = min(10, hook_score)

    hook_analysis = {
        'text': hook,
        'type': hook_type,
        'typeDetail': hook_type_detail,
        'score': hook_score,
        'charCount': hook_chars,
        'elements': [],
    }
    if hook_has_question: hook_analysis['elements'].append('問いかけ')
    if hook_has_number: hook_analysis['elements'].append('数字')
    if hook_has_negative: hook_analysis['elements'].append('否定・警告')
    if hook_has_benefit: hook_analysis['elements'].append('即効性')
    if hook_has_authority: hook_analysis['elements'].append('権威性')
    if hook_has_you: hook_analysis['elements'].append('自分ごと化')

    # ========================================
    # 2. 台本構成の深掘り分析
    # ========================================
    # 台本を3分割して各パートの役割を分析
    third = max(1, len(lines) // 3)
    part_open = ' '.join(lines[:third])
    part_middle = ' '.join(lines[third:third*2])
    part_close = ' '.join(lines[third*2:])

    # 構成パターン判定
    structure_type = ''
    structure_detail = ''
    structure_flow = []

    has_problem = bool(re.search(r'悩み|困って|つらい|痛い|老けて|太って|たるん', script))
    has_solution = bool(re.search(r'方法|やり方|コツ|ポイント|ケア|マッサージ|ストレッチ|押して|回して|伸ばして', script))
    has_list = bool(re.search(r'[①②③④⑤]|\d+つ目|\d+個目|まず[はに]|次に|最後に|そして', script))
    has_ba = bool(re.search(r'ビフォー|アフター|変化|変わ|before|after', script, re.I))
    has_cta = bool(re.search(r'フォロー|保存|いいね|コメント|やってみて|試して|DM|プロフ|リンク', script))
    has_urgency = bool(re.search(r'今すぐ|今日から|毎日|続けて|習慣に', script))
    has_story = bool(re.search(r'私[はも]|実は.*だった|昔は|以前|ある日|きっかけ', script))
    has_demo = bool(re.search(r'こう[やし]|ここを|こうやって|押し[てな]|回し[てな]|やって[みく]', script))

    if has_ba:
        structure_type = 'ビフォーアフター型'
        structure_detail = '結果を先に見せて方法への期待を作る→具体的な方法解説で「自分もできそう」と思わせる'
        structure_flow = ['衝撃の変化を提示', '具体的な方法を解説', 'CTAで行動促進']
    elif has_list:
        structure_type = 'リスト・ランキング型'
        structure_detail = '「次は何？」という期待で最後まで見させる。保存率が高い構成'
        structure_flow = ['テーマ提示', '項目を順番に紹介', 'まとめ or CTA']
    elif has_story and has_solution:
        structure_type = 'ストーリー型'
        structure_detail = '共感→気づき→解決の流れで感情移入させる。シェア率が高い'
        structure_flow = ['自分の体験・悩み', '転機・気づき', '解決策・結果']
    elif has_problem and has_solution:
        structure_type = '問題提起→解決型'
        structure_detail = '「そうそう！」と共感させてから解決策を提示。信頼構築に強い'
        structure_flow = ['問題・悩みの提示', '原因の説明', '具体的な解決策', 'CTA']
    elif has_demo:
        structure_type = '実演・チュートリアル型'
        structure_detail = '「やり方を見せる」実践型。保存率が非常に高い'
        structure_flow = ['何をやるか宣言', '手順を実演', '結果を見せる']
    elif hook_has_negative and has_solution:
        structure_type = '常識否定→正解提示型'
        structure_detail = '「え、間違ってたの？」で注意を引き、正しい方法で価値提供'
        structure_flow = ['常識を否定', '間違いの理由', '正しい方法', 'CTA']
    else:
        structure_type = 'フック→解説→CTA型'
        structure_detail = '最もベーシックな構成。フックの強さが成否を分ける'
        structure_flow = ['フックで興味を引く', '本題を解説', 'CTA']

    structure_analysis = {
        'type': structure_type,
        'detail': structure_detail,
        'flow': structure_flow,
        'hasCTA': has_cta,
        'hasDemo': has_demo,
        'hasList': has_list,
        'hasStory': has_story,
        'hasProblem': has_problem,
        'hasSolution': has_solution,
    }

    # ========================================
    # 3. バズの土台分析（なぜ伸びたか）
    # ========================================
    viral_factors = []
    viral_score = 0

    # 保存されやすい要素
    save_triggers = []
    if has_list:
        save_triggers.append('リスト形式（後で見返したい）')
        viral_score += 15
    if has_demo:
        save_triggers.append('実演・やり方（真似したい）')
        viral_score += 15
    if re.search(r'簡単|すぐ|今日から|自宅で|お金.*かから|無料', script):
        save_triggers.append('手軽にできる（ハードルが低い）')
        viral_score += 10
    if has_solution:
        save_triggers.append('具体的な解決策がある')
        viral_score += 10

    # シェアされやすい要素
    share_triggers = []
    if re.search(r'知らない人|みんな|多くの人|実は.*[%％]', script):
        share_triggers.append('「みんなに教えたい」情報')
        viral_score += 10
    if hook_has_negative:
        share_triggers.append('「え、マジ？」驚き要素')
        viral_score += 10
    if has_ba:
        share_triggers.append('視覚的な変化（衝撃の結果）')
        viral_score += 15
    if has_story:
        share_triggers.append('共感できるストーリー')
        viral_score += 8

    # コメントを誘発する要素
    comment_triggers = []
    if hook_has_question:
        comment_triggers.append('質問で意見を求めている')
        viral_score += 8
    if re.search(r'あなたは[？?]|どっち|コメントで|教えて', script):
        comment_triggers.append('直接的なコメント誘導')
        viral_score += 10
    if re.search(r'人それぞれ|タイプ|合う合わない|個人差', script):
        comment_triggers.append('議論が生まれやすいテーマ')
        viral_score += 5

    # アルゴリズム的に有利な要素
    algo_factors = []
    if duration and 15 <= duration <= 30:
        algo_factors.append('15-30秒（完視聴されやすい尺）')
        viral_score += 10
    elif duration and 30 < duration <= 60:
        algo_factors.append('30-60秒（適度な情報量）')
        viral_score += 5
    if hook_score >= 7:
        algo_factors.append('フックが強い（離脱率が低い）')
        viral_score += 10
    if has_cta:
        algo_factors.append('CTAあり（エンゲージメント促進）')
        viral_score += 5

    viral_score = min(100, viral_score)

    # 総合的な「伸びた理由」を生成
    why_viral = []
    if save_triggers:
        why_viral.append(f"【保存される理由】{save_triggers[0]}")
    if share_triggers:
        why_viral.append(f"【シェアされる理由】{share_triggers[0]}")
    if hook_score >= 7:
        why_viral.append(f"【冒頭が強い】{hook_type} — {hook_type_detail}")
    if structure_analysis['type'] in ['リスト・ランキング型', '実演・チュートリアル型']:
        why_viral.append(f"【構成が優秀】{structure_detail}")
    if algo_factors:
        why_viral.append(f"【アルゴリズム的に有利】{algo_factors[0]}")

    viral_analysis = {
        'score': viral_score,
        'whyViral': why_viral,
        'saveTriggers': save_triggers,
        'shareTriggers': share_triggers,
        'commentTriggers': comment_triggers,
        'algoFactors': algo_factors,
    }

    # ========================================
    # 4. テーマ・ターゲット分析
    # ========================================
    themes = []
    if re.search(r'ダイエット|痩せ|体重|代謝', script): themes.append('ダイエット')
    if re.search(r'小顔|フェイス|たるみ|むくみ|ほうれい線', script): themes.append('フェイシャルケア')
    if re.search(r'整体|骨盤|姿勢|ゆがみ|巻き肩', script): themes.append('美容整体')
    if re.search(r'セルフケア|自宅|毎日|習慣|簡単', script): themes.append('セルフケア')
    if re.search(r'食事|食べ|栄養|水|白湯', script): themes.append('食事・栄養')
    if re.search(r'ストレッチ|マッサージ|運動|筋肉', script): themes.append('ストレッチ・運動')
    if re.search(r'肩こり|腰痛|頭痛|肩甲骨|反り腰', script): themes.append('体の不調改善')
    if re.search(r'睡眠|寝|不眠|疲れ|疲労|リラックス', script): themes.append('睡眠・疲労回復')
    theme = ' × '.join(themes) if themes else '美容・健康系'

    target = '35〜50代女性（推定）'
    if re.search(r'50代|50歳', script): target = '50代女性'
    elif re.search(r'40代|40歳|アラフォー', script): target = '40代女性'
    elif re.search(r'30代|30歳|アラサー', script): target = '30代女性'
    elif re.search(r'更年期|年齢', script): target = '40〜50代女性'
    elif re.search(r'産後|ママ|赤ちゃん|子育て', script): target = '産後ママ'

    # ========================================
    # 5. キーワード抽出
    # ========================================
    keywords = []
    kw_patterns = [
        ('ダイエット', r'ダイエット'), ('代謝', r'代謝'), ('小顔', r'小顔'),
        ('たるみ', r'たるみ'), ('むくみ', r'むくみ'), ('整体', r'整体'),
        ('骨盤', r'骨盤'), ('姿勢', r'姿勢'), ('セルフケア', r'セルフケア'),
        ('簡単', r'簡単'), ('毎日', r'毎日'), ('習慣', r'習慣'),
        ('食事', r'食事'), ('ストレッチ', r'ストレッチ'), ('マッサージ', r'マッサージ'),
        ('フェイスライン', r'フェイスライン'), ('ほうれい線', r'ほうれい線'),
        ('更年期', r'更年期'), ('自宅', r'自宅|おうち'),
        ('肩こり', r'肩こり|肩凝り'), ('腰痛', r'腰痛|腰が痛'),
        ('反り腰', r'反り腰'), ('巻き肩', r'巻き肩'),
        ('肩甲骨', r'肩甲骨'), ('O脚', r'O脚|オー脚'),
        ('二重あご', r'二重あご|二重顎'), ('首', r'首のシワ|首痩せ|ストレートネック'),
    ]
    for label, pattern in kw_patterns:
        if re.search(pattern, script):
            keywords.append(label)
    if not keywords:
        keywords = ['美容', '健康']

    # ========================================
    # 6. @seitai_shiga への提案
    # ========================================
    recommendations = []
    if hook_score >= 7:
        recommendations.append(f'このフック型（{hook_type}）は効果的。同じパターンで「{themes[0] if themes else "整体"}」テーマの台本を作ると良い')
    if save_triggers:
        recommendations.append(f'保存される要素（{save_triggers[0]}）を取り入れる。保存率はリーチ拡大の最重要指標')
    if structure_type == 'リスト・ランキング型':
        recommendations.append('リスト型は保存率が高い。「整体師が教える○○3選」のような企画に応用可能')
    if structure_type == '実演・チュートリアル型':
        recommendations.append('実演型は整体の強み。施術のビフォーアフターや、セルフケア手順を見せると効果大')
    if has_ba:
        recommendations.append('ビフォーアフターは視覚インパクトが強い。施術前後の比較動画を積極的に活用')
    if not has_cta:
        recommendations.append('CTAが弱い。「保存してやってみて」「フォローで毎日セルフケア」など明確なCTAを追加')
    if duration and duration > 60:
        recommendations.append('尺が長め。15-30秒に凝縮するとアルゴリズム的に有利')
    if not recommendations:
        recommendations.append('冒頭のフックを強化し、「自分ごと化」させる要素を入れるとリーチが伸びやすい')

    return {
        'hook': hook,
        'hookType': hook_type,
        'hookAnalysis': hook_analysis,
        'theme': theme,
        'target': target,
        'structure': structure_type,
        'structureAnalysis': structure_analysis,
        'viralAnalysis': viral_analysis,
        'keywords': keywords,
        'script': script,
        'scriptLength': total_chars,
        'lineCount': len(lines),
        'recommendations': recommendations,
    }


def check_reel_criteria(metadata, min_views=500000, min_likes=500, max_days=90):
    """リールが条件を満たしているかチェック"""
    views = metadata.get('view_count', 0) or 0
    likes = metadata.get('like_count', 0) or 0
    upload_date = metadata.get('upload_date', '')

    meets_views = views >= min_views
    meets_likes = likes >= min_likes

    # 日付チェック
    meets_recency = True
    if upload_date and len(upload_date) == 8:
        try:
            post_date = datetime.strptime(upload_date, '%Y%m%d')
            cutoff = datetime.now() - timedelta(days=max_days)
            meets_recency = post_date >= cutoff
        except ValueError:
            pass

    return {
        'meets_all': meets_views and meets_likes and meets_recency,
        'meets_views': meets_views,
        'meets_likes': meets_likes,
        'meets_recency': meets_recency,
        'views': views,
        'likes': likes,
        'upload_date': upload_date,
    }


@app.route('/api/analyze-reel', methods=['POST'])
def analyze_reel():
    """リールURLを受け取って全自動分析"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({'error': 'URLが必要です'}), 400

        # ステップ1: ダウンロード
        print(f"[1/3] ダウンロード中: {url}")
        audio_path, metadata = download_reel(url)
        print(f"[1/3] ダウンロード完了: {audio_path}")

        # ステップ2: 文字起こし
        print(f"[2/3] 文字起こし中...")
        script = transcribe_audio(audio_path)
        print(f"[2/3] 文字起こし完了: {len(script)}文字")

        # ステップ3: 分析
        print(f"[3/3] 分析中...")
        analysis = analyze_script(script, metadata)
        print(f"[3/3] 分析完了")

        # メタデータを追加
        analysis['account'] = metadata.get('uploader', '') or metadata.get('uploader_id', '')
        analysis['views'] = str(metadata.get('view_count', '')) if metadata.get('view_count') else ''
        analysis['likes'] = str(metadata.get('like_count', '')) if metadata.get('like_count') else ''
        analysis['duration'] = metadata.get('duration', 0)
        analysis['uploadDate'] = metadata.get('upload_date', '')
        analysis['url'] = url

        # 条件チェック
        analysis['criteria'] = check_reel_criteria(metadata)

        # 一時ファイル削除
        try:
            os.remove(audio_path)
        except Exception:
            pass

        return jsonify({'success': True, 'data': analysis})

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/check-reel', methods=['POST'])
def check_reel():
    """リールのメタデータだけ取得（高速・ダウンロードなし）"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({'error': 'URLが必要です'}), 400

        print(f"[CHECK] メタデータ取得: {url}")
        metadata = get_reel_metadata(url)
        criteria = check_reel_criteria(
            metadata,
            min_views=data.get('min_views', 500000),
            min_likes=data.get('min_likes', 500),
            max_days=data.get('max_days', 90),
        )

        return jsonify({
            'success': True,
            'data': {**metadata, 'criteria': criteria}
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch-check', methods=['POST'])
def batch_check():
    """複数URLのメタデータを一括取得"""
    try:
        data = request.get_json()
        urls = data.get('urls', [])
        min_views = data.get('min_views', 500000)
        min_likes = data.get('min_likes', 500)
        max_days = data.get('max_days', 90)

        results = []
        for i, url in enumerate(urls):
            url = url.strip()
            if not url:
                continue
            try:
                print(f"[BATCH {i+1}/{len(urls)}] {url}")
                metadata = get_reel_metadata(url)
                criteria = check_reel_criteria(metadata, min_views, min_likes, max_days)
                results.append({
                    'success': True,
                    **metadata,
                    'criteria': criteria,
                })
            except Exception as e:
                results.append({
                    'success': False,
                    'url': url,
                    'error': str(e),
                })

        # 条件を満たすものを先頭に、再生数順でソート
        results.sort(key=lambda r: (
            not r.get('criteria', {}).get('meets_all', False),
            -(r.get('view_count', 0) or 0)
        ))

        return jsonify({
            'success': True,
            'total': len(results),
            'matched': sum(1 for r in results if r.get('criteria', {}).get('meets_all')),
            'results': results,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch-analyze', methods=['POST'])
def batch_analyze():
    """複数URLを一括で全自動分析（ダウンロード+文字起こし+分析）"""
    try:
        data = request.get_json()
        urls = data.get('urls', [])

        results = []
        for i, url in enumerate(urls):
            url = url.strip()
            if not url:
                continue
            try:
                print(f"\n[BATCH-ANALYZE {i+1}/{len(urls)}] {url}")

                # ダウンロード
                print(f"  [1/3] ダウンロード中...")
                audio_path, metadata = download_reel(url)

                # 文字起こし
                print(f"  [2/3] 文字起こし中...")
                script = transcribe_audio(audio_path)

                # 分析
                print(f"  [3/3] 分析中...")
                analysis = analyze_script(script, metadata)

                analysis['account'] = metadata.get('uploader', '') or metadata.get('uploader_id', '')
                analysis['views'] = str(metadata.get('view_count', '')) if metadata.get('view_count') else ''
                analysis['likes'] = str(metadata.get('like_count', '')) if metadata.get('like_count') else ''
                analysis['duration'] = metadata.get('duration', 0)
                analysis['uploadDate'] = metadata.get('upload_date', '')
                analysis['url'] = url
                analysis['criteria'] = check_reel_criteria(metadata)

                # 一時ファイル削除
                try:
                    os.remove(audio_path)
                except Exception:
                    pass

                results.append({'success': True, 'data': analysis})
                print(f"  完了: {len(script)}文字")

            except Exception as e:
                traceback.print_exc()
                results.append({'success': False, 'url': url, 'error': str(e)})

        return jsonify({
            'success': True,
            'total': len(results),
            'analyzed': sum(1 for r in results if r.get('success')),
            'results': results,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


# ===== 携帯→PC URL共有プール =====
url_pool = []  # サーバーメモリに保持


@app.route('/api/pool/add', methods=['POST'])
def pool_add():
    """携帯からURLを追加"""
    data = request.get_json()
    url = data.get('url', '').strip()
    if not url:
        return jsonify({'error': 'URLが必要です'}), 400
    url_pool.append({
        'url': url,
        'added_at': datetime.now().isoformat(),
        'analyzed': False,
    })
    print(f"[POOL] URL追加: {url} (合計{len(url_pool)}件)")
    return jsonify({'success': True, 'count': len(url_pool)})


@app.route('/api/pool/list', methods=['GET'])
def pool_list():
    """プール内のURL一覧"""
    return jsonify({'success': True, 'urls': url_pool, 'count': len(url_pool)})


@app.route('/api/pool/clear', methods=['POST'])
def pool_clear():
    """プールをクリア"""
    url_pool.clear()
    return jsonify({'success': True})


@app.route('/mobile', methods=['GET'])
def mobile_page():
    """携帯用URL送信ページ"""
    return '''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<title>リール送信</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,sans-serif;background:#f2f6f5;min-height:100vh;padding:20px}
.card{background:#fff;border-radius:16px;padding:24px;margin-bottom:16px;box-shadow:0 2px 12px rgba(0,0,0,0.08)}
h1{font-size:1.1rem;font-weight:900;color:#0e4a3a;margin-bottom:4px}
.sub{font-size:0.72rem;color:#6a8a7a;margin-bottom:16px}
input[type=url]{width:100%;padding:14px;border:2px solid #c0d8cc;border-radius:10px;font-size:1rem;margin-bottom:10px}
input[type=url]:focus{outline:none;border-color:#1a8a6a}
.btn{width:100%;padding:16px;border:none;border-radius:12px;font-size:1rem;font-weight:900;cursor:pointer;letter-spacing:1px}
.btn-send{background:linear-gradient(135deg,#1a8a6a,#0e5a4a);color:#fff;margin-bottom:8px}
.btn-send:active{transform:scale(0.98)}
.btn-send:disabled{opacity:0.5}
.count{text-align:center;font-size:2rem;font-weight:900;color:#1a8a6a;margin:12px 0 4px}
.count-label{text-align:center;font-size:0.72rem;color:#6a8a7a}
.toast{position:fixed;top:20px;left:50%;transform:translateX(-50%);background:#1a8a6a;color:#fff;padding:12px 24px;border-radius:99px;font-size:0.82rem;font-weight:700;opacity:0;transition:opacity 0.3s;pointer-events:none;z-index:99}
.toast.show{opacity:1}
.history{margin-top:8px}
.history-item{font-size:0.68rem;color:#6a8a7a;padding:6px 0;border-bottom:1px solid #f0f4f2;word-break:break-all}
.how{font-size:0.72rem;color:#6a8a7a;line-height:1.7}
.how b{color:#0e4a3a}
</style>
</head>
<body>
<div class="toast" id="toast">送信しました！</div>

<div class="card">
  <h1>リールURL送信</h1>
  <div class="sub">Instagramで見つけたバズリールのURLをここに貼り付け</div>
  <input type="url" id="urlInput" placeholder="https://www.instagram.com/reel/..." autofocus>
  <button class="btn btn-send" id="sendBtn" onclick="sendUrl()">パソコンに送信</button>
  <div class="count" id="count">0</div>
  <div class="count-label">件送信済み</div>
  <div class="history" id="history"></div>
</div>

<div class="card">
  <h1>使い方</h1>
  <div class="how">
    <b>1.</b> Instagramアプリでリールを開く<br>
    <b>2.</b> 共有ボタン → 「リンクをコピー」<br>
    <b>3.</b> ここに貼り付けて「送信」<br>
    <b>4.</b> パソコンのリサーチページに自動で届きます
  </div>
</div>

<script>
let sentUrls = [];
async function sendUrl(){
  const input = document.getElementById('urlInput');
  const url = input.value.trim();
  if(!url) return;
  const btn = document.getElementById('sendBtn');
  btn.disabled = true;
  try {
    const res = await fetch('/api/pool/add', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url})
    });
    const data = await res.json();
    if(data.success){
      sentUrls.unshift(url);
      document.getElementById('count').textContent = sentUrls.length;
      input.value = '';
      showToast();
      renderHistory();
    }
  } catch(e) { alert('送信失敗: ' + e.message); }
  btn.disabled = false;
  input.focus();
}
function showToast(){
  const t = document.getElementById('toast');
  t.classList.add('show');
  setTimeout(()=>t.classList.remove('show'), 1500);
}
function renderHistory(){
  document.getElementById('history').innerHTML = sentUrls.map(u =>
    '<div class="history-item">' + u + '</div>'
  ).join('');
}
// Enterキーで送信
document.getElementById('urlInput').addEventListener('keydown', e => {
  if(e.key === 'Enter') sendUrl();
});
</script>
</body>
</html>'''


@app.route('/api/health', methods=['GET'])
def health():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = '不明'
    return jsonify({'status': 'ok', 'model': 'whisper-base', 'local_ip': local_ip})


if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("  SNSグロース部 リサーチ自動化サーバー")
    print("  http://localhost:5555")
    print("  ")
    print("  エンドポイント:")
    print("    POST /api/analyze-reel   - 単体URL全自動分析")
    print("    POST /api/check-reel     - メタデータ取得")
    print("    POST /api/batch-check    - 複数URL一括チェック")
    print("    POST /api/batch-analyze  - 複数URL一括全自動分析")
    print("    GET  /api/health         - サーバー状態")
    print("=" * 50 + "\n")
    app.run(host='0.0.0.0', port=5555, debug=False)
