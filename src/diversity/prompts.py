"""Style and audience prompt definitions for content diversity."""

from typing import Dict

STYLES: Dict[str, str] = {
    "tutorial": "教程指南",
    "case_study": "案例研究",
    "qa_format": "问答形式",
    "listicle": "清单推荐",
    "news_brief": "新闻简报",
    "deep_dive": "深度分析",
    "comparison": "对比评测",
    "story_driven": "故事驱动",
}

AUDIENCES: Dict[str, str] = {
    "novice": "新手用户",
    "technical": "技术用户",
    "business": "决策者",
    "general": "普通大众",
}

STYLE_DIRECTIVES: Dict[str, str] = {
    "tutorial": "写一篇分步骤的教程类文章。使用清晰的小标题分隔每个步骤，配合实际操作用例。语气要亲切，像一位耐心的导师。",
    "case_study": "写一篇案例研究文章。通过具体的场景展示问题、解决方案和成果。采用'背景-挑战-方案-效果'的结构。",
    "qa_format": "采用问答形式组织文章。提出5-7个读者最关心的实际问题，并逐一详细解答。",
    "listicle": "采用清单式结构。每个条目要点明确、解释简洁有力。开头有吸引人的引言说明为什么这些内容重要。",
    "news_brief": "采用新闻简报风格。开篇用一句话概括核心信息，然后详细展开。语言简洁利落，信息密度高。",
    "deep_dive": "撰写深度技术分析文章。从原理出发，深入剖析技术细节。配合通俗的类比帮助理解。",
    "comparison": "采用对比分析的方式。选取2-3个方案从多个维度进行横向比较。用表格或分点对比呈现。",
    "story_driven": "以故事叙述的方式组织文章。从具体的场景或人物经历开始，通过叙事引出要讲的知识点。",
}

AUDIENCE_DIRECTIVES: Dict[str, str] = {
    "novice": "使用简单易懂的语言，避免专业术语。多使用日常生活类比。假设读者对这个领域完全陌生。",
    "technical": "可以使用专业术语和技术细节。讨论实现原理、性能指标等深度内容。不需要解释基础概念。",
    "business": "聚焦商业价值：效率提升、成本降低、竞争优势。用数据和ROI视角阐述。避免过于技术性的细节。",
    "general": "语言平易近人，内容通俗易懂。内容要有实用价值和趣味性，能解决读者日常问题。",
}


def get_style_label(style: str) -> str:
    return STYLES.get(style, style)


def get_audience_label(audience: str) -> str:
    return AUDIENCES.get(audience, audience)
