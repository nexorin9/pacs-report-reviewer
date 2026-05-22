# PACS影像报告Code Review系统

将Git代码评审模式引入PACS影像报告。高年资影像医师对低年资报告发起结构化评审，检测漏诊模式并量化评审价值。

## 项目概述

PACS影像报告Code Review系统是一套用于医学影像报告质量控制的工具。它模拟软件工程中的Code Review流程，帮助影像科实现结构化的报告评审工作，发现漏诊模式并量化评审价值。

## 核心功能

- **报告Diff视图**：初报与修订版并排对比，高亮差异行
- **漏诊率统计**：按医师、科室、检查类型多维度分析
- **评审工作流**：Pending → InReview → Adopted/Rejected 状态机
- **CLI+Web双触点**：命令行工具和Web可视化界面

## 技术栈

- **Python**：核心引擎（数据适配、Diff引擎、评审工作流、统计报表）
- **TypeScript/Node.js**：Web可视化服务和前端

## 核心模块

### 1. 数据适配层（src/data_adapter/）
- 报告数据模型（PACSReport、ReviewSession、ReviewAnnotation）
- JSON/CSV数据加载
- 字段标准化

### 2. Diff引擎（src/diff_engine/）
- Word-level diff算法
- 段落对齐（描述段落、诊断结论）
- 差异分类（新增发现、删除发现、结论修正、数据修正）

### 3. 评审工作流（src/review_workflow/）
- 评审状态机
- ReviewSession管理
- 评审意见结构化

### 4. 统计报表（src/statistics/）
- 漏诊率统计（RevisionRate）
- 采纳率统计（AdoptionRate）
- 评审价值量化

### 5. CLI工具（cli/）
- `pr list`：列出待评审报告
- `pr diff <report_id>`：查看diff
- `pr review <report_id>`：提交评审
- `pr stats`：查看统计报表
- `pr export`：导出CSV/JSON

### 6. Web服务（web/）
- TypeScript/Express API服务
- 报告列表和详情页
- 统计看板

## 目录结构

```
pacs-report-reviewer/
├── src/                    # Python核心模块
│   ├── data_adapter/       # 数据适配层
│   ├── diff_engine/        # Diff引擎
│   ├── review_workflow/    # 评审工作流
│   ├── statistics/         # 统计报表
│   └── web/                # HTML生成器
├── cli/                    # CLI命令
├── web/                    # TypeScript Web服务
├── data/                   # 数据和模拟数据生成
├── templates/              # Jinja2模板
└── tests/                  # 单元测试
```

## 安装

```bash
# Python依赖
pip install -r requirements.txt

# Node.js依赖（Web服务）
cd web && npm install
```

## 使用示例

```bash
# 生成模拟数据
python data/cli.py generate --count 100 --scenario default

# 列出待评审报告
python -m cli.main list

# 查看报告Diff
python -m cli.main diff RPT001

# 查看统计报表
python -m cli.main stats

# 导出HTML报告
python -m cli.main export-html --type diff --output-dir output/
```

## 数据说明

模拟数据覆盖多种漏诊场景：
- 遗漏描述（描述遗漏关键发现）
- 描述与结论矛盾（描述与诊断结论不一致）
- 测量数据偏差（数值描述偏差）
- 正常变异误报为异常

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |