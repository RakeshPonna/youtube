#!/bin/bash
# Zeal_into_myworld — YouTube Automation System Startup Script
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║      📺  Zeal_into_myworld — YouTube Automation System       ║"
echo "║          Powered by OpenRouter & Python Automation           ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Activate virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
    echo "✅ Virtual environment activated"
else
    echo "❌ No .venv found. Run: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Check .env
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Copying from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env and add your API keys, then restart."
fi

# Check FFmpeg
if command -v ffmpeg &>/dev/null; then
    echo "✅ FFmpeg: installed"
else
    echo "⚠️  FFmpeg not found. Install with: brew install ffmpeg"
    echo "   (Video rendering will create placeholder files)"
fi

echo ""
echo "Starting services..."
echo "  📊 Dashboard: http://localhost:3000"
echo "  🔌 API:       http://localhost:8000"
echo "  📚 API Docs:  http://localhost:8000/docs"
echo ""

# Run Python orchestrator + API server
exec python3 run.py "$@"
