"""
Agent 2：预算追踪
将实际消费与预算对比，识别超支类别，并用 LLM 识别深层消费规律
"""

from config import llm_call, EXPENSE_CATEGORIES


class BudgetTracker:

    def track(self, summary: dict, budget: dict) -> dict:
        """逐类别对比实际月均 vs 预算"""
        budget_detail = budget.get("月支出预算", {})
        savings_target = budget.get("月储蓄目标", 3000)
        monthly_avg = summary.get("月均支出", {})
        monthly_data = summary.get("月度汇总", {})
        months = summary.get("统计月份", [])

        category_analysis = {}
        total_budget = 0
        total_actual = 0

        for cat in EXPENSE_CATEGORIES:
            b = budget_detail.get(cat, 0)
            # 月均实际（支出为负数，取绝对值）
            actual_avg = abs(monthly_avg.get(cat, 0))

            total_budget += b
            total_actual += actual_avg

            if b == 0 and actual_avg == 0:
                continue

            diff = actual_avg - b  # 正数=超支，负数=节余
            pct = (diff / b * 100) if b > 0 else 0

            # 连续超支月数
            consecutive = 0
            for m in months:
                m_actual = abs(monthly_data.get(m, {}).get(cat, 0))
                if m_actual > b:
                    consecutive += 1
                else:
                    consecutive = 0  # 重置（取最近连续）

            if diff > 0:
                status = "超支"
            elif diff < -b * 0.05:
                status = "节余"
            else:
                status = "达标"

            category_analysis[cat] = {
                "预算": b,
                "月均实际": round(actual_avg, 2),
                "超支金额": round(diff, 2),
                "超支比例": f"{pct:.1f}%",
                "连续超支月数": consecutive,
                "状态": status
            }

        # 储蓄达成率
        avg_net = summary.get("月均净结余", 0)
        savings_rate = (avg_net / savings_target * 100) if savings_target > 0 else 0

        # 最大超支类别
        overspend = {cat: v["超支金额"] for cat, v in category_analysis.items() if v["状态"] == "超支"}
        max_overspend_cat = max(overspend, key=overspend.get) if overspend else "无"

        # 节余类别
        surplus_cats = [cat for cat, v in category_analysis.items() if v["状态"] == "节余"]

        # 总体状态
        total_overspend = total_actual - total_budget
        if total_overspend > total_budget * 0.1:
            overall = "支出超预算"
        elif total_overspend > 0:
            overall = "基本达标"
        else:
            overall = "表现良好"

        return {
            "类别分析": category_analysis,
            "储蓄达成率": f"{savings_rate:.1f}%",
            "月均实际储蓄": round(avg_net, 2),
            "最大超支类别": max_overspend_cat,
            "节余类别": surplus_cats,
            "总体状态": overall,
            "总预算": total_budget,
            "总实际支出": round(total_actual, 2)
        }

    def _llm_analyze_patterns(self, tracking_result: dict) -> str:
        """用 LLM 分析预算执行中的深层规律"""
        system = """你是个人财务顾问。分析以下预算执行数据，
识别消费行为模式（如：月底集中消费、节假日超支、某类支出持续偏高等）。
用2-3句话描述最重要的发现，语言口语化，不超过100字。"""

        # 精简数据减少token
        simplified = {
            cat: {
                "预算": v["预算"],
                "实际": v["月均实际"],
                "状态": v["状态"],
                "超支比例": v["超支比例"],
                "连续超支月数": v["连续超支月数"]
            }
            for cat, v in tracking_result.get("类别分析", {}).items()
        }

        user = f"""预算执行数据：{simplified}
总体状态：{tracking_result.get('总体状态')}
储蓄达成率：{tracking_result.get('储蓄达成率')}"""

        try:
            return llm_call(system, user, temperature=0.5, max_tokens=200)
        except Exception as e:
            return f"消费规律分析暂不可用：{e}"
