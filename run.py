"""
Zeal_into_myworld — YouTube Automation System
Single entry point: starts orchestrator + dashboard simultaneously

Usage:
  python run.py              # Start full system (orchestrator + dashboard)
  python run.py --run-now    # Run pipeline immediately (for testing)
  python run.py --api-only   # Start only the API server
"""
import argparse
import asyncio
import logging
import os
import subprocess
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Set up rich logging
try:
    import rich.logging
    class SafeRichHandler(rich.logging.RichHandler):
        def emit(self, record):
            try:
                super().emit(record)
            except (ImportError, AttributeError, TypeError, NameError) as e:
                # Handle Python interpreter shutdown issues gracefully
                try:
                    msg = self.format(record)
                    sys.__stderr__.write(f"{msg}\n")
                    sys.__stderr__.flush()
                except Exception:
                    pass

    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        datefmt="%H:%M:%S",
        handlers=[SafeRichHandler(rich_tracebacks=True)]
    )
except ImportError:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    )

logger = logging.getLogger("run")

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


def print_banner():
    """Print startup banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║      📺  Zeal_into_myworld — YouTube Automation System       ║
║          Powered by OpenRouter & Python Automation           ║
║                                                              ║
║  🤖 AI Research   → 📝 Scripts  → 🎙️ Voiceover              ║
║  🖼️  Visuals       → 🎬 Render   → 📤 YouTube Publish        ║
╚══════════════════════════════════════════════════════════════╝
"""
    print(banner)


async def start_api_server():
    """Start the FastAPI backend server."""
    import uvicorn
    config = uvicorn.Config(
        "dashboard.backend.main:app",
        host="0.0.0.0",
        port=int(os.getenv("DASHBOARD_PORT", 8000)),
        log_level="info",
        reload=False,
    )
    server = uvicorn.Server(config)
    logger.info(f"🌐 API server starting at http://localhost:{os.getenv('DASHBOARD_PORT', 8000)}")
    await server.serve()


async def start_orchestrator_task(run_now: bool = False):
    """Start the orchestrator agent."""
    from agents.orchestrator import start_orchestrator
    logger.info("🤖 Starting orchestrator agent...")
    await start_orchestrator(manual_trigger=run_now)


def start_frontend():
    """Start the Next.js frontend in a subprocess."""
    frontend_dir = Path(__file__).parent / "dashboard" / "frontend"
    if not frontend_dir.exists():
        logger.warning("Frontend directory not found — skipping frontend start")
        return None

    env = {**os.environ, "PORT": str(os.getenv("FRONTEND_PORT", 3000))}
    proc = subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=str(frontend_dir),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    logger.info(f"🖥️  Dashboard starting at http://localhost:{os.getenv('FRONTEND_PORT', 3000)}")
    return proc


async def main(run_now: bool = False, api_only: bool = False):
    """Main entry point."""
    print_banner()

    # Verify environment
    _check_environment()

    # Start frontend in background subprocess
    frontend_proc = None
    if not api_only:
        frontend_proc = start_frontend()

    logger.info("=" * 60)
    logger.info("📊 Dashboard: http://localhost:3000")
    logger.info("🔌 API:       http://localhost:8000")
    logger.info("📚 API Docs:  http://localhost:8000/docs")
    logger.info("=" * 60)

    if run_now:
        logger.info("⚡ MANUAL TRIGGER: Running pipeline immediately...")

    try:
        # Run orchestrator and API server concurrently
        await asyncio.gather(
            start_orchestrator_task(run_now=run_now),
            start_api_server(),
        )
    finally:
        if frontend_proc:
            frontend_proc.terminate()


def _check_environment():
    """Check required environment variables and dependencies."""
    warnings = []

    if not os.getenv("OPENROUTER_API_KEY"):
        warnings.append("⚠️  OPENROUTER_API_KEY not set — System features will fail")

    mode = os.getenv("YOUTUBE_MODE", "MOCK")
    logger.info(f"📺 YouTube Mode: {mode}")
    if mode == "MOCK":
        logger.info("   (Using mock YouTube API — set YOUTUBE_MODE=REAL for live uploads)")

    # Check FFmpeg
    try:
        import subprocess
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        logger.info("✅ FFmpeg: installed")
    except (FileNotFoundError, subprocess.CalledProcessError):
        warnings.append("⚠️  FFmpeg not installed — video rendering disabled (brew install ffmpeg)")

    for warning in warnings:
        logger.warning(warning)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Zeal_into_myworld YouTube Automation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                    # Full system: orchestrator + dashboard
  python run.py --run-now          # Run today's pipeline immediately
  python run.py --api-only         # Only start the API (no frontend)
        """
    )
    parser.add_argument("--run-now", action="store_true", help="Trigger pipeline immediately")
    parser.add_argument("--api-only", action="store_true", help="Start API server only")
    args = parser.parse_args()

    try:
        asyncio.run(main(run_now=args.run_now, api_only=args.api_only))
    except KeyboardInterrupt:
        logger.info("\n🛑 Shutdown requested — stopping all services...")
        sys.exit(0)
