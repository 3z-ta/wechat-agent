"""Streamlit review dashboard for the WeChat Agent."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd
from datetime import datetime

from src.config import load_config
from src.storage.database import initialize, session_scope
from src.storage.models import Article, ArticleStatus, PublishLog, TopicRotation
from src.pipeline import Pipeline
from src.diversity.prompts import get_style_label, get_audience_label

st.set_page_config(page_title="WeChat Agent", page_icon=":memo:", layout="wide", initial_sidebar_state="expanded")


@st.cache_resource
def init_app():
    config = load_config()
    initialize(str(Path(config.app.data_dir) / "articles.db"))
    return config, Pipeline(config)


config, pipeline = init_app()

st.title("WeChat Agent - Review Dashboard")
st.caption(f"Mode: {'Dry-Run' if config.wechat.dry_run else 'Production'} | "
           f"Auto-publish: {'ON' if config.wechat.auto_publish else 'OFF'} | "
           f"Articles/day: {config.diversity.articles_per_day}")

with st.sidebar:
    st.header("Navigation")
    page = st.radio("", [":clipboard: Pending Review", ":rocket: Publish Queue",
                          ":bar_chart: History", ":books: Knowledge Base", ":gear: Settings"],
                     label_visibility="collapsed")

    st.divider()
    st.header("Quick Actions")
    if st.button(":zap: Generate Today's Articles", use_container_width=True):
        with st.spinner("Generating..."):
            try:
                articles = pipeline.generate_daily_articles()
                st.success(f"Generated {len(articles)} articles!")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

    if st.button(":rocket: Publish Approved", use_container_width=True, type="primary"):
        with st.spinner("Publishing..."):
            try:
                result = pipeline.publish_approved()
                if result.get("success"):
                    st.success(f"Published {result.get('article_count', 0)} articles!")
                else:
                    st.error(f"Failed: {result.get('error', 'unknown')}")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

    st.divider()
    st.caption(f"Scheduled: daily at {config.schedule.daily_run_time}")


if "Pending Review" in page:
    st.header("Pending Review")
    pending = pipeline.get_pending_articles()
    if not pending:
        st.info("No articles pending review. Click 'Generate Today's Articles' to start.")
    else:
        for i, article in enumerate(pending):
            with st.expander(f"#{article['id']} [{article['topic']}] {article['title']} | "
                             f"{get_style_label(article['style'])} | {get_audience_label(article['audience'])}",
                             expanded=(i == 0)):
                c1, c2, c3 = st.columns([3, 1, 1])
                with c1:
                    st.caption(f"Topic: {article['topic']} | Style: {get_style_label(article['style'])} | "
                               f"Audience: {get_audience_label(article['audience'])}")
                with c2:
                    if st.button(":white_check_mark: Approve", key=f"app_{article['id']}"):
                        pipeline.approve_article(article['id'])
                        st.success(f"Approved #{article['id']}")
                        st.rerun()
                with c3:
                    if st.button(":x: Reject", key=f"rej_{article['id']}"):
                        pipeline.reject_article(article['id'])
                        st.warning(f"Rejected #{article['id']}")
                        st.rerun()
                st.markdown("---")
                st.markdown(article["content_markdown"])

elif "Publish Queue" in page:
    st.header("Publish Queue")
    with session_scope() as session:
        approved = session.query(Article).filter(Article.status == ArticleStatus.APPROVED,
                                                  Article.published_at.is_(None)).all()
    if not approved:
        st.info("No articles in publish queue")
    else:
        for a in approved:
            st.markdown(f"- **#{a.id}** [{a.topic}] {a.title}")

elif "History" in page:
    st.header("Publish History")
    articles = pipeline.get_publish_history(limit=100)
    if not articles:
        st.info("No publish history yet")
    else:
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Articles", len(articles))
        with col2:
            published = sum(1 for a in articles if a["status"] == "published")
            st.metric("Published", published)

        st.divider()
        for a in articles:
            st.markdown(f"- **{a['title']}** | {a['topic']} | {get_style_label(a['style'])} | "
                         f"Status: {a['status']} | {str(a['created_at'])[:10]}")

elif "Knowledge Base" in page:
    st.header("Knowledge Base")
    st.metric("Indexed Chunks", pipeline.rag_engine.retriever.count())

    if st.button(":arrows_counterclockwise: Re-index Knowledge Base", use_container_width=True):
        with st.spinner("Re-indexing..."):
            count = pipeline.rag_engine.reingest()
            st.success(f"Indexed {count} chunks!")
            st.rerun()

    topics = pipeline.rag_engine.get_topics()
    st.subheader("Discovered Topics")
    for topic in topics:
        st.markdown(f"- {topic}")

elif "Settings" in page:
    st.header("Settings")
    st.json({
        "dashscope": {"daily_model": config.dashscope.models.daily,
                       "embedding_model": config.dashscope.embedding.model},
        "wechat": {"dry_run": config.wechat.dry_run, "auto_publish": config.wechat.auto_publish},
        "schedule": {"daily_run_time": config.schedule.daily_run_time},
        "diversity": {"articles_per_day": config.diversity.articles_per_day,
                       "topic_cooldown_days": config.diversity.topic_cooldown_days},
    })

    st.divider()
    st.subheader("Topic Rotation")
    with session_scope() as session:
        rotations = session.query(TopicRotation).all()
        if rotations:
            rot_data = [{"Topic": r.topic_name, "Last Used": str(r.last_used_date)[:19] if r.last_used_date else "Never",
                          "Count": r.use_count, "Cooldown": r.cooldown_days, "Active": r.active} for r in rotations]
            st.dataframe(pd.DataFrame(rot_data), use_container_width=True)
