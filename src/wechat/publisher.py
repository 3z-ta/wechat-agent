"""WeChat Official Account Publisher: draft creation and batch publishing."""

import time
from typing import List, Dict, Optional
import httpx
from loguru import logger
from ..config import WeChatConfig
from .token_manager import TokenManager
from .media import MediaUploader


class WeChatPublisher:
    """Handles WeChat Official Account article publishing workflow."""

    DRAFT_ADD_URL = "https://api.weixin.qq.com/cgi-bin/draft/add"
    FREEPUBLISH_SUBMIT_URL = "https://api.weixin.qq.com/cgi-bin/freepublish/submit"
    PUBLISH_STATUS_URL = "https://api.weixin.qq.com/cgi-bin/freepublish/get"

    def __init__(self, config: WeChatConfig):
        self.config = config
        self.dry_run = config.dry_run
        self.token_manager = TokenManager(config)
        self.media_uploader = MediaUploader(self.token_manager, dry_run=config.dry_run)

    def create_draft(self, title: str, content_html: str, cover_media_id: str = "", digest: str = "") -> Optional[str]:
        if self.dry_run:
            logger.info(f"[DRY-RUN] Create draft: '{title}'")
            return f"DRY_RUN_DRAFT_{hash(title) & 0xFFFFF}"
        token = self.token_manager.get_token()
        url = f"{self.DRAFT_ADD_URL}?access_token={token}"
        article = {"title": title, "content": content_html, "content_source_url": "",
                    "digest": digest or title[:50], "need_open_comment": 0, "only_fans_can_comment": 0}
        if cover_media_id:
            article["thumb_media_id"] = cover_media_id
        payload = {"articles": [article]}
        try:
            resp = httpx.post(url, json=payload, timeout=30)
            data = resp.json()
            if "media_id" in data:
                logger.info(f"Draft created: media_id={data['media_id']}")
                return data["media_id"]
            else:
                logger.error(f"Draft creation failed: {data}")
                return None
        except httpx.RequestError as e:
            logger.error(f"HTTP error creating draft: {e}")
            return None

    def publish_drafts(self, draft_ids: List[str]) -> Optional[str]:
        if not draft_ids:
            logger.warning("No draft IDs to publish")
            return None
        if self.dry_run:
            logger.info(f"[DRY-RUN] Publish {len(draft_ids)} drafts: {draft_ids}")
            return "DRY_RUN_PUBLISH_ID"
        token = self.token_manager.get_token()
        url = f"{self.FREEPUBLISH_SUBMIT_URL}?access_token={token}"
        payload = {"media_id": draft_ids[0]}
        try:
            resp = httpx.post(url, json=payload, timeout=30)
            data = resp.json()
            if "publish_id" in data:
                logger.info(f"Published: publish_id={data['publish_id']}")
                return data["publish_id"]
            else:
                logger.error(f"Publish failed: {data}")
                return None
        except httpx.RequestError as e:
            logger.error(f"HTTP error publishing: {e}")
            return None

    def get_publish_status(self, publish_id: str) -> Optional[Dict]:
        if self.dry_run:
            return {"publish_id": publish_id, "status": "success"}
        token = self.token_manager.get_token()
        url = f"{self.PUBLISH_STATUS_URL}?access_token={token}"
        try:
            resp = httpx.post(url, json={"publish_id": publish_id}, timeout=10)
            return resp.json()
        except httpx.RequestError as e:
            logger.error(f"HTTP error checking publish status: {e}")
            return None

    def batch_publish_articles(self, articles: List[Dict]) -> Dict:
        result = {"success": False, "draft_ids": [], "publish_id": None,
                  "article_count": len(articles), "error": None}
        for article in articles:
            cover_id = self.media_uploader.create_cover(article.get("title", ""), article.get("topic", ""))
            draft_id = self.create_draft(article.get("title", ""), article.get("content_html", ""),
                                         cover_media_id=cover_id or "")
            if draft_id:
                result["draft_ids"].append(draft_id)
            else:
                logger.error(f"Failed to create draft for: {article.get('title')}")
        if not result["draft_ids"]:
            result["error"] = "No drafts created"
            return result
        publish_id = self.publish_drafts(result["draft_ids"])
        if publish_id:
            result["publish_id"] = publish_id
            result["success"] = True
        else:
            result["error"] = "Failed to publish batch"
        return result
