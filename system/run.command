#!/bin/bash
# AI CEO Command Center Runner
# ダブルクリックで実行できる

cd "$(dirname "$0")"

export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
export PYTHONIOENCODING=utf-8

python3 ceo.py
