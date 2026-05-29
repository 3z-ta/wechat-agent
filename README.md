# 🤖 公众号智能体 — AI 驱动的企业内容自动化平台

[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

一个完整的 AI 智能体系统，能够**每天自动从企业知识库生成3篇内容高度不重复的微信公众号文章**，并通过审核面板进行人工把关后自动发布。

---

## 项目背景与价值

### 解决的问题

企业公众号运营面临三个核心痛点：

1. **内容产能不足**：运营人员每周需要产出大量原创内容，产能瓶颈明显
2. **内容同质化**：缺乏系统性的内容规划，文章角度和风格容易重复
3. **知识沉淀浪费**：公司大量的产品文档、案例、FAQ 沉淀在本地，未能转化为对外的内容资产

### 核心价值

- **自动化**：从知识库到发布，全流程自动化，运营人员只需审核把关
- **多样性**：5层保障机制确保每篇文章都有独特的主题、风格和受众定位
- **知识复用**：将企业内部文档转化为对外传播的内容，盘活知识资产

---

## 系统架构

```
┌──────────────────────────────────────────────────────────────────────┐
│                       公众号智能体 - 技术架构                          │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│   ┌──────────────┐     ┌─────────────────┐     ┌──────────────────┐ │
│   │ 定时调度       │────▶│  编排器          │────▶│  审核面板         │ │
│   │ APScheduler   │     │  Pipeline.py    │     │  Streamlit       │ │
│   │ Cron 表达式    │     │  流程串联        │     │  localhost:8501  │ │
│   └──────────────┘     └────────┬────────┘     └──────────────────┘ │
│                                 │                                     │
│            ┌────────────────────┼────────────────────┐               │
│            ▼                    ▼                    ▼               │
│   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐        │
│   │ 多样性引擎      │  │ RAG 引擎       │  │ 内容生成器      │        │
│   │ Diversity Engine│  │ RAG Engine     │  │ Content Gen    │        │
│   ├────────────────┤  ├────────────────┤  ├────────────────┤        │
│   │ • 主题轮转池    │  │ • 文档解析      │  │ • Prompt 构建   │        │
│   │ • 风格选择器    │  │ • 语义分块      │  │ • DashScope API │        │
│   │ • 受众细分      │  │ • 向量嵌入      │  │ • 标题生成      │        │
│   │ • MinHash 去重  │  │ • 混合检索      │  │ • 格式转换      │        │
│   └────────┬───────┘  └────────┬───────┘  └────────┬───────┘        │
│            │                   │                    │                │
│            └───────────────────┼────────────────────┘                │
│                                ▼                                     │
│   ┌────────────────────────────────────────────────────────────┐    │
│   │                      存储层                                  │    │
│   │  SQLite (文章/轮转/日志)  +  ChromaDB (向量索引)              │    │
│   └────────────────────────────────────────────────────────────┘    │
│                                │                                     │
│                                ▼                                     │
│   ┌────────────────────────────────────────────────────────────┐    │
│   │                   微信官方 API                               │    │
│   │  Token 管理 | 草稿创建 | 批量发布 | 素材上传                  │    │
│   └────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────┘
```

### 核心技术决策

| 决策点 | 选择 | 理由 |
|---|---|---|
| AI 模型 | 通义千问 Qwen-Plus | 中文内容生成能力业内领先，API 性价比高 |
| 向量数据库 | ChromaDB | 轻量级本地部署，Windows 无编译依赖，适合 <10K 文档 |
| 检索策略 | 向量 + BM25 → RRF 融合 | 兼顾语义理解和关键词精确匹配，中文检索效果更好 |
| 内容去重 | MinHash + LSH | O(1) 查询复杂度，128 位指纹，支持近似重复检测 |
| 前端面板 | Streamlit | 内部工具无需前后端分离，Streamlit 让 Python 开发者零前端代码搭建 |
| ORM | SQLAlchemy 2.0 | 成熟 ORM，SQLite 完美支持，便于后续扩展 |
| 定时调度 | APScheduler | 支持 Cron 表达式、持久化 Job Store、misfire 容错 |

---

## 内容多样性 — 5层保障机制

这是整个系统最核心的设计。仅靠 Prompt Engineering 无法保证内容多样性——需要系统性的约束机制。

```
第1层: 主题轮转池
  ├─ 从知识库目录结构自动提取主题
  ├─ 7天冷却期，同一主题不重复使用
  └─ 加权随机选择（低频主题优先）

第2层: 8种写作风格
  ├─ 教程 | 案例研究 | 问答 | 清单
  ├─ 新闻简报 | 深度分析 | 对比评测 | 故事驱动
  └─ 每日3篇必须使用不同风格

第3层: 4类受众细分
  ├─ 新手用户 | 技术用户 | 决策者 | 通用
  └─ 每篇面向不同人群，语气和信息密度不同

第4层: MinHash 去重
  ├─ 128位指纹 + LSH 局部敏感哈希
  ├─ Jaccard 相似度 > 0.6 触发重新生成
  └─ 对比窗口：过去90天所有已发布内容

第5层: 多维组合矩阵
  └─ 确保 (主题, 风格, 受众) 三维组合在周内不重复
```

---

## 数据流

```
09:00 (APScheduler 触发)
    │
    ▼
[编排器 Pipeline.run()]
    │
    ├─ 1. 知识库摄入 (如需要)
    │     文档发现 → 格式解析 → 语义分块 → 向量嵌入 → ChromaDB
    │
    ├─ 2. 多样性引擎选方案
    │     加载去重索引 → 构建 (主题×风格×受众) 组合矩阵
    │
    ├─ 3. 对每篇文章循环:
    │   ├─ RAG 检索: 混合检索 top_k=5 相关片段
    │   ├─ Prompt 构建: 系统指令 + RAG上下文 + 风格/受众约束
    │   ├─ AI 生成: DashScope API (带指数退避重试)
    │   ├─ 去重检测: MinHash 相似度 < 0.6 通过
    │   └─ 持久化: SQLite, 状态=pending_review
    │
    ├─ 4. 更新轮转表 (主题/风格/受众使用记录)
    │
    └─ 5. 通知: Streamlit 面板可见，等待审核
              │
              ▼ (运营人员审核)
        [批准] → 发布队列 → 微信 API → 已发布
        [拒绝] → 存档
```

---

## 项目结构

```
wechat_agent/
├── demo.py                          # 离线演示脚本（无需 API Key）
├── run.py                           # 入口：调度器 + 面板 + CLI 命令
├── install_windows_service.py       # Windows 服务安装
├── config.yaml                      # 配置文件（API Key 等）
├── requirements.txt                 # Python 依赖
│
├── src/
│   ├── config.py                    # Pydantic 配置管理 + 环境变量注入
│   ├── scheduler.py                 # APScheduler 定时调度
│   ├── pipeline.py                  # 编排器：核心业务流程
│   │
│   ├── diversity/                   # 多样性引擎（5层保障）
│   │   ├── engine.py                # 主题轮转 + 风格选择 + 组合矩阵
│   │   ├── deduplicator.py          # MinHash + LSH 内容去重
│   │   └── prompts.py               # 风格/受众指令定义
│   │
│   ├── rag/                         # RAG 知识检索
│   │   ├── engine.py                # 检索入口 + 摄入编排
│   │   ├── ingestion.py             # 文档发现 + 格式解析
│   │   ├── chunker.py               # 语义分块（Markdown 感知）
│   │   ├── embedder.py              # DashScope 嵌入 API
│   │   └── retriever.py             # ChromaDB + BM25 混合检索
│   │
│   ├── generator/                   # 内容生成
│   │   ├── engine.py                # Prompt 构建 + API 调用
│   │   ├── dashscope_client.py      # SDK 封装（重试/限流）
│   │   └── formatter.py             # Markdown → 微信 HTML
│   │
│   ├── wechat/                      # 微信 API 集成
│   │   ├── publisher.py             # 草稿 + 批量发布
│   │   ├── token_manager.py         # Token 缓存 + 自动刷新
│   │   └── media.py                 # 封面图生成 (Pillow)
│   │
│   ├── storage/                     # 数据持久化
│   │   ├── models.py                # 6 张 SQLAlchemy 表
│   │   └── database.py              # 连接管理 + 事务上下文
│   │
│   └── web/
│       └── app.py                   # Streamlit 审核面板 (5页面)
│
├── templates/                       # Jinja2 提示词模板
│   ├── article_system.j2            # 系统指令模板
│   ├── article_user.j2              # 用户 Prompt 模板
│   └── title_variants.j2            # 标题生成模板
│
├── knowledge_base/                  # 企业知识库文档
│   ├── products/                    # 产品手册、规格说明
│   └── marketing/                   # 营销案例、白皮书
│
├── data/                            # 运行时数据
│   ├── articles.db                  # SQLite 数据库
│   └── chroma_db/                   # ChromaDB 向量索引
│
├── logs/                            # 日志文件
└── tests/                           # 单元测试
```

---

## 核心依赖

| 类别 | 库 | 用途 |
|---|---|---|
| AI/LLM | `dashscope` | 通义千问 API + 文本嵌入 |
| 向量库 | `chromadb` | 本地向量存储和检索 |
| 文档 | `pymupdf`, `python-docx` | PDF/Word 解析 |
| 检索 | `rank-bm25` | BM25 关键词检索 |
| 去重 | `datasketch` | MinHash + LSH |
| 调度 | `apscheduler` | 定时任务 |
| 数据库 | `sqlalchemy` | ORM |
| 面板 | `streamlit` | 审核面板 |
| 图像 | `Pillow` | 封面图生成 |
| 网络 | `httpx` | 微信 API 调用 |
| 重试 | `tenacity` | API 指数退避重试 |

---

## 快速开始

### 前置条件

- Python 3.12+
- [DashScope API Key](https://dashscope.console.aliyun.com/)（阿里云百炼平台）
- 微信公众号 AppID 和 AppSecret（可选，Dry-Run 模式下不需要）

### 安装

```bash
cd wechat_agent
pip install -r requirements.txt
```

### 配置

编辑 `config.yaml`，填入你的 DashScope API Key：

```yaml
dashscope:
  api_key: "sk-your-api-key-here"  # 从阿里云百炼平台获取
```

微信相关配置暂保持 `dry_run: true`，注册公众号后再修改。

### 添加知识库文档

将产品文档、案例等放入 `knowledge_base/` 目录：

```
knowledge_base/
├── products/        # 产品手册、功能文档
├── marketing/       # 营销案例、白皮书
└── faq/             # 常见问题
```

### 运行

```bash
# 1. 摄入知识库
python run.py ingest

# 2. 启动系统（调度器 + 审核面板）
python run.py

# 3. 打开审核面板
# http://localhost:8501
```

### 测试微信发布（注册公众号后）

```yaml
wechat:
  dry_run: false
  app_id: "wxYOUR_APP_ID"
  app_secret: "your_app_secret_here"
```

---

## License

MIT
