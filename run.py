"""WeChat Agent - Entry Point

Usage:
    python run.py              # Start scheduler + dashboard
    python run.py ingest       # Ingest knowledge base documents
    python run.py generate     # Run one-off article generation
    python run.py publish      # Publish approved articles
    python run.py dashboard    # Start dashboard only
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger

logger.remove()
logger.add(sys.stderr, format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>", level="INFO")

from src.config import load_config, get_config
from src.storage.database import initialize


def setup():
    config = load_config()
    logger.add(
        Path(config.app.log_dir) / "wechat_agent.log",
        rotation="10 MB", retention="30 days", level=config.app.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
    )
    initialize(str(Path(config.app.data_dir) / "articles.db"))
    logger.info(f"WeChat Agent starting (dry_run={config.wechat.dry_run})")
    return config


def cmd_ingest():
    config = setup()
    from src.rag.engine import RAGEngine
    engine = RAGEngine(config)
    engine.ingest_all()
    logger.info("Ingestion complete.")


def cmd_generate():
    config = setup()
    from src.pipeline import Pipeline
    pipeline = Pipeline(config)
    articles = pipeline.generate_daily_articles()
    for a in articles:
        logger.info(f"Generated: [{a['topic']}] {a['title']} ({a['style']}/{a['audience']})")


def cmd_publish():
    config = setup()
    from src.pipeline import Pipeline
    pipeline = Pipeline(config)
    pipeline.publish_approved()


def cmd_dashboard():
    import subprocess
    dashboard_path = Path(__file__).parent / "src" / "web" / "app.py"
    subprocess.run(["streamlit", "run", str(dashboard_path)])


def cmd_start():
    config = setup()
    from src.scheduler import start_scheduler
    start_scheduler(config)
    if config.dashboard.enabled:
        import subprocess
        import threading
        dashboard_path = Path(__file__).parent / "src" / "web" / "app.py"

        def run_dashboard():
            subprocess.run([
                "streamlit", "run", str(dashboard_path),
                "--server.address", config.dashboard.host,
                "--server.port", str(config.dashboard.port),
            ])

        t = threading.Thread(target=run_dashboard, daemon=True)
        t.start()
        logger.info(f"Dashboard starting at http://{config.dashboard.host}:{config.dashboard.port}")
    logger.info("Agent is running. Press Ctrl+C to stop.")
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Agent stopped by user.")


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "start"
    commands = {"start": cmd_start, "ingest": cmd_ingest, "generate": cmd_generate,
                "publish": cmd_publish, "dashboard": cmd_dashboard}
    if command not in commands:
        print(f"Unknown command: {command}")
        print(f"Available commands: {', '.join(commands.keys())}")
        sys.exit(1)
    commands[command]()


if __name__ == "__main__":
    main()
