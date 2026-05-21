#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI CEO Command Center - CURL Version
Uses system curl to completely bypass Python encoding issues
"""
import os
import json
import subprocess
import re
from datetime import datetime
from pathlib import Path

MODEL = "claude-sonnet-4-20250514"

DEPARTMENTS = {
    "sns": "SNS and Social Media",
    "operations": "Business Operations", 
    "marketing": "Marketing and Ads"
}

def get_api_key():
    """Get API key from environment or .zshrc"""
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        zshrc = Path.home() / ".zshrc"
        if zshrc.exists():
            content = zshrc.read_text(encoding='utf-8', errors='ignore')
            for line in content.split("\n"):
                if "ANTHROPIC_API_KEY" in line and "export" in line:
                    if "=" in line:
                        key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
    return key

def clean_text(text):
    """Remove all non-ASCII characters"""
    if not text:
        return "No response"
    # Keep only printable ASCII
    cleaned = re.sub(r'[^\x20-\x7E\n]', '?', str(text))
    return cleaned

def call_api_curl(dept_key, dept_name):
    """Call Claude API using system curl"""
    api_key = get_api_key()
    
    if not api_key:
        return dept_key, dept_name, None, "API key not found"
    
    prompt = f"You are the {dept_name} AI assistant for AILE SHIGA beauty chiropractic. List 3 priority tasks for today with brief explanations. IMPORTANT: Use ONLY letters A to Z, numbers 0 to 9, spaces, periods, and commas. NO special characters, NO Japanese, NO emoji, NO dashes."
    
    # Build JSON payload
    payload = {
        "model": MODEL,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}]
    }
    
    # Use curl command
    cmd = [
        "curl", "-s",
        "https://api.anthropic.com/v1/messages",
        "-H", "Content-Type: application/json",
        "-H", f"x-api-key: {api_key}",
        "-H", "anthropic-version: 2023-06-01",
        "-d", json.dumps(payload)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=60)
        
        # Get output as bytes and decode safely
        output_bytes = result.stdout
        output_text = output_bytes.decode('utf-8', errors='replace')
        
        # Parse JSON
        try:
            data = json.loads(output_text)
        except json.JSONDecodeError:
            return dept_key, dept_name, None, "Failed to parse API response"
        
        # Check for error
        if "error" in data:
            error_msg = clean_text(data.get("error", {}).get("message", "Unknown error"))
            return dept_key, dept_name, None, error_msg
        
        # Get content
        if "content" in data and len(data["content"]) > 0:
            text = data["content"][0].get("text", "")
            safe_text = clean_text(text)
            return dept_key, dept_name, safe_text, None
        else:
            return dept_key, dept_name, None, "No content in response"
            
    except subprocess.TimeoutExpired:
        return dept_key, dept_name, None, "Request timed out"
    except Exception as e:
        return dept_key, dept_name, None, clean_text(str(e))

def create_html(results):
    """Create HTML report"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>AI CEO Report</title>
    <style>
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, sans-serif;
            max-width: 900px; 
            margin: 0 auto; 
            padding: 40px 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        .container {{
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        h1 {{ 
            color: #2c3e50; 
            border-bottom: 3px solid #667eea; 
            padding-bottom: 15px;
            margin-top: 0;
        }}
        .timestamp {{ color: #7f8c8d; margin-bottom: 30px; }}
        .department {{
            background: #f8f9fa;
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            border-left: 5px solid #667eea;
        }}
        .department h2 {{ 
            color: #667eea; 
            margin-top: 0;
        }}
        .content {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            white-space: pre-wrap;
            line-height: 1.8;
        }}
        .error {{ 
            color: #e74c3c; 
            background: #fdf2f2;
            padding: 15px;
            border-radius: 8px;
        }}
        .success {{ 
            color: white; 
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            padding: 15px 25px;
            border-radius: 10px;
            font-weight: bold; 
            text-align: center;
            margin-top: 30px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>AI CEO Command Center Report</h1>
        <p class="timestamp">Generated: {timestamp}</p>
'''
    
    for dept_key, dept_name, result, error in results:
        html += f'<div class="department"><h2>{dept_name}</h2><div class="content">'
        if error:
            html += f'<div class="error">ERROR: {error}</div>'
        elif result:
            html += result
        else:
            html += 'No response received'
        html += '</div></div>\n'
    
    html += '''
        <div class="success">Report Generated Successfully!</div>
    </div>
</body>
</html>'''
    return html, file_timestamp

def main():
    """Main function"""
    base_path = Path(__file__).parent
    output_dir = base_path / "outputs"
    output_dir.mkdir(exist_ok=True)
    
    # Call each department sequentially (to avoid any threading issues)
    results = []
    for dept_key, dept_name in DEPARTMENTS.items():
        result = call_api_curl(dept_key, dept_name)
        results.append(result)
    
    # Create HTML
    html, file_timestamp = create_html(results)
    
    # Save file as bytes to avoid encoding issues
    output_file = output_dir / f"report_{file_timestamp}.html"
    output_file.write_bytes(html.encode('utf-8'))
    
    # Open in browser
    subprocess.run(["open", str(output_file)], capture_output=True)

if __name__ == "__main__":
    main()
