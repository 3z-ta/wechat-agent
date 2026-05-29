"""Orchestrator: coordinates the daily article generation and publishing workflow."""

import datetime
from typing import List, Dict, Optional

from loguru import logger

from .config import AgentConfig
from .rag.engine import RAGEngine
from .generator.engine import ContentGenerator
from .diversity.engine import DiversityEngine
from .wechat.publisher import WeChatPublisher
from .storage.database import session_scope
from .storage.models import Article, ArticleStatus, PublishLog


class Pipeline:
    """Orchestrates the full daily pipeline."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.rag_engine = RAGEngine(config)
        self.generator = ContentGenerator(config)
        self.diversity = DiversityEngine(config)
        self.publisher = WeChatPublisher(config.wechat)

    def generate_daily_articles(self, force_ingest: bool = False) -> List[Dict]:
        logger.info("=" * 60)
        logger.info(f"Starting daily article generation: {datetime.date.today()}")
        logger.info("=" * 60)

        if self.rag_engine.retriever.count() == 0 or force_ingest:
            self.rag_engine.ingest_all(force=force_ingest)

        topics = self.rag_engine.get_topics()
        if not topics:
            topics = ["product", "guide", "trends", "tech", "cases"]
        self.diversity.register_topics(topics)
        self.diversity.load_published_history()

        day_plan = self.diversity.select_day_plan()
        if not day_plan:
            logger.error("Failed to create day plan.")
            return []

        logger.info(f"Day plan ({len(day_plan)} articles):")
        for i, item in enumerate(day_plan):
            logger.info(f"  [{i+1}] topic={item['topic']}, style={item['style']}, audience={item['audience']}")

        generated_articles = []
        anti_patterns = self.diversity.get_recent_anti_patterns()

        for i, plan_item in enumerate(day_plan):
            logger.info(f"--- Generating article {i+1}/{len(day_plan)} ---")
            chunks = self.rag_engine.retrieve(plan_item["topic"], top_k=5)
            if not chunks:
                query = f"{plan_item['topic']} {plan_item['style']} {plan_item['audience']}"
                chunks = self.rag_engine.retrieve(query, top_k=5)
            if not chunks:
                chunks = [{"content": f"Information about {plan_item['topic']}", "source": "fallback"}]

            for attempt in range(2):
                article_data = self.generator.generate_article(
                    topic=plan_item["topic"], chunks=chunks,
                    style=plan_item["style"], audience=plan_item["audience"],
                    anti_patterns=anti_patterns,
                )
                is_dup, sim = self.diversity.check_duplicate(article_data["content_markdown"])
                if is_dup:
                    logger.warning(f"Content similarity {sim:.2f} exceeds threshold. Retrying...")
                    anti_patterns += f"\n- [AVOID] {article_data['title']}"
                    continue
                break

            article_data["cover_image_url"] = None
            with session_scope() as session:
                article = Article(
                    title=article_data["title"], content=article_data["content_html"],
                    content_markdown=article_data["content_markdown"],
                    topic=article_data["topic"], style=article_data["style"],
                    audience=article_data["audience"], status=ArticleStatus.PENDING_REVIEW,
                )
                session.add(article)
                session.flush()
                article_data["id"] = article.id
            generated_articles.append(article_data)
            logger.info(f"Article saved: id={article_data['id']}, title='{article_data['title']}'")

        logger.info(f"Daily generation complete: {len(generated_articles)} articles")
        return generated_articles

    def publish_approved(self) -> Dict:
        with session_scope() as session:
            approved = session.query(Article).filter(
                Article.status == ArticleStatus.APPROVED,
                Article.published_at.is_(None),
            ).all()
            if not approved:
                logger.info("No approved articles to publish")
                return {"success": True, "article_count": 0, "message": "None to publish"}

            articles_data = [{"id": a.id, "title": a.title, "content_html": a.content, "topic": a.topic} for a in approved]
            result = self.publisher.batch_publish_articles(articles_data)

            log = PublishLog(article_count=len(approved), article_ids=[a.id for a in approved],
                             success=result["success"], wechat_publish_id=result.get("publish_id"),
                             error_message=result.get("error"))
            session.add(log)

            now = datetime.datetime.utcnow()
            for article in approved:
                if result["success"]:
                    article.status = ArticleStatus.PUBLISHED
                    article.published_at = now
                    article.wechat_publish_id = result.get("publish_id")
                    self.diversity.add_to_history(article.id, article.content_markdown)
                else:
                    article.status = ArticleStatus.FAILED
            return result

    def get_pending_articles(self) -> List[Dict]:
        with session_scope() as session:
            articles = session.query(Article).filter(
                Article.status == ArticleStatus.PENDING_REVIEW,
            ).order_by(Article.created_at.desc()).all()
            return [a.to_dict() for a in articles]

    def get_article(self, article_id: int) -> Optional[Dict]:
        with session_scope() as session:
            article = session.query(Article).filter_by(id=article_id).first()
            return article.to_dict() if article else None

    def approve_article(self, article_id: int) -> bool:
        with session_scope() as session:
            article = session.query(Article).filter_by(id=article_id).first()
            if article:
                article.status = ArticleStatus.APPROVED
                return True
            return False

    def reject_article(self, article_id: int) -> bool:
        with session_scope() as session:
            article = session.query(Article).filter_by(id=article_id).first()
            if article:
                article.status = ArticleStatus.REJECTED
                return True
            return False

    def get_publish_history(self, limit: int = 50) -> List[Dict]:
        with session_scope() as session:
            articles = session.query(Article).filter(
                Article.status.in_([ArticleStatus.PUBLISHED, ArticleStatus.FAILED]),
            ).order_by(Article.created_at.desc()).limit(limit).all()
            return [a.to_dict() for a in articles]

    def run(self):
        articles = self.generate_daily_articles()
        if self.config.wechat.auto_publish:
            with session_scope() as session:
                pending = session.query(Article).filter(
                    Article.status == ArticleStatus.PENDING_REVIEW,
                ).all()
                for article in pending:
                    article.status = ArticleStatus.APPROVED
            self.publish_approved()
        else:
            logger.info(f"Articles awaiting review at http://{self.config.dashboard.host}:{self.config.dashboard.port}")
