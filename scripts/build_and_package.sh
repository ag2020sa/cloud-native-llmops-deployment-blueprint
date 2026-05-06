#!/usr/bin/env bash
set -euo pipefail
mkdir -p dist
zip -r dist/cloud-native-llmops-deployment-blueprint.zip . \
  -x '*.git*' '.venv/*' '__pycache__/*' '*.pyc' 'dist/*'
