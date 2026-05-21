#!/bin/bash
# ============================================
# AI CEO Command Center - Full Version
# AILE SHIGA 全部門対応版
# ============================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
OUTPUT_DIR="$SCRIPT_DIR/outputs"
mkdir -p "$OUTPUT_DIR"

# Check API key
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "Error: ANTHROPIC_API_KEY not set"
    echo "Run: export ANTHROPIC_API_KEY=\"your-key\""
    exit 1
fi

# Parse arguments
MODE="morning"
CUSTOM_QUESTION=""

if [ "$1" = "--care" ]; then
    MODE="care"
elif [ "$1" = "--morning" ] || [ -z "$1" ]; then
    MODE="morning"
elif [ -n "$1" ]; then
    MODE="custom"
    CUSTOM_QUESTION="$1"
fi

TIMESTAMP=$(date "+%Y%m%d_%H%M%S")
REPORT_FILE="$OUTPUT_DIR/report_${MODE}_$TIMESTAMP.html"

# ============================================
# Department Definitions
# ============================================

# Morning briefing departments
MORNING_DEPTS=(
    "AI社長室|経営戦略とビジョン達成のためのアドバイスを提供してください。AILE SHIGAは滋賀・京都を拠点とする美容整体スタジオで、SNS事業と介護鍼灸事業も展開しています。"
    "AI財務部|財務管理、コスト最適化、収益分析のアドバイスを提供してください。美容整体、コンサルティング、介護鍼灸の3事業の財務を担当しています。"
    "AI_SNS部|Instagram(@seitai_shiga、約9万フォロワー)とLINE公式アカウントの運用戦略を提供してください。美容整体のコンテンツマーケティングが専門です。"
    "AI集客部|MEO対策、Google広告、Instagram広告などの集客戦略を提供してください。美容整体への新規顧客獲得が目標です。"
    "AI人事部|スタッフ採用、教育、チームビルディングのアドバイスを提供してください。現在約5名のスタッフがいます。"
    "AI介護鍼灸部|介護施設向け訪問鍼灸事業の戦略を提供してください。区分3（訪問鍼灸）で保険請求、年内15施設獲得が目標です。"
)

# Care-specific departments
CARE_DEPTS=(
    "営業戦略|介護施設への営業アプローチ、施設長・看護師へのプレゼン戦略を提供してください。田口さんが営業担当です。"
    "採用・組織|鍼灸師の採用戦略、教育プログラム、組織体制のアドバイスを提供してください。岸さんが担当です。"
    "技術・教育|施術品質の標準化、鍼灸師のスキルアップ、マニュアル作成を担当。岬さんがリードしています。"
    "財務・請求|区分3の保険請求、施設との契約、収益管理のアドバイスを提供してください。5,800円/20分が基本単価です。"
)

# ============================================
# API Call Function
# ============================================

call_api() {
    local dept_name="$1"
    local system_prompt="$2"
    local user_message="$3"
    
    local full_prompt="あなたは${dept_name}のAIアシスタントです。${system_prompt}"
    
    local response=$(curl -s "https://api.anthropic.com/v1/messages" \
        -H "Content-Type: application/json" \
        -H "x-api-key: $ANTHROPIC_API_KEY" \
        -H "anthropic-version: 2023-06-01" \
        -d "{
            \"model\": \"claude-sonnet-4-20250514\",
            \"max_tokens\": 1024,
            \"system\": \"$full_prompt\",
            \"messages\": [{\"role\": \"user\", \"content\": \"$user_message\"}]
        }")
    
    # Extract text using Python
    echo "$response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if 'content' in data and len(data['content']) > 0:
        print(data['content'][0].get('text', 'レスポンスなし'))
    elif 'error' in data:
        print('APIエラー: ' + str(data['error'].get('message', '不明')))
    else:
        print('コンテンツなし')
except Exception as e:
    print('パースエラー: ' + str(e))
"
}

# ============================================
# HTML Generation
# ============================================

