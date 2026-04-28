"""
Agent 1：交易分类
两步策略：规则预分类（节省API费用）+ LLM 处理剩余
"""

import json
import pandas as pd
from config import llm_call, CATEGORIES


class TransactionClassifier:

    def classify_batch(self, transactions: list[dict]) -> list[dict]:
        """
        步骤1：规则预分类
        步骤2：LLM 批量处理未分类交易
        """
        print(f"  [分类] 共 {len(transactions)} 笔交易")

        classified = []
        unclassified_idx = []

        for i, tx in enumerate(transactions):
            tx = dict(tx)
            category = self._rule_classify(str(tx.get("description", "")))
            if category:
                tx["category"] = category
            else:
                tx["category"] = None
                unclassified_idx.append(i)
            classified.append(tx)

        rule_count = len(transactions) - len(unclassified_idx)
        print(f"    规则分类：{rule_count} 笔（{rule_count/len(transactions)*100:.1f}%）")

        if unclassified_idx:
            unclassified = [
                {"id": i, "description": classified[i].get("description", ""), "amount": classified[i].get("amount", 0)}
                for i in unclassified_idx
            ]
            print(f"    LLM 分类：{len(unclassified)} 笔（一次 API 调用）")
            llm_results = self._llm_classify_batch(unclassified)
            for item in llm_results:
                idx = item.get("id")
                cat = item.get("category", "其他")
                if idx is not None and idx < len(classified):
                    classified[idx]["category"] = cat if cat in CATEGORIES else "其他"

        # 兜底：仍为 None 的设为其他
        for tx in classified:
            if not tx.get("category"):
                tx["category"] = "其他"

        print(f"    完成 OK")
        return classified

    def _rule_classify(self, description: str) -> str | None:
        """关键词匹配，返回分类名或 None"""
        desc_lower = description.lower()
        for category, keywords in CATEGORIES.items():
            for kw in keywords:
                if kw.lower() in desc_lower:
                    return category
        return None

    def _llm_classify_batch(self, unclassified: list[dict]) -> list[dict]:
        """LLM 批量分类未命中关键词的交易"""
        categories_str = "、".join(CATEGORIES.keys())
        system = f"""你是个人财务分类助手。
将以下银行流水逐笔分类为：{categories_str}
只输出 JSON 数组，每项包含 id 和 category 两个字段，不要有任何其他内容。
示例：[{{"id": 0, "category": "餐饮"}}, {{"id": 1, "category": "购物"}}]"""

        user = json.dumps(unclassified, ensure_ascii=False)

        try:
            raw = llm_call(system, user, temperature=0.1)
            # 提取 JSON
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            result = json.loads(raw.strip())
            return result
        except Exception as e:
            print(f"    [警告] LLM分类解析失败: {e}，全部归为其他")
            return [{"id": item["id"], "category": "其他"} for item in unclassified]

    def get_summary(self, classified: list[dict]) -> dict:
        """按分类汇总月度数据"""
        df = pd.DataFrame(classified)
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M").astype(str)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

        months = sorted(df["month"].unique())

        monthly = {}
        for m in months:
            mdf = df[df["month"] == m]
            month_data = {}
            for cat in CATEGORIES.keys():
                cat_total = mdf[mdf["category"] == cat]["amount"].sum()
                if cat_total != 0:
                    month_data[cat] = round(float(cat_total), 2)
            monthly[m] = month_data

        # 三月总计
        totals = {}
        for cat in CATEGORIES.keys():
            total = df[df["category"] == cat]["amount"].sum()
            if total != 0:
                totals[cat] = round(float(total), 2)

        n_months = len(months) if months else 1

        # 月均支出（各类别）
        monthly_avg = {}
        for cat in CATEGORIES.keys():
            avg = totals.get(cat, 0) / n_months
            if avg != 0:
                monthly_avg[cat] = round(avg, 2)

        # 月均收入（正数）
        avg_income = abs(monthly_avg.get("收入", 0))

        # 月均净结余
        total_income = df[df["amount"] > 0]["amount"].sum()
        total_expense = df[df["amount"] < 0]["amount"].sum()
        avg_net = round((total_income + total_expense) / n_months, 2)

        return {
            "月度汇总": monthly,
            "三月总计": totals,
            "月均支出": monthly_avg,
            "月均收入": avg_income,
            "月均净结余": avg_net,
            "统计月数": n_months,
            "统计月份": months
        }
