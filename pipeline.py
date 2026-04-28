"""
主流程：四个 Agent 串联
"""

import json
import os
import sys
from datetime import datetime

import pandas as pd

# 确保 agents 可被导入
sys.path.insert(0, os.path.dirname(__file__))

from agents.transaction_classifier import TransactionClassifier
from agents.budget_tracker import BudgetTracker
from agents.cashflow_forecaster import CashflowForecaster
from agents.advisor import FinancialAdvisor
from config import EXPENSE_CATEGORIES


class PersonalCFOPipeline:

    def __init__(self):
        self.classifier = TransactionClassifier()
        self.tracker = BudgetTracker()
        self.forecaster = CashflowForecaster()
        self.advisor = FinancialAdvisor()

    def run(self, csv_path: str, budget_path: str, output_dir: str = "./reports") -> dict:
        print("\n══════════════════════════════════════")
        print("  个人CFO系统（DeepSeek 驱动）")
        print("══════════════════════════════════════")

        # 读取数据
        transactions = self._load_csv(csv_path)
        budget = json.loads(open(budget_path, encoding="utf-8").read())

        print(f"  读取账单：{len(transactions)} 笔交易")

        # ── Agent 1 ──
        print("\n[Agent 1] 交易分类...")
        classified = self.classifier.classify_batch(transactions)
        summary = self.classifier.get_summary(classified)
        summary["_classified_transactions"] = classified  # 供 Agent 4 EMI检测用
        print(f"  ✓ {len(classified)} 笔交易分类完成")
        print(f"  ✓ 月均收入：¥{summary['月均收入']:,.0f}  月均净结余：¥{summary['月均净结余']:,.0f}")

        # ── Agent 2 ──
        print("\n[Agent 2] 预算追踪...")
        tracking = self.tracker.track(summary, budget)
        pattern_text = self.tracker._llm_analyze_patterns(tracking)
        print(f"  ✓ 总体状态：{tracking['总体状态']}")
        print(f"  ✓ 储蓄达成率：{tracking['储蓄达成率']}")

        # ── Agent 3 ──
        print("\n[Agent 3] 现金流预测...")
        forecast = self.forecaster.forecast(summary, budget)
        forecast_text = self.forecaster._llm_forecast_narrative(forecast, tracking)
        print(f"  ✓ 未来3月预测净结余：¥{forecast['三月累计预测净结余']:,.0f}")

        # ── Agent 4 ──
        print("\n[Agent 4] 生成建议...")
        advice = self.advisor.advise(summary, tracking, forecast, budget)
        print(f"  ✓ 财务健康评分：{advice.get('财务健康评分', 'N/A')}/100")

        # 汇总报告
        report = self._compile_report(summary, tracking, pattern_text, forecast, forecast_text, advice, budget)

        # 打印报告
        self._print_report(report)

        # 保存报告
        os.makedirs(output_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(output_dir, f"report_{ts}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            # 移除内部使用字段
            report_save = {k: v for k, v in report.items() if not k.startswith("_")}
            json.dump(report_save, f, ensure_ascii=False, indent=2)
        print(f"\n  报告已保存：{out_path}")

        return report

    def _load_csv(self, csv_path: str) -> list[dict]:
        """兼容多种银行账单格式"""
        df = pd.read_csv(csv_path, encoding="utf-8")

        # 列名映射
        col_map = {
            # 招商银行
            "交易日期": "date", "交易金额": "amount", "交易摘要": "description",
            # 支付宝
            "交易时间": "date", "金额": "amount", "商品说明": "description",
            # 微信支付
            "金额(元)": "amount", "商品": "description",
            # 通用
            "时间": "date", "备注": "description", "摘要": "description"
        }

        df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

        required = {"date", "amount", "description"}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(f"CSV 缺少必要列：{missing}，当前列：{list(df.columns)}")

        # type 列不存在则根据金额正负推断
        if "type" not in df.columns:
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            df["type"] = df["amount"].apply(lambda x: "income" if x > 0 else "expense")

        return df.to_dict("records")

    def _compile_report(self, summary, tracking, pattern_text, forecast, forecast_text, advice, budget) -> dict:
        return {
            "生成时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "数据周期": f"{summary['统计月份'][0]} 至 {summary['统计月份'][-1]}" if summary.get("统计月份") else "N/A",
            "收支总览": {
                "月均收入": summary["月均收入"],
                "月均支出": round(summary["月均收入"] - summary["月均净结余"], 2),
                "月均净结余": summary["月均净结余"],
                "储蓄达成率": tracking["储蓄达成率"]
            },
            "分类消费": {
                cat: {
                    "月均实际": tracking["类别分析"].get(cat, {}).get("月均实际", 0),
                    "预算": tracking["类别分析"].get(cat, {}).get("预算", 0),
                    "状态": tracking["类别分析"].get(cat, {}).get("状态", "达标"),
                    "超支比例": tracking["类别分析"].get(cat, {}).get("超支比例", "0.0%")
                }
                for cat in EXPENSE_CATEGORIES
                if cat in tracking.get("类别分析", {})
            },
            "月度汇总": summary["月度汇总"],
            "预算追踪": tracking,
            "消费规律": pattern_text,
            "现金流预测": forecast,
            "预测叙述": forecast_text,
            "AI建议": advice,
            "_summary": summary,
            "_budget": budget
        }

    def _print_report(self, report: dict):
        advice = report.get("AI建议", {})
        forecast = report.get("现金流预测", {})
        overview = report.get("收支总览", {})

        print("\n")
        print("══════════════════════════════════════════════════════")
        print("  个人财务健康报告")
        print(f"  生成时间：{report['生成时间']} | 数据周期：{report['数据周期']}")
        print("══════════════════════════════════════════════════════")

        print(f"\n📊 收支总览（月均）")
        print(f"  收入：¥{overview['月均收入']:,.0f}  支出：¥{overview['月均支出']:,.0f}  净结余：¥{overview['月均净结余']:,.0f}")
        print(f"  储蓄目标达成率：{overview['储蓄达成率']}")

        print(f"\n📂 分类消费 vs 预算")
        for cat, data in report.get("分类消费", {}).items():
            actual = data["月均实际"]
            budget_val = data["预算"]
            status = data["状态"]
            pct_str = data["超支比例"]
            bar_fill = min(int(actual / max(budget_val, 1) * 10), 12)
            bar = "█" * bar_fill + "░" * max(0, 10 - bar_fill)
            icon = "❌" if status == "超支" and float(pct_str.replace("%","")) > 20 else ("⚠️" if status == "超支" else "✅")
            print(f"  {cat:<6} {bar}  ¥{actual:,.0f} / ¥{budget_val:,}  {pct_str} {icon}")

        print(f"\n💡 消费规律")
        print(f"  {report.get('消费规律', '')}")

        print(f"\n🔮 未来3个月预测")
        for m in forecast.get("预测月份", []):
            net = forecast.get("月度预测", {}).get(m, {}).get("预测净结余", 0)
            print(f"  {m}：预计结余 ¥{net:,.0f}")
        print(f"  {report.get('预测叙述', '')}")

        print(f"\n✅ 个性化建议")
        actions = advice.get("立即行动", [])
        if actions:
            print(f"  立即行动：")
            for a in actions:
                print(f"  · {a}")

        key_cut = advice.get("节流重点", {})
        if key_cut:
            print(f"\n  节流重点：{key_cut.get('类别', '')}")
            print(f"  · {key_cut.get('理由', '')}")
            print(f"  · 建议每月减少：¥{key_cut.get('建议削减', 0)}")

        print(f"\n  储蓄策略：{advice.get('储蓄策略', '')}")
        print(f"\n  ⚠️  风险提示：{advice.get('风险提示', '')}")

        score = advice.get("财务健康评分", "N/A")
        print(f"\n  财务健康评分：{score}/100")
        print(f"  {advice.get('评分说明', '')}")
        print("══════════════════════════════════════════════════════\n")
