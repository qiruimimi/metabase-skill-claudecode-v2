# KMB (Metabase) Skills 使用指南

> 内部 Metabase 数据平台（KMB）的 Claude Code Skill 家族，用于数据迁移、查询、建模和可视化。

---

## 目录

1. [环境变量配置](#环境变量配置)
2. [Skill 架构概览](#skill-架构概览)
3. [各 Skill 功能介绍](#各-skill-功能介绍)
4. [使用示例](#使用示例)
5. [迁移流程完整示例](#迁移流程完整示例)

---

## 环境变量配置

### 必需配置

所有 KMB Skill 需要设置以下环境变量：

```bash
# 添加到 ~/.zshrc 或 ~/.bashrc
export KMB_API_KEY="your_api_key_here"
export KMB_API_HOST="https://kmb.qunhequnhe.com"
```

**获取 API Key**:
1. 登录 KMB 平台: https://kmb.qunhequnhe.com
2. 点击右上角头像 → Account Settings
3. 找到 "API Keys" 部分，生成新 key

### 验证配置

```bash
# 测试 API 连接
python3 ~/.claude/skills/kmb-metabase/scripts/query_card.py 1 --summary
```

### 配置优先级

1. 环境变量 `KMB_API_KEY`（推荐）
2. `kmb-metabase/scripts/core/config.py` 中的默认值（仅作 fallback）

**修改 config.py**（如果需要用文件配置）:
```python
# ~/.claude/skills/kmb-metabase/scripts/core/config.py
API_KEY = os.environ.get("KMB_API_KEY", "your_default_key_here")
```

---

## Skill 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                    kmb-metabase (根技能)                     │
│              共享文档、规范、工具、离线数据                    │
└────────────────────┬────────────────────────────────────────┘
                     │
    ┌────────────────┼────────────────┐
    │                │                │
┌───▼────┐    ┌──────▼──────┐   ┌────▼─────┐
│ 查询类  │    │  分析建模类  │   │  构建类   │
├────────┤    ├─────────────┤   ├──────────┤
│kmb-space│    │kmb-sql-     │   │kmb-model │
│-query   │    │analyzer     │   │-builder  │
│        │    │             │   ├──────────┤
│        │    │             │   │kmb-      │
│        │    │             │   │question  │
│        │    │             │   │-builder  │
│        │    │             │   ├──────────┤
│        │    │             │   │kmb-viz   │
│        │    │             │   │-config   │
│        │    │             │   ├──────────┤
│        │    │             │   │kmb-dash  │
│        │    │             │   │-builder  │
│        │    │             │   ├──────────┤
│        │    │             │   │kmb-collec│
│        │    │             │   │-builder  │
└────────┘    └─────────────┘   └──────────┘
                     │
              ┌──────▼──────┐
              │  流程编排    │
              │kmb-migration│
              └─────────────┘
```

---

## 各 Skill 功能介绍

### 1. kmb-metabase (根技能)

**定位**: 共享资源中心，不负责具体执行

**包含**:
- `references/` - API文档、MBQL最佳实践、迁移指南
- `rules/` - 强约束规则
- `space-data/` - 小站离线数据
- `scripts/` - 通用工具脚本

**使用场景**:
```bash
# 搜索 KMB 内容
python3 ~/.claude/skills/kmb-metabase/scripts/search_kmb.py "转化漏斗"

# 查询 Card 数据
python3 ~/.claude/skills/kmb-metabase/scripts/query_card.py 7793 --summary
```

---

### 2. kmb-space-query (数据查询)

**定位**: 获取小站（Tesseract）源数据

**功能**:
- 搜索页面（`search`）
- 查看页面详情（`page`）
- 提取图表 SQL（`sql`）
- 浏览目录树（`tree`）

**使用示例**:
```bash
cd ~/.claude/skills/kmb-space-query

# 搜索页面
python3 scripts/space_sql_mapper.py search "Weekly Data"

# 查看页面详情
python3 scripts/space_sql_mapper.py page 34433

# 提取 SQL
python3 scripts/space_sql_mapper.py sql 41236
```

---

### 3. kmb-sql-analyzer (SQL 分析)

**定位**: SQL 分析与建模设计

**功能**:
- 解析 SQL 结构
- 识别表类型（I表/S表）
- 设计 Model 层
- 输出迁移方案

**使用示例**:
```bash
cd ~/.claude/skills/kmb-sql-analyzer

python3 scripts/analyze_sql.py \
  --sql-file query.sql \
  --output migration_plan.json
```

---

### 4. kmb-collection-builder (Collection 创建)

**定位**: 创建和管理 Collection

**使用示例**:
```bash
# 创建 Collection
curl -X POST "${KMB_API_HOST}/api/collection" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "【P56088】支付弹窗转化",
    "description": "小站 page/56088 迁移",
    "parent_id": 565
  }'
```

---

### 5. kmb-model-builder (Model 创建)

**定位**: 创建 Metabase Model

**使用示例**:
```bash
curl -X POST "${KMB_API_HOST}/api/card" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "model",
    "name": "Model: 用户访问",
    "collection_id": 485,
    "dataset_query": {
      "type": "native",
      "native": {"query": "SELECT ..."},
      "database": 4
    }
  }'
```

---

### 6. kmb-question-builder (Question 创建)

**定位**: 创建 MBQL Question

**使用示例**:
```bash
# 基于 Model 创建 Question
curl -X POST "${KMB_API_HOST}/api/card" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d '{
    "name": "UV 趋势分析",
    "collection_id": 485,
    "dataset_query": {
      "type": "query",
      "query": {
        "source-table": "card__1234",
        "breakout": [["field", "created_date"]],
        "aggregation": [["distinct", ["field", "user_id"]]]
      }
    }
  }'
```

---

### 7. kmb-viz-config (可视化配置)

**定位**: 配置图表可视化

**配置项**:
- 图表类型（line/bar/pie）
- 双轴设置
- 百分比格式
- series_settings

---

### 8. kmb-dashboard-builder (Dashboard 创建)

**定位**: 创建 Dashboard 和配置参数映射

**使用示例**:
```bash
# 创建 Dashboard
curl -X POST "${KMB_API_HOST}/api/dashboard" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d '{
    "name": "支付转化分析",
    "collection_id": 565
  }'

# 添加卡片
curl -X PUT "${KMB_API_HOST}/api/dashboard/123" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d '{
    "dashcards": [{
      "id": -1,
      "card_id": 456,
      "row": 0, "col": 0, "size_x": 12, "size_y": 8
    }]
  }'