generate_html_header() {
    local title="$1"
    local subtitle="$2"
    
    cat << EOF
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>$title</title>
    <style>
        * { box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Hiragino Sans', sans-serif;
            max-width: 1000px; 
            margin: 0 auto; 
            padding: 40px 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container {
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 { 
            color: #2c3e50; 
            border-bottom: 3px solid #667eea; 
            padding-bottom: 15px; 
            margin-top: 0;
            font-size: 1.8em;
        }
        .subtitle {
            color: #667eea;
            font-size: 1.1em;
            margin-bottom: 10px;
        }
        .timestamp { color: #7f8c8d; margin-bottom: 30px; }
        .department {
            background: #f8f9fa;
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            border-left: 5px solid #667eea;
        }
        .department h2 { 
            color: #667eea; 
            margin-top: 0;
            font-size: 1.3em;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .department h2::before {
            content: "🏢";
        }
        .department.sns h2::before { content: "📱"; }
        .department.finance h2::before { content: "💰"; }
        .department.hr h2::before { content: "👥"; }
        .department.marketing h2::before { content: "📣"; }
        .department.care h2::before { content: "🏥"; }
        .department.ceo h2::before { content: "👔"; }
        .content {
            background: white;
            padding: 20px;
            border-radius: 10px;
            line-height: 1.8;
            white-space: pre-wrap;
        }
        .success { 
            color: white; 
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            padding: 15px 25px;
            border-radius: 10px;
            font-weight: bold; 
            text-align: center;
            margin-top: 30px;
            font-size: 1.1em;
        }
        .custom-question {
            background: #e8f4f8;
            border-left: 5px solid #3498db;
            padding: 15px 20px;
            margin-bottom: 30px;
            border-radius: 0 10px 10px 0;
        }
        .custom-question strong {
            color: #2980b9;
        }
    </style>
</head>
<body>
    <div class="container">
        <p class="subtitle">$subtitle</p>
        <h1>$title</h1>
        <p class="timestamp">生成日時: $(date '+%Y年%m月%d日 %H:%M:%S')</p>
EOF
}

generate_html_footer() {
    cat << 'EOF'
        <div class="success">✅ レポート生成完了</div>
    </div>
</body>
</html>
EOF
}

# ============================================
# Main Logic
# ============================================

echo "========================================"
echo "AI CEO Command Center - AILE SHIGA"
echo "========================================"
echo ""

case $MODE in
    morning)
        echo "Mode: Morning Briefing (全部門)"
        generate_html_header "AI CEO 朝のブリーフィング" "AILE SHIGA 全部門レポート" > "$REPORT_FILE"
        
        for dept_info in "${MORNING_DEPTS[@]}"; do
            IFS='|' read -r dept_name system_prompt <<< "$dept_info"
            echo "Calling: $dept_name..."
            
            result=$(call_api "$dept_name" "$system_prompt" "今日の優先タスクを3つ挙げて、それぞれ簡潔に説明してください。")
            
            # Determine CSS class
            css_class="department"
            case "$dept_name" in
                *SNS*) css_class="department sns" ;;
                *財務*) css_class="department finance" ;;
                *人事*) css_class="department hr" ;;
                *集客*) css_class="department marketing" ;;
                *介護*|*鍼灸*) css_class="department care" ;;
                *社長*) css_class="department ceo" ;;
            esac
            
            cat >> "$REPORT_FILE" << DEPT
        <div class="$css_class">
            <h2>$dept_name</h2>
            <div class="content">$result</div>
        </div>
DEPT
        done
        ;;
        
    care)
        echo "Mode: Care Business Report (介護×鍼灸)"
        generate_html_header "介護×鍼灸事業 デイリーレポート" "AILE SHIGA 介護鍼灸事業部" > "$REPORT_FILE"
        
        for dept_info in "${CARE_DEPTS[@]}"; do
            IFS='|' read -r dept_name system_prompt <<< "$dept_info"
            echo "Calling: $dept_name..."
            
            result=$(call_api "$dept_name" "$system_prompt" "今日の優先アクションを3つ挙げて、具体的なステップを説明してください。年内15施設獲得、月間売上100万円×3人が目標です。")
            
            cat >> "$REPORT_FILE" << DEPT
        <div class="department care">
            <h2>$dept_name</h2>
            <div class="content">$result</div>
        </div>
DEPT
        done
        ;;
        
    custom)
        echo "Mode: Custom Question"
        echo "Question: $CUSTOM_QUESTION"
        generate_html_header "カスタム質問レポート" "AILE SHIGA AI回答" > "$REPORT_FILE"
        
        # Show the question
        cat >> "$REPORT_FILE" << QUESTION
        <div class="custom-question">
            <strong>📝 質問:</strong> $CUSTOM_QUESTION
        </div>
QUESTION
        
        for dept_info in "${MORNING_DEPTS[@]}"; do
            IFS='|' read -r dept_name system_prompt <<< "$dept_info"
            echo "Calling: $dept_name..."
            
            result=$(call_api "$dept_name" "$system_prompt" "$CUSTOM_QUESTION")
            
            # Determine CSS class
            css_class="department"
            case "$dept_name" in
                *SNS*) css_class="department sns" ;;
                *財務*) css_class="department finance" ;;
                *人事*) css_class="department hr" ;;
                *集客*) css_class="department marketing" ;;
                *介護*|*鍼灸*) css_class="department care" ;;
                *社長*) css_class="department ceo" ;;
            esac
            
            cat >> "$REPORT_FILE" << DEPT
        <div class="$css_class">
            <h2>$dept_name</h2>
            <div class="content">$result</div>
        </div>
DEPT
        done
        ;;
esac

generate_html_footer >> "$REPORT_FILE"

echo ""
echo "========================================"
echo "Report saved: $REPORT_FILE"
echo "========================================"

open "$REPORT_FILE"
