"""WeChat Access Token lifecycle management with caching and auto-refresh."""

from datetime import datetime, timedelta
from typing import Optional
import httpx
from loguru import logger
from ..config import WeChatConfig
from ..storage.database import session_scope
from ..storage.models import ConfigKV


class TokenManager:
    """Manages WeChat access_token with SQLite-backed cache and proactive refresh."""

    WECHAT_TOKEN_URL = "https://api.weixin.qq.com/cgi-bin/token"

    def __init__(self, config: WeChatConfig):
        self.config = config
        self._token_cache: Optional[str] = None
        self._expires_at: Optional[datetime] = None

    def get_token(self) -> str:
        if self.config.dry_run:
            logger.info("[DRY-RUN] Would fetch access token")
            return "DRY_RUN_TOKEN"
        if self._is_valid():
            return self._token_cache
        token = self._load_from_db()
        if token:
            self._token_cache = token
            return token
        return self._fetch_new_token()

    def _is_valid(self) -> bool:
        if self._token_cache is None or self._expires_at is None:
            return False
        buffer = timedelta(minutes=self.config.token_refresh_buffer_minutes)
        return datetime.utcnow() + buffer < self._expires_at

    def _fetch_new_token(self) -> str:
        params = {"grant_type": "client_credential", "appid": self.config.app_id, "secret": self.config.app_secret}
        try:
            resp = httpx.get(self.WECHAT_TOKEN_URL, params=params, timeout=10)
            data = resp.json()
            if "access_token" in data:
                self._token_cache = data["access_token"]
                self._expires_at = datetime.utcnow() + timedelta(seconds=data.get("expires_in", 7200))
                self._save_to_db(self._token_cache, data.get("expires_in", 7200))
                logger.info(f"Access token refreshed, expires in {data.get('expires_in')}s")
                return self._token_cache
            else:
                error = f"Failed to get WeChat token: {data.get('errcode')} - {data.get('errmsg')}"
                logger.error(error)
                raise RuntimeError(error)
        except httpx.RequestError as e:
            logger.error(f"HTTP error fetching WeChat token: {e}")
            raise

    def _load_from_db(self) -> Optional[str]:
        with session_scope() as session:
            row = session.query(ConfigKV).filter_by(key="wechat_access_token").first()
            expires_row = session.query(ConfigKV).filter_by(key="wechat_token_expires").first()
            if row and expires_row:
                try:
                    expires_at = datetime.fromtimestamp(float(expires_row.value))
                    if datetime.utcnow() < expires_at:
                        self._expires_at = expires_at
                        return row.value
                except (ValueError, TypeError):
                    pass
        return None

    def _save_to_db(self, token: str, expires_in: int) -> None:
        expires_ts = (datetime.utcnow() + timedelta(seconds=expires_in)).timestamp()
        with session_scope() as session:
            for key, value in [("wechat_access_token", token), ("wechat_token_expires", str(expires_ts))]:
                row = session.query(ConfigKV).filter_by(key=key).first()
                if row:
                    row.value = value
                    row.updated_at = datetime.utcnow()
                else:
                    session.add(ConfigKV(key=key, value=value))
