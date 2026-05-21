#!/bin/bash
cd "$(dirname "$0")"
echo "=========================================="
echo "  SNSグロース部 リサーチ自動化サーバー"
echo "  起動中..."
echo "=========================================="
echo ""
python3 reel-research-server.py