```

---

### 9. kmb-migration (迁移流程)

**定位**: 端到端迁移流程编排

**依赖**: kmb-space-query → kmb-sql-analyzer → kmb-model-builder → ...

**使用示例**:
```bash
cd ~/.claude/skills/kmb-migration

python3 scripts/migrate_page.py \
  --page-id 34433 \
  --target-collection 485
```

---

### 10. coohom-revenue-kmb (Revenue 领域)

**定位**: Revenue 业务领域专用 skill

---

## 使用示例

### 示例1: 查询已有 Card

```bash
# 1. 搜索 Card
python3 ~/.claude/skills/kmb-metabase/scripts/search_kmb.py "到期应续"

# 2. 查看概览
python3 ~/.claude/skills/kmb-metabase/scripts/query_card.py 7793 --summary

# 3. 导出数据
python3 ~/.claude/skills/kmb-metabase/scripts/query_card.py 7796 \
  --save-json /tmp/data.json --limit 10000
```

### 示例2: 查看小站页面

```bash
cd ~/.claude/skills/kmb-space-query

# 搜索页面
python3 scripts/space_sql_mapper.py search "支付弹窗"

# 查看页面图表列表
python3 scripts/space_sql_mapper.py page 56088

# 提取 SQL
python3 scripts/space_sql_mapper.py sql 73731
```

---

## 迁移流程完整示例

### 场景: 将小站 page 56088 迁移到 KMB

**Step 1: 获取源数据**
```bash
cd ~/.claude/skills/kmb-space-query
python3 scripts/space_sql_mapper.py page 56088
# 记录 pageName 和 graphList
```

**Step 2: 创建目标 Collection**
```bash
curl -X POST "${KMB_API_HOST}/api/collection" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d '{
    "name": "【P56088】支付弹窗转化",
    "parent_id": 565
  }'
# 记录返回的 collection_id
```

**Step 3: 分析 SQL 并设计 Model**
```bash
cd ~/.claude/skills/kmb-sql-analyzer
python3 scripts/analyze_sql.py \
  --sql-file /tmp/page_56088.sql \
  --output migration_plan.json
```

**Step 4: 创建 Model**
```bash
curl -X POST "${KMB_API_HOST}/api/card" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d @model_payload.json
```

**Step 5: 创建 Questions**
```bash
# 基于 Model 创建多个 Question
curl -X POST "${KMB_API_HOST}/api/card" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d @question_payload.json
```

**Step 6: 创建 Dashboard**
```bash
curl -X POST "${KMB_API_HOST}/api/dashboard" \
  -H "X-API-Key: ${KMB_API_KEY}" \
  -d '{
    "name": "【P56088】支付弹窗转化",
    "collection_id": 566
  }'
```

**Step 7: 验证数据一致性**
```bash
# 对比原 SQL 和 KMB 结果
python3 ~/.claude/skills/kmb-metabase/scripts/query_card.py <card_id> --summary
```

---

## 常见问题

### Q1: API Key 失效怎么办？

重新生成 API Key 并更新环境变量：
```bash
export KMB_API_KEY="new_key_here"
```

### Q2: 如何查看所有可用脚本？

```bash
ls ~/.claude/skills/kmb-*/scripts/*.py
```

### Q3: 技能之间的依赖关系？

参考 `kmb-migration/SKILL.md` 中的架构图和依赖列表。

---

## 参考文档

| 文档 | 路径 |
|------|------|
| API 参考 | `kmb-metabase/references/api-reference.md` |
| MBQL 最佳实践 | `kmb-metabase/references/mbql-best-practices.md` |
| 迁移指南 | `kmb-metabase/references/migration-guide.md` |
| 约束规则 | `kmb-metabase/references/rules/` |

---

*Last updated: 2026-04-03*
