"""Markdown to WeChat-compatible formatting converter."""

import re
from typing import Dict


class WeChatFormatter:
    """Converts Markdown articles to WeChat-compatible format."""

    @staticmethod
    def split_title_and_body(text: str) -> tuple:
        lines = text.strip().split("\n", 1)
        if lines[0].startswith("# "):
            title = lines[0][2:].strip()
            body = lines[1].strip() if len(lines) > 1 else ""
            return title, body
        title = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else ""
        return title, body

    @staticmethod
    def markdown_to_wechat_html(markdown_text: str) -> str:
        html = markdown_text
        html = re.sub(r'^### (.+)$', r'<p style="font-size: 18px; font-weight: bold; margin: 15px 0 10px;">\1</p>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<p style="font-size: 20px; font-weight: bold; margin: 20px 0 12px; color: #333;">\1</p>', html, flags=re.MULTILINE)
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
        html = re.sub(r'^- (.+)$', r'<p style="margin: 5px 0 5px 20px;">\1</p>', html, flags=re.MULTILINE)
        html = re.sub(r'^\d+\.\s+(.+)$', r'<p style="margin: 5px 0 5px 20px;">\1</p>', html, flags=re.MULTILINE)
        lines = html.split("\n")
        result = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                result.append("<br>")
            elif stripped.startswith("<"):
                result.append(stripped)
            else:
                result.append(f'<p style="margin: 8px 0; line-height: 1.8;">{stripped}</p>')
        return "\n".join(result)

    @staticmethod
    def format_article(title: str, body_markdown: str) -> Dict:
        wechat_html = WeChatFormatter.markdown_to_wechat_html(body_markdown)
        return {"title": title, "content_markdown": body_markdown, "content_html": wechat_html}
