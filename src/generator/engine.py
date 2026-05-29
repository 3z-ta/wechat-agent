"""Content generation engine using DashScope + Jinja2 prompt templates."""

from pathlib import Path
from typing import List, Dict

from jinja2 import Environment, FileSystemLoader
from loguru import logger

from ..config import AgentConfig
from .dashscope_client import DashScopeClient
from .formatter import WeChatFormatter


class ContentGenerator:
    """Generates WeChat articles using LLM with RAG-augmented prompts."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.client = DashScopeClient(api_key=config.dashscope.api_key)
        self.formatter = WeChatFormatter()
        template_dir = Path(__file__).parent.parent.parent / "templates"
        self.jinja_env = Environment(loader=FileSystemLoader(str(template_dir)))
        self.model = config.dashscope.models.daily
        self.max_tokens = config.dashscope.generation.max_tokens
        self.temperature = config.dashscope.generation.temperature
        self.top_p = config.dashscope.generation.top_p

    def generate_article(self, topic: str, chunks: List[Dict], style: str,
                         audience: str, anti_patterns: str = "") -> Dict:
        style_directive = self._get_style_directive(style)
        audience_directive = self._get_audience_directive(audience)
        system_prompt = self._render_template("article_system.j2", {
            "style_directive": style_directive,
            "audience_directive": audience_directive,
            "anti_patterns": anti_patterns or "none (first generation)",
        })
        user_prompt = self._render_template("article_user.j2", {
            "topic": topic, "chunks": chunks,
        })
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        logger.info(f"Generating: topic='{topic}', style='{style}', audience='{audience}'")
        response = self.client.generate(
            model=self.model, messages=messages,
            max_tokens=self.max_tokens, temperature=self.temperature, top_p=self.top_p,
        )
        title, body = self.formatter.split_title_and_body(response)
        formatted = self.formatter.format_article(title, body)
        return {
            "title": title, "content_markdown": body,
            "content_html": formatted["content_html"],
            "topic": topic, "style": style, "audience": audience,
        }

    def generate_titles(self, topic: str, style: str, audience: str) -> List[str]:
        prompt = self._render_template("title_variants.j2", {
            "topic": topic, "style": style, "audience": audience,
        })
        messages = [{"role": "user", "content": prompt}]
        response = self.client.generate(
            model=self.config.dashscope.models.draft, messages=messages,
            max_tokens=300, temperature=0.9,
        )
        titles = []
        for line in response.strip().split("\n"):
            line = line.strip()
            if line and (line[0].isdigit()):
                title = line.split(". ", 1)[-1] if ". " in line else line[2:].strip()
                titles.append(title)
        return titles[:3] if len(titles) >= 3 else titles

    def _render_template(self, template_name: str, context: dict) -> str:
        template = self.jinja_env.get_template(template_name)
        return template.render(**context)

    def _get_style_directive(self, style: str) -> str:
        from ..diversity.prompts import STYLE_DIRECTIVES
        return STYLE_DIRECTIVES.get(style, STYLE_DIRECTIVES["tutorial"])

    def _get_audience_directive(self, audience: str) -> str:
        from ..diversity.prompts import AUDIENCE_DIRECTIVES
        return AUDIENCE_DIRECTIVES.get(audience, AUDIENCE_DIRECTIVES["general"])
