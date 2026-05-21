#!/usr/bin/env python3
"""
AI動画制作部 - 動画文字起こし & 無音検出ツール
使い方: python3 transcribe.py <動画ファイルパス>

出力:
  - whisper_transcript.json (文字起こし結果)
  - silence_regions.json (無音区間検出結果)
"""

import sys
import os
import json
import subprocess
import re

def detect_silence(video_path, noise_db=-30, min_duration=0.3):
    """ffmpegで無音区間を検出"""
    cmd = [
        'ffmpeg', '-i', video_path,
        '-af', f'silencedetect=noise={noise_db}dB:d={min_duration}',
        '-f', 'null', '-'
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stderr

    regions = []
    starts = re.findall(r'silence_start: ([\d.]+)', output)
    ends_dur = re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', output)

    for i, (end, dur) in enumerate(ends_dur):
        start = float(starts[i]) if i < len(starts) else float(end) - float(dur)
        regions.append({
            'start': round(start, 3),
            'end': round(float(end), 3),
            'duration': round(float(dur), 3)
        })

    return regions

def transcribe_video(video_path, model_name='medium'):
    """Whisperで文字起こし"""
    import whisper
    model = whisper.load_model(model_name)
    result = model.transcribe(video_path, language='ja', word_timestamps=True, verbose=False)

    segments = []
    for seg in result['segments']:
        segments.append({
            'id': seg['id'],
            'start': round(seg['start'], 3),
            'end': round(seg['end'], 3),
            'text': seg['text'].strip(),
            'words': [
                {'word': w['word'], 'start': round(w['start'], 3), 'end': round(w['end'], 3)}
                for w in seg.get('words', [])
            ]
        })

    return {
        'segments': segments,
        'text': result['text'],
        'language': result.get('language', 'ja')
    }

def main():
    if len(sys.argv) < 2:
        print('使い方: python3 transcribe.py <動画ファイルパス>')
        sys.exit(1)

    video_path = sys.argv[1]
    if not os.path.exists(video_path):
        print(f'エラー: ファイルが見つかりません: {video_path}')
        sys.exit(1)

    output_dir = os.path.dirname(os.path.abspath(__file__))

    # 1. 無音検出
    print('=== ffmpeg 無音区間検出中... ===')
    silence = detect_silence(video_path)
    silence_path = os.path.join(output_dir, 'silence_regions.json')
    with open(silence_path, 'w', encoding='utf-8') as f:
        json.dump(silence, f, ensure_ascii=False, indent=2)
    total_silence = sum(r['duration'] for r in silence)
    print(f'無音区間: {len(silence)}箇所 / 合計 {total_silence:.1f}秒')
    print(f'保存: {silence_path}')

    # 2. Whisper文字起こし
    print('\n=== Whisper 文字起こし中 (medium model)... ===')
    transcript = transcribe_video(video_path)
    transcript_path = os.path.join(output_dir, 'whisper_transcript.json')
    with open(transcript_path, 'w', encoding='utf-8') as f:
        json.dump(transcript, f, ensure_ascii=False, indent=2)
    print(f'セグメント: {len(transcript["segments"])}件')
    for seg in transcript['segments']:
        print(f'  [{seg["start"]:.3f} → {seg["end"]:.3f}] {seg["text"]}')
    print(f'保存: {transcript_path}')

    print('\n=== 完了！ダッシュボードで動画をドロップしてください ===')

if __name__ == '__main__':
    main()
