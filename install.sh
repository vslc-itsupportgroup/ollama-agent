#!/bin/bash
set -e

echo "🤖 Installing ollama-agent..."

# Install Python deps
pip install ollama rich

# Download agent
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/ollama-agent/main/agent.py \
  -o /usr/local/bin/ollama-agent

chmod +x /usr/local/bin/ollama-agent

echo "✅ Done! Run: ollama-agent"