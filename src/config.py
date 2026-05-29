import os
import re
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field
from loguru import logger


class DashScopeModelConfig(BaseModel):
    daily: str = "qwen-plus"
    premium: str = "qwen-max"
    draft: str = "qwen-turbo"


class DashScopeEmbeddingConfig(BaseModel):
    model: str = "text-embedding-v3"
    dimension: int = 1024


class DashScopeGenerationConfig(BaseModel):
    max_tokens: int = 2000
    temperature: float = 0.8
    top_p: float = 0.9


class DashScopeConfig(BaseModel):
    api_key: str = ""
    models: DashScopeModelConfig = DashScopeModelConfig()
    embedding: DashScopeEmbeddingConfig = DashScopeEmbeddingConfig()
    generation: DashScopeGenerationConfig = DashScopeGenerationConfig()


class WeChatConfig(BaseModel):
    dry_run: bool = True
    app_id: str = ""
    app_secret: str = ""
    account_type: str = "subscription"
    token_refresh_buffer_minutes: int = 30
    auto_publish: bool = False
    publish_delay_minutes: int = 60
    max_articles_per_day: int = 3


class ScheduleConfig(BaseModel):
    daily_run_time: str = "09:00"
    timezone: str = "Asia/Shanghai"


class ChunkingConfig(BaseModel):
    strategy: str = "semantic"
    chunk_size: int = 800
    chunk_overlap: int = 200


class KnowledgeBaseConfig(BaseModel):
    directory: str = "./knowledge_base"
    chunking: ChunkingConfig = ChunkingConfig()
    supported_extensions: list[str] = [".md", ".pdf", ".docx", ".txt"]
    auto_ingest: bool = False


class DedupConfig(BaseModel):
    enabled: bool = True
    minhash_permutations: int = 128
    similarity_threshold: float = 0.6
    lookback_days: int = 90


class DiversityConfig(BaseModel):
    articles_per_day: int = 3
    topic_cooldown_days: int = 7
    styles: list[str] = Field(default_factory=lambda: [
        "tutorial", "case_study", "qa_format", "listicle",
        "news_brief", "deep_dive", "comparison", "story_driven",
    ])
    audiences: list[str] = Field(default_factory=lambda: [
        "novice", "technical", "business", "general",
    ])
    dedup: DedupConfig = DedupConfig()


class DashboardConfig(BaseModel):
    enabled: bool = True
    host: str = "127.0.0.1"
    port: int = 8501


class AppConfig(BaseModel):
    name: str = "wechat_agent"
    debug: bool = False
    log_level: str = "INFO"
    log_dir: str = "./logs"
    data_dir: str = "./data"
    output_dir: str = "./output"


class AgentConfig(BaseModel):
    app: AppConfig = AppConfig()
    dashscope: DashScopeConfig = DashScopeConfig()
    wechat: WeChatConfig = WeChatConfig()
    schedule: ScheduleConfig = ScheduleConfig()
    knowledge_base: KnowledgeBaseConfig = KnowledgeBaseConfig()
    diversity: DiversityConfig = DiversityConfig()
    dashboard: DashboardConfig = DashboardConfig()


def _resolve_env_vars(value: str) -> str:
    pattern = re.compile(r"\$\{(\w+)\}")
    matches = pattern.findall(value)
    result = value
    for match in matches:
        env_val = os.environ.get(match, "")
        result = result.replace(f"${{{match}}}", env_val)
    return result


def _resolve_env_in_dict(data: dict) -> dict:
    for key, value in data.items():
        if isinstance(value, str):
            data[key] = _resolve_env_vars(value)
        elif isinstance(value, dict):
            data[key] = _resolve_env_in_dict(value)
    return data


def load_config(config_path: Optional[str] = None) -> AgentConfig:
    if config_path is None:
        config_path = Path(__file__).parent.parent / "config.yaml"
    config_path = Path(config_path)
    if not config_path.exists():
        logger.warning(f"Config file not found at {config_path}, using defaults")
        return AgentConfig()
    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    raw = _resolve_env_in_dict(raw)
    return AgentConfig(**raw)


_config: Optional[AgentConfig] = None


def get_config() -> AgentConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config


def reload_config(config_path: Optional[str] = None) -> AgentConfig:
    global _config
    _config = load_config(config_path)
    return _config
