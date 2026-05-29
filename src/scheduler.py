"""APScheduler-based scheduling for daily article generation."""

from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
from .config import AgentConfig
from .pipeline import Pipeline


class DailyScheduler:
    """Manages scheduled execution of the daily article pipeline."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.scheduler = BackgroundScheduler(
            timezone=config.schedule.timezone,
            job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600},
        )
        self.pipeline = Pipeline(config)

    def start(self):
        run_time = self.config.schedule.daily_run_time
        hour, minute = map(int, run_time.split(":"))
        self.scheduler.add_job(
            self._daily_job,
            trigger=CronTrigger(hour=hour, minute=minute),
            id="daily_article_generation",
            name="Generate daily articles",
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info(f"Scheduler started. Daily run at {run_time} ({self.config.schedule.timezone})")

    def _daily_job(self):
        logger.info(f"Scheduled job triggered at {datetime.now()}")
        try:
            self.pipeline.run()
        except Exception as e:
            logger.exception(f"Daily job failed: {e}")

    def run_now(self):
        self._daily_job()

    def stop(self):
        self.scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")

    def get_next_run_time(self):
        job = self.scheduler.get_job("daily_article_generation")
        return job.next_run_time if job else None

    def get_status(self) -> dict:
        next_run = self.get_next_run_time()
        return {"running": self.scheduler.running, "next_run": next_run.isoformat() if next_run else None,
                "timezone": self.config.schedule.timezone}


def start_scheduler(config: AgentConfig) -> DailyScheduler:
    scheduler = DailyScheduler(config)
    scheduler.start()
    return scheduler
