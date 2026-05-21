#!/usr/bin/env python3
"""Recruit pamphlet image generator using OpenAI DALL-E 3"""
import os, sys, base64, json, urllib.request, ssl
from pathlib import Path

# Load API key
API_KEY = ""
env_file = Path.home() / "Desktop" / "\u958b\u767a" / "beauty_reel_automation" / "config" / "api_keys.env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("OPENAI_API_KEY="):
            API_KEY = line.split("=", 1)[1].strip()

if not API_KEY:
    print("ERROR: OPENAI_API_KEY not found")
    sys.exit(1)

print(f"API Key loaded: {API_KEY[:12]}...{API_KEY[-4:]}")

OUTPUT_DIR = Path(__file__).parent / "images" / "recruit"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

IMAGES = [
    ("hero-treatment", "A professional Japanese acupuncturist in a clean blue polo shirt gently performing acupuncture treatment on an elderly patient sitting in a wheelchair in a bright, modern Japanese nursing home room. Warm natural lighting, caring atmosphere, professional medical setting. Photorealistic, high quality photography style."),
    ("team-meeting", "A team of young Japanese healthcare professionals in blue uniforms having a friendly team meeting in a bright modern office. They are smiling and engaged. Natural lighting, warm and positive atmosphere. Photorealistic professional photography."),
    ("sports-trainer", "A Japanese sports trainer providing sports massage treatment to a professional athlete on the sidelines of a sports field. The trainer wears a blue team jacket. Dynamic sports environment with stadium in background. Bright daylight. Photorealistic sports photography."),
    ("massage-elderly", "A kind young Japanese massage therapist performing therapeutic massage on a smiling elderly woman in a clean bright Japanese care facility. The therapist wears a clean white coat. Gentle caring atmosphere with warm lighting. Photorealistic healthcare photography."),
    ("training-session", "Young Japanese acupuncture students in blue uniforms practicing techniques during a training session in a bright modern classroom with an instructor demonstrating. Educational atmosphere. Photorealistic photography."),
    ("facility-visit", "A young Japanese acupuncturist arriving at a modern Japanese nursing care facility entrance carrying a treatment bag greeting facility staff with a warm smile. Clean modern building bright morning light. Photorealistic photography."),
]

ctx = ssl.create_default_context()

def generate_image(name, prompt):
    print(f"  Generating: {name}...")
    body = json.dumps({
        "model": "dall-e-3",
        "prompt": prompt,
        "n": 1,
        "size": "1024x1024",
        "quality": "standard",
        "response_format": "b64_json"
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations",
        data=body,
        headers={
            "Authorization": "Bearer " + API_KEY,
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=120, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            b64 = data["data"][0]["b64_json"]
            img_bytes = base64.b64decode(b64)
            out_path = OUTPUT_DIR / f"{name}.png"
            out_path.write_bytes(img_bytes)
            print(f"  OK: {name}.png ({len(img_bytes)//1024}KB)")
            return True
    except Exception as e:
        print(f"  FAIL: {name}: {e}")
        return False

print(f"\nGenerating {len(IMAGES)} images...\n")
success = 0
for name, prompt in IMAGES:
    if generate_image(name, prompt):
        success += 1

print(f"\nDone: {success}/{len(IMAGES)} images generated")
for f in sorted(OUTPUT_DIR.glob("*.png")):
    print(f"  {f.name} ({f.stat().st_size//1024}KB)")
