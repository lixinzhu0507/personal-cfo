# 个人CFO · AI多Agent理财系统

由 DeepSeek 驱动的四Agent财务分析管线，帮你分析银行流水、追踪预算、预测现金流并给出个性化理财建议。

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key

# 演示模式（使用内置模拟数据）
python main.py --demo

# 分析真实账单
python main.py --csv 你的账单.csv

# 启动 Web UI
streamlit run app.py
```

## 支持的 CSV 格式

**标准格式（推荐）**
```
date,description,amount,type
2024-11-01,11月工资,15000.00,income
2024-11-03,美团外卖,-45.00,expense
```

**也支持：** 招商银行、支付宝、微信支付账单（自动映射列名）

## 四个 Agent

| Agent | 职责 | LLM调用 |
|-------|------|---------|
| Agent 1 | 交易分类（规则+LLM两步） | 1次（批量） |
| Agent 2 | 预算追踪 + 规律识别 | 1次 |
| Agent 3 | 未来3月现金流预测 | 1次 |
| Agent 4 | 个性化储蓄建议 | 1-2次 |

全流程约 4-5 次 LLM 调用，DeepSeek 费用约 ¥0.05

## 预算配置

编辑 `data/budget_config.json` 修改各类别月预算，或在 Web UI 侧边栏实时调整。
