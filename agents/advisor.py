"""
Agent 4：储蓄建议
综合前三个 Agent 结果，生成个性化可执行建议
"""

import json
from config import llm_call


class FinancialAdvisor:

    def advise(self, summary: dict, tracking: dict, forecast: dict, budget: dict = None) -> dict:
        """综合所有数据，生成四维度建议"""
        if budget is None:
            budget = {}

        all_data = {
            "summary": summary,
            "tracking": tracking,
            "forecast": forecast,
            "budget": budget
        }

        advice = self._generate_advice(summary, tracking, forecast, budget)

        # EMI/分期检测
        emi_insight = self._generate_emi_insight(
            summary.get("_classified_transactions", [])
        )
        if emi_insight:
            advice["分期贷款提示"] = emi_insight

        return advice

    def _generate_advice(self, summary: dict, tracking: dict, forecast: dict, budget: dict) -> dict:
        system = """你是一位专业且接地气的个人理财顾问，擅长给普通上班族提供实用建议。
根据用户的实际财务数据，生成以下四个维度的建议：

1. 立即行动（本月能做的1-2件事，有具体金额）
2. 节流重点（最值得削减的消费类别，说明原因和建议削减金额）
3. 储蓄策略（如何达成储蓄目标，是否建议自动转账）
4. 风险提示（紧急备用金是否充足，当前财务健康风险）

语言要求：
- 口语化，像朋友聊天而非银行客服
- 每条建议必须有具体数字
- 不说废话，不讲大道理
- 总字数不超过400字

只输出 JSON，格式如下（不要有其他内容）：
{
  "立即行动": ["具体行动1", "具体行动2"],
  "节流重点": {"类别": "xxx", "建议削减": 数字, "理由": "xxx"},
  "储蓄策略": "xxx",
  "风险提示": "xxx",
  "财务健康评分": 数字,
  "评分说明": "xxx"
}"""

        # 计算月均支出（负数求和绝对值）
        avg_net = summary.get("月均净结余", 0)
        avg_income = summary.get("月均收入", 15000)
        avg_expense = avg_income - avg_net

        user = f"""我的财务数据摘要：
- 月均收入：{avg_income} 元
- 月均支出：{avg_expense:.0f} 元
- 月均净结余：{avg_net:.0f} 元
- 储蓄目标：{budget.get('月储蓄目标', 3000)} 元/月
- 紧急备用金目标：{budget.get('紧急备用金目标', 45000)} 元
- 储蓄达成率：{tracking.get('储蓄达成率', 'N/A')}
- 最大超支类别：{tracking.get('最大超支类别', '无')}
- 超支详情：{json.dumps({k: {'预算': v['预算'], '实际': v['月均实际'], '状态': v['状态']} for k, v in tracking.get('类别分析', {}).items()}, ensure_ascii=False)}
- 未来3月预测净结余：{forecast.get('三月累计预测净结余', 0)} 元
- 能否达成储蓄目标：{forecast.get('是否能达成储蓄目标', False)}
- 储蓄缺口：{forecast.get('达成储蓄目标缺口', 0)} 元"""

        try:
            raw = llm_call(system, user, temperature=0.4, max_tokens=1000)
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            result = json.loads(raw.strip())
            # 确保字段完整
            defaults = {
                "立即行动": ["本月起减少非必要支出200元", "开通自动储蓄每月1000元"],
                "节流重点": {"类别": tracking.get("最大超支类别", "其他"), "建议削减": 200, "理由": "该类别持续超支"},
                "储蓄策略": "建议设置工资到账自动转入储蓄账户",
                "风险提示": "建议建立3-6个月紧急备用金",
                "财务健康评分": 60,
                "评分说明": "收支基本平衡，还有改善空间"
            }
            for k, v in defaults.items():
                if k not in result:
                    result[k] = v
            return result
        except Exception as e:
            print(f"  [警告] 建议生成解析失败: {e}")
            return {
                "立即行动": ["控制娱乐支出，本月目标不超过500元", "设置每月自动转账到储蓄账户1500元"],
                "节流重点": {"类别": tracking.get("最大超支类别", "购物"), "建议削减": 300, "理由": "该类别连续超预算"},
                "储蓄策略": "建议工资到账后立即转入储蓄账户，先存钱后消费",
                "风险提示": "紧急备用金不足，建议优先积累至少3个月生活费",
                "财务健康评分": 65,
                "评分说明": "有超支情况，储蓄达成率偏低，需调整消费习惯"
            }

    def _generate_emi_insight(self, transactions: list) -> str | None:
        """检测疑似分期/贷款还款交易"""
        emi_keywords = ["花呗", "白条", "分期", "还款", "信用卡还款", "贷款"]
        emi_txs = [
            tx for tx in transactions
            if any(kw in str(tx.get("description", "")) for kw in emi_keywords)
        ]

        if not emi_txs:
            return None

        total_emi = sum(abs(float(tx.get("amount", 0))) for tx in emi_txs)
        avg_income = 15000  # 默认，实际应从summary获取

        system = """你是个人财务顾问，评估用户的负债健康程度。
月还款额占收入比例超过30%有风险，超过50%非常危险。
给出简短评价，不超过60字，口语化。"""

        user = f"""检测到疑似分期/还款交易：
{[tx.get('description') for tx in emi_txs[:5]]}
月均还款总额：约{total_emi/3:.0f}元（基于3个月数据）
月均收入：约{avg_income}元
还款收入比：{total_emi/3/avg_income*100:.1f}%"""

        try:
            return llm_call(system, user, temperature=0.3, max_tokens=150)
        except Exception:
            return None
