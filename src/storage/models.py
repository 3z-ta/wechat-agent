from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, Boolean,
    create_engine, Enum, JSON,
)
from sqlalchemy.orm import DeclarativeBase
from loguru import logger


class Base(DeclarativeBase):
    pass


class ArticleStatus(str, PyEnum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    content_markdown = Column(Text, nullable=False)
    topic = Column(String(200), nullable=False)
    style = Column(String(50), nullable=False)
    audience = Column(String(50), nullable=False)
    content_hash = Column(String(256), nullable=True)
    cover_image_url = Column(String(1000), nullable=True)
    status = Column(Enum(ArticleStatus), default=ArticleStatus.DRAFT)
    wechat_draft_id = Column(String(200), nullable=True)
    wechat_publish_id = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    published_at = Column(DateTime, nullable=True)
    regenerated_from_id = Column(Integer, nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "content_markdown": self.content_markdown,
            "topic": self.topic,
            "style": self.style,
            "audience": self.audience,
            "content_hash": self.content_hash,
            "cover_image_url": self.cover_image_url,
            "status": self.status.value if self.status else None,
            "wechat_draft_id": self.wechat_draft_id,
            "wechat_publish_id": self.wechat_publish_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "published_at": self.published_at.isoformat() if self.published_at else None,
        }


class TopicRotation(Base):
    __tablename__ = "topic_rotation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_name = Column(String(200), unique=True, nullable=False)
    last_used_date = Column(DateTime, nullable=True)
    use_count = Column(Integer, default=0)
    cooldown_days = Column(Integer, default=7)
    active = Column(Boolean, default=True)


class StyleRotation(Base):
    __tablename__ = "style_rotation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    style_name = Column(String(50), unique=True, nullable=False)
    last_used_date = Column(DateTime, nullable=True)
    use_count = Column(Integer, default=0)


class AudienceRotation(Base):
    __tablename__ = "audience_rotation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    audience_name = Column(String(50), unique=True, nullable=False)
    last_used_date = Column(DateTime, nullable=True)
    use_count = Column(Integer, default=0)


class PublishLog(Base):
    __tablename__ = "publish_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    article_count = Column(Integer, default=0)
    article_ids = Column(JSON, nullable=True)
    success = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)
    wechat_publish_id = Column(String(200), nullable=True)


class ConfigKV(Base):
    __tablename__ = "config_kv"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(200), unique=True, nullable=False)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow)


def init_db(db_path: str = "data/articles.db") -> "sqlalchemy.engine.Engine":
    import os
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Base.metadata.create_all(engine)
    logger.info(f"Database initialized at {db_path}")
    return engine
