"""
Agent 3：现金流预测
基于历史3个月数据，预测未来3个月收支与储蓄情况
"""

import json
from datetime import date
from dateutil.relativedelta import relativedelta
from config import llm_call, EXPENSE_CATEGORIES


def _next_months(n: int = 3) -> list[str]:
    """从今天起未来 n 个月的 YYYY-MM 列表"""
    today = date.today()
    result = []
    for i in range(1, n + 1):
        d = today + relativedelta(months=i)
        result.append(f"{d.year}-{d.month:02d}")
    return result


class CashflowForecaster:

    def forecast(self, summary: dict, budget: dict) -> dict:
        """预测未来3个月现金流"""
        months_history = summary.get("统计月份", [])
        monthly_data = summary.get("月度汇总", {})
        avg_income = summary.get("月均收入", 15000)
        monthly_avg = summary.get("月均支出", {})
        savings_target = budget.get("月储蓄目标", 3000)
        current_savings = budget.get("当前储蓄余额", 0)

        forecast_months = _next_months(3)

        # 计算各类别趋势（是否持续上升）
        trends = {}
        for cat in EXPENSE_CATEGORIES:
            cat_vals = [abs(monthly_data.get(m, {}).get(cat, 0)) for m in months_history]
            cat_vals = [v for v in cat_vals if v > 0]
            if len(cat_vals) >= 2 and all(cat_vals[i] <= cat_vals[i+1] for i in range(len(cat_vals)-1)):
                trends[cat] = 1.05  # 持续上升，+5%
            else:
                trends[cat] = 1.0

        # 固定支出类别（居住）
        fixed_cats = {"居住"}

        monthly_forecasts = {}
        cumulative_net = 0

        for fm in forecast_months:
            predicted_expenses = {}
            total_expense = 0

            for cat in EXPENSE_CATEGORIES:
                avg = abs(monthly_avg.get(cat, 0))
                if avg == 0:
                    continue
                if cat in fixed_cats:
                    predicted = avg
                else:
                    predicted = round(avg * trends.get(cat, 1.0), 2)
                predicted_expenses[cat] = predicted
                total_expense += predicted

            net = round(avg_income - total_expense, 2)
            cumulative_net += net

            # 置信度
            if len(months_history) >= 3:
                confidence = "高"
            elif len(months_history) == 2:
                confidence = "中"
            else:
                confidence = "低"

            monthly_forecasts[fm] = {
                "预测收入": avg_income,
                "预测支出": predicted_expenses,
                "预测总支出": round(total_expense, 2),
                "预测净结余": net,
                "置信度": confidence
            }

        # 累计3月净结余
        cum_net = round(cumulative_net, 2)
        savings_3m_target = savings_target * 3
        gap = round(savings_3m_target - cum_net, 2)
        can_achieve = cum_net >= savings_3m_target

        return {
            "预测月份": forecast_months,
            "月度预测": monthly_forecasts,
            "三月累计预测净结余": cum_net,
            "是否能达成储蓄目标": can_achieve,
            "达成储蓄目标缺口": max(0, gap),
            "预测基于历史月数": len(months_history)
        }

    def _llm_forecast_narrative(self, forecast: dict, tracking: dict) -> str:
        """将数字预测转化为自然语言"""
        system = """你是个人理财顾问。根据以下财务预测数据，
用简洁口语化的语言描述未来3个月的财务走势。
重点说明：钱够不够花、储蓄目标能否达成、最需要控制哪类支出。不超过150字。"""

        monthly = forecast.get("月度预测", {})
        summary_data = {
            m: {
                "预测净结余": v["预测净结余"],
                "预测总支出": v["预测总支出"]
            }
            for m, v in monthly.items()
        }

        user = f"""预测数据：
月度净结余预测：{summary_data}
三月累计净结余：{forecast['三月累计预测净结余']}元
能否达成储蓄目标：{forecast['是否能达成储蓄目标']}
储蓄缺口：{forecast['达成储蓄目标缺口']}元
当前最大超支类别：{tracking.get('最大超支类别', '无')}"""

        try:
            return llm_call(system, user, temperature=0.5, max_tokens=300)
        except Exception as e:
            return f"预测叙述暂不可用：{e}"
