"""Offline demo script - showcases the full pipeline without any API keys.

Usage:
    python demo.py           # Interactive demo
    python demo.py --quick   # Fast demo (no pauses)
"""

import sys
import json
import time
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger

logger.remove()
logger.add(sys.stderr, format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>", level="INFO")

from src.config import load_config
from src.storage.database import initialize
from src.diversity.prompts import get_style_label, get_audience_label, STYLE_DIRECTIVES, AUDIENCE_DIRECTIVES

# --- Load mock data from external files (avoids encoding issues) ---
DEMO_DIR = Path(__file__).parent / "demo_articles"

with open(DEMO_DIR / "articles.json", "r", encoding="utf-8") as f:
    MOCK_ARTICLES = json.load(f)

# RAG mock data: read from knowledge base
MOCK_RAG_RESULTS = {
    "products": [],
    "marketing": [],
}


def load_kb_chunks():
    """Load knowledge base files as mock RAG results."""
    kb_dir = Path(__file__).parent / "knowledge_base"
    for md_file in kb_dir.rglob("*.md"):
        if md_file.name == "README.md":
            continue
        content = md_file.read_text(encoding="utf-8")
        # Split by headers into rough chunks
        sections = content.split("\n## ")
        topic = md_file.parent.name
        for i, section in enumerate(sections):
            section = section.strip()
            if not section:
                continue
            # Re-add the ## prefix except for first section
            if i > 0:
                section = "## " + section
            # Get first line as section title
            first_line = section.split("\n")[0].replace("#", "").strip()
            preview = section[:300].replace("\n", " ")
            MOCK_RAG_RESULTS.setdefault(topic, []).append({
                "content": preview,
                "source": str(md_file.relative_to(kb_dir)),
                "section": first_line or "Overview",
            })


load_kb_chunks()


def print_separator(title: str = ""):
    if title:
        print(f"\n{'=' * 70}")
        print(f"  {title}")
        print(f"{'=' * 70}\n")
    else:
        print(f"{'-' * 70}\n")


def print_step(step: int, total: int, description: str):
    print(f"  [{step}/{total}] {description}")


def demo():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="Skip pauses between steps")
    args = parser.parse_args()
    pause = 0 if args.quick else 1.5

    print_separator("WeChat Agent - Technical Demo")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Mode: Offline (no API keys required)")
    print(f"  Knowledge Base: {sum(len(v) for v in MOCK_RAG_RESULTS.values())} chunks from {len(MOCK_RAG_RESULTS)} topics")
    print(f"  Demo: Full daily pipeline (3 articles, generation + review + publish)")
    time.sleep(pause)

    # === Step 1: System Initialization ===
    print_separator("Phase 1: System Initialization")
    time.sleep(pause)

    print_step(1, 12, "Load config (config.yaml + Pydantic validation)")
    config = load_config()
    print(f"       |- DashScope model: {config.dashscope.models.daily}")
    print(f"       |- Articles per day: {config.diversity.articles_per_day}")
    print(f"       |- Schedule: daily at {config.schedule.daily_run_time}")
    print(f"       |- WeChat mode: {'Dry-Run' if config.wechat.dry_run else 'Production'}")
    time.sleep(pause / 2)

    print_step(2, 12, "Initialize database (SQLite + SQLAlchemy ORM)")
    initialize(str(Path(config.app.data_dir) / "articles.db"))
    print("       |- articles: stores article content + metadata")
    print("       |- topic_rotation: tracks topic usage for cooldown")
    print("       |- style_rotation: tracks style rotation")
    print("       |- audience_rotation: tracks audience rotation")
    print("       |- publish_log: audit trail for publishing")
    print("       |- config_kv: key-value config cache (e.g. WeChat token)")
    time.sleep(pause / 2)

    # === Step 2: Knowledge Base Ingestion ===
    print_separator("Phase 2: Knowledge Base Ingestion (RAG Engine)")
    time.sleep(pause)

    print_step(3, 12, "Scan knowledge base directory")
    kb_files = list(Path("knowledge_base").rglob("*.*"))
    valid_files = [f for f in kb_files if f.suffix in [".md", ".pdf", ".docx", ".txt"]]
    for f in valid_files:
        print(f"       |- Found: {f}")
    print(f"       |- Total: {len(valid_files)} documents")
    time.sleep(pause / 2)

    print_step(4, 12, "Parse documents -> Semantic chunking")
    print("       |- Parser: auto-detect .md / .pdf / .docx / .txt")
    print("       |- Chunking: Markdown header-aware (## / ###)")
    print(f"       |- Chunk size: {config.knowledge_base.chunking.chunk_size} tokens, overlap: {config.knowledge_base.chunking.chunk_overlap}")
    print(f"       |- Generated ~{sum(len(v) for v in MOCK_RAG_RESULTS.values())} chunks from {len(valid_files)} documents")
    time.sleep(pause / 2)

    print_step(5, 12, "Generate embeddings -> Build index")
    print("       |- Embedding model: DashScope text-embedding-v3 (1024-dim)")
    print("       |- Vector store: ChromaDB (persistent, local)")
    print("       |- Retrieval: Hybrid (vector similarity + BM25 keyword, RRF fusion)")
    time.sleep(pause / 2)

    # === Step 3: Diversity Engine ===
    print_separator("Phase 3: Diversity Engine - Day Plan Selection")
    time.sleep(pause)

    print_step(6, 12, "Load published history -> Build MinHash dedup index")
    print("       |- Algorithm: MinHash (128 permutations) + LSH indexing")
    print("       |- Threshold: Jaccard similarity > 0.6 = duplicate")
    print("       |- Lookback: 90 days of published content")
    time.sleep(pause / 2)

    print_step(7, 12, "Build daily combination matrix (5-layer diversity)")
    day_plan = [
        {"topic": "products", "style": "tutorial", "audience": "novice"},
        {"topic": "marketing", "style": "story_driven", "audience": "business"},
        {"topic": "products", "style": "listicle", "audience": "general"},
    ]
    for i, item in enumerate(day_plan):
        print(f"       |- Article {i+1}: topic={item['topic']} | style={get_style_label(item['style'])} | audience={get_audience_label(item['audience'])}")

    print("       |- All constraints passed:")
    print("            * Topics rotated: products / marketing / products (different styles, OK)")
    print("            * Styles varied: tutorial / story-driven / listicle")
    print("            * Audiences distinct: novice / business / general")
    time.sleep(pause)

    # === Step 4: RAG Retrieval ===
    print_separator("Phase 4: RAG Knowledge Retrieval")
    time.sleep(pause)

    for i, plan_item in enumerate(day_plan):
        print_step(8 + i, 12, f"Retrieve context for article {i+1}: '{plan_item['topic']}'")
        topic_key = plan_item["topic"]
        chunks = MOCK_RAG_RESULTS.get(topic_key, MOCK_RAG_RESULTS.get("products", []))[:3]
        for j, c in enumerate(chunks):
            preview = c["content"][:80]
            print(f"       |- Chunk {j+1}: [{c['section']}] {preview}...")
            print(f"       |   Source: {c['source']}")
        print(f"       |- Strategy: Vector similarity + BM25 keyword -> RRF fusion")
        time.sleep(pause / 2)

    # === Step 5: Content Generation ===
    print_separator("Phase 5: AI Content Generation (Qwen-Plus via DashScope)")
    time.sleep(pause)

    for i, (plan_item, article) in enumerate(zip(day_plan, MOCK_ARTICLES)):
        print_step(11 + i, 12, f"Generate article {i+1}: {article['title']}")
        print(f"       |- Model: {config.dashscope.models.daily}")
        print(f"       |- Topic: {plan_item['topic']}")
        style_key = plan_item['style']
        audience_key = plan_item['audience']
        print(f"       |- Style directive: {STYLE_DIRECTIVES.get(style_key, '')[:80]}...")
        print(f"       |- Audience directive: {AUDIENCE_DIRECTIVES.get(audience_key, '')[:80]}...")
        print(f"       |- Prompt: system instruction + RAG context + style/audience + anti-pattern constraints")
        print(f"       |- Word count: ~{len(article['content'])} chars")
        print(f"       |- Dedup check: MinHash similarity < 0.6 threshold - PASSED")
        time.sleep(pause / 2)

    # === Step 6: Article Preview ===
    print_separator("Phase 6: Generated Articles Preview")
    time.sleep(pause)

    for i, article in enumerate(MOCK_ARTICLES):
        plan_item = day_plan[i]
        print(f"  +{'-' * 66}+")
        print(f"  | Article {i+1}: {article['title']}")
        print(f"  | Topic: {plan_item['topic']} | Style: {get_style_label(plan_item['style'])} | Audience: {get_audience_label(plan_item['audience'])}")
        print(f"  | Word count: {len(article['content'])}")
        print(f"  +{'-' * 66}+")

        lines = article["content"].strip().split("\n")
        preview_lines = [l for l in lines if l.strip() and not l.startswith("#")][:5]
        for line in preview_lines:
            if len(line) > 80:
                line = line[:77] + "..."
            print(f"  {line}")
        print()
        time.sleep(pause / 2)

    # === Step 7: Review & Publish ===
    print_separator("Phase 7: Review and Publishing Workflow")
    time.sleep(pause)

    print("  Review flow:")
    print("  |- 1. Articles saved with status: pending_review")
    print("  |- 2. Operator reviews in Streamlit dashboard (localhost:8501)")
    print("  |    |- APPROVE -> enters publish queue")
    print("  |    |- REJECT -> archived")
    print("  |    |- EDIT -> modify Markdown directly in browser")
    time.sleep(pause / 2)

    print("  Publish flow (WeChat API):")
    print("  |- 3. Fetch access_token (cached 2hr, refresh 30min before expiry)")
    print("  |- 4. Generate cover image (Pillow, 900x500)")
    print("  |- 5. Create draft -> /cgi-bin/draft/add")
    print("  |- 6. Batch publish -> /cgi-bin/freepublish/batchsubmit")
    print("  |- 7. Update publish status + add to dedup index")
    time.sleep(pause / 2)

    # === Step 8: Architecture Summary ===
    print_separator("Architecture Overview")
    time.sleep(pause)

    print("""
   +-----------------------------------------------------------+
   |              WeChat Agent - Architecture                   |
   +-----------------------------------------------------------+
   |                                                            |
   |   +------------+    +---------------+    +--------------+  |
   |   | Scheduler   |--->| Orchestrator  |--->| Dashboard    |  |
   |   | APScheduler |    | Pipeline.py   |    | Streamlit    |  |
   |   +------------+    +-------+-------+    +--------------+  |
   |                             |                               |
   |        +--------------------+--------------------+          |
   |        |                    |                    |          |
   |   +---------+        +-----------+       +-------------+   |
   |   | Diversity|        | RAG Engine|       | Content Gen |   |
   |   | Engine   |        | ChromaDB  |       | DashScope   |   |
   |   | MinHash  |        | +BM25     |       | Qwen-Plus   |   |
   |   +----+-----+        +-----+-----+       +------+------+   |
   |        |                    |                    |          |
   |        +--------------------+--------------------+          |
   |                             |                               |
   |                     +-------+-------+                       |
   |                     | Storage Layer |                       |
   |                     | SQLite +      |                       |
   |                     | ChromaDB      |                       |
   |                     +-------+-------+                       |
   |                             |                               |
   |                     +-------+-------+                       |
   |                     | WeChat API    |                       |
   |                     | Draft+Publish |                       |
   |                     +---------------+                       |
   +-----------------------------------------------------------+
""")
    time.sleep(pause)

    print_separator("Tech Stack Details")
    print("""
  +-----------------+------------------------+--------------------------+
  | Component        | Technology             | Rationale                |
  +-----------------+------------------------+--------------------------+
  | AI Model         | Qwen-Plus (DashScope)   | Strong Chinese, good ROI |
  | Vector DB        | ChromaDB               | Lightweight, Windows ok  |
  | Hybrid Search    | Vector + BM25 + RRF     | Semantic + keyword       |
  | Dedup            | MinHash + LSH           | O(1) query, near-duplicate|
  | Scheduler        | APScheduler             | Cron support, persistent |
  | ORM              | SQLAlchemy 2.0          | Mature, SQLite-friendly  |
  | Dashboard        | Streamlit               | Zero frontend code       |
  | Doc Parsing      | PyMuPDF + python-docx   | PDF + Word support       |
  | Logging          | Loguru                  | Structured, auto-rotate  |
  | Retry            | Tenacity                | Exponential backoff      |
  +-----------------+------------------------+--------------------------+
""")
    time.sleep(pause)

    print_separator("Key Design Decisions (Interview Talking Points)")
    print("""
  1. "Why generate all 3 articles at once instead of spread throughout the day?"
     -> The Diversity Engine needs to guarantee cross-article variety across
        (topic x style x audience) dimensions. This can only be enforced when
        all articles are planned together. Also, subscription accounts can
        only push once per day anyway.

  2. "Why ChromaDB instead of FAISS or Milvus?"
     -> ChromaDB is pure pip install with zero Windows compilation issues.
        For a knowledge base with <10K documents, it is more than sufficient.
        Migration path to Milvus exists if scale demands it.

  3. "Why Streamlit instead of a proper frontend-backend separation?"
     -> This is an internal operator tool, not a consumer-facing product.
        Streamlit lets a Python developer build a fully functional review
        dashboard in hours, not days. YAGNI principle applied.

  4. "Why Dry-Run mode?"
     -> WeChat Official Account registration takes days to weeks for approval.
        Dry-run mode enables full system development, testing, and DEMOS
        before the account is even registered. One config flag toggles it.
""")
    time.sleep(pause)

    print_separator("Demo Complete!")
    print(f"""
  Project location: {Path(__file__).parent.absolute()}

  Quick start:
    python run.py              # Start full system (scheduler + dashboard)
    python run.py generate      # Generate articles only
    python run.py dashboard     # Dashboard only

  Dashboard:
    http://localhost:8501

  Note:
    This demo ran in offline mode with mock data to showcase the full pipeline.
    To run with real AI generation, configure your DashScope API Key in config.yaml.
    WeChat publishing supports Dry-Run mode for testing without a real account.

  For interview presentation:
    1. Run this demo: python demo.py
    2. Show the README.md architecture diagram
    3. Open the Streamlit dashboard: python run.py dashboard
    4. Walk through: knowledge base -> RAG -> diversity -> generation -> review
""")


if __name__ == "__main__":
    demo()
