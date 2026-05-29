"""Diversity Engine: topic rotation, style selection, and daily combination matrix."""

import random
from datetime import datetime, timedelta
from typing import List, Dict

from sqlalchemy import func
from loguru import logger

from ..config import AgentConfig
from ..storage.database import session_scope
from ..storage.models import TopicRotation, StyleRotation, AudienceRotation, Article, ArticleStatus
from .deduplicator import ContentDeduplicator


class DiversityEngine:
    """Ensures content diversity across daily article generation."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.articles_per_day = config.diversity.articles_per_day
        self.topic_cooldown_days = config.diversity.topic_cooldown_days
        self.styles = config.diversity.styles
        self.audiences = config.diversity.audiences
        self.deduplicator = ContentDeduplicator(
            num_perm=config.diversity.dedup.minhash_permutations,
            threshold=config.diversity.dedup.similarity_threshold,
        )
        self._init_rotation_tables()

    def _init_rotation_tables(self):
        with session_scope() as session:
            for style in self.styles:
                if not session.query(StyleRotation).filter_by(style_name=style).first():
                    session.add(StyleRotation(style_name=style))
            for audience in self.audiences:
                if not session.query(AudienceRotation).filter_by(audience_name=audience).first():
                    session.add(AudienceRotation(audience_name=audience))

    def register_topics(self, topic_names: List[str]):
        with session_scope() as session:
            for topic in topic_names:
                if not session.query(TopicRotation).filter_by(topic_name=topic).first():
                    session.add(TopicRotation(topic_name=topic, cooldown_days=self.topic_cooldown_days))

    def select_day_plan(self) -> List[Dict]:
        with session_scope() as session:
            available_topics = self._get_available_topics(session)
            available_styles = self._get_available_rotations(session, StyleRotation)
            available_audiences = self._get_available_rotations(session, AudienceRotation)

            if not available_topics:
                logger.warning("No topics available. Register topics from knowledge base first.")
                return []

            plan = []
            used_topics: list = []
            used_styles: list = []
            used_audiences: list = []

            for i in range(self.articles_per_day):
                topics_pool = [t for t in available_topics if t.topic_name not in used_topics]
                styles_pool = [s for s in available_styles if s.style_name not in used_styles]
                audiences_pool = [a for a in available_audiences if a.audience_name not in used_audiences]

                if not topics_pool:
                    topics_pool = available_topics
                if not styles_pool:
                    styles_pool = available_styles
                if not audiences_pool:
                    audiences_pool = available_audiences

                topic = self._weighted_choice(topics_pool)
                style = self._weighted_choice(styles_pool)
                audience = self._weighted_choice(audiences_pool)

                plan.append({
                    "topic": topic.topic_name,
                    "style": style.style_name,
                    "audience": audience.audience_name,
                })
                used_topics.append(plan[-1]["topic"])
                used_styles.append(plan[-1]["style"])
                used_audiences.append(plan[-1]["audience"])

                now = datetime.utcnow()
                topic.last_used_date = now
                topic.use_count += 1
                style.last_used_date = now
                style.use_count += 1
                audience.last_used_date = now
                audience.use_count += 1

            return plan

    def _get_available_topics(self, session) -> list:
        cutoff = datetime.utcnow() - timedelta(days=self.topic_cooldown_days)
        topics = session.query(TopicRotation).filter(TopicRotation.active == True).order_by(TopicRotation.use_count).all()
        available = [t for t in topics if t.last_used_date is None or t.last_used_date < cutoff]
        return available if available else topics

    def _get_available_rotations(self, session, model) -> list:
        return session.query(model).order_by(
            func.coalesce(model.last_used_date, datetime(2000, 1, 1))
        ).all()

    @staticmethod
    def _weighted_choice(items: list):
        if len(items) == 1:
            return items[0]
        counts = [item.use_count for item in items]
        max_count = max(counts) if counts else 1
        weights = [(max_count - c + 1) for c in counts]
        total = sum(weights)
        weights = [w / total for w in weights]
        return random.choices(items, weights=weights, k=1)[0]

    def check_duplicate(self, content: str) -> tuple:
        if not self.config.diversity.dedup.enabled:
            return False, 0.0
        is_dup, similar_ids, max_sim = self.deduplicator.check_similarity(content)
        return is_dup, max_sim

    def add_to_history(self, article_id: int, content: str) -> str:
        return self.deduplicator.add(content, article_id)

    def load_published_history(self):
        with session_scope() as session:
            lookback = datetime.utcnow() - timedelta(days=self.config.diversity.dedup.lookback_days)
            articles = session.query(Article).filter(
                Article.status == ArticleStatus.PUBLISHED,
                Article.published_at >= lookback,
            ).all()
            for article in articles:
                self.deduplicator.add(article.content_markdown, article.id)
            logger.info(f"Loaded {len(articles)} published articles into dedup index")

    def get_recent_anti_patterns(self, limit: int = 5) -> str:
        with session_scope() as session:
            recent = session.query(Article).filter(
                Article.status == ArticleStatus.PUBLISHED,
            ).order_by(Article.published_at.desc()).limit(limit).all()
            if not recent:
                return "无"
            patterns = [f"- [{a.topic}] {a.title} ({a.style}/{a.audience})" for a in recent]
            return "\n".join(patterns)
