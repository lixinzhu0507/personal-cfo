"""
Streamlit Web UI
启动：streamlit run app.py
"""

import os
import sys
import json
import tempfile

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline import PersonalCFOPipeline
from config import EXPENSE_CATEGORIES

# ── 页面配置 ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="个人CFO - AI财务顾问",
    page_icon="💰",
    layout="wide"
)

st.title("💰 个人CFO · AI多Agent理财系统")
st.caption("由 DeepSeek 驱动的四Agent财务分析管线")

# ── 侧边栏 ────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ 配置")

    st.subheader("📁 数据源")
    use_demo = st.checkbox("使用内置模拟数据", value=True)
    uploaded_file = None
    if not use_demo:
        uploaded_file = st.file_uploader("上传银行流水 CSV", type=["csv"])
        st.caption("支持格式：date, description, amount, type")

    st.subheader("📋 预算设置（元/月）")
    income_budget = st.number_input("月收入预算", value=15000, step=500)
    savings_goal = st.number_input("月储蓄目标", value=3000, step=100)
    emergency_fund = st.number_input("紧急备用金目标", value=45000, step=1000)
    current_savings = st.number_input("当前储蓄余额", value=0, step=500)

    st.markdown("**各类别月预算**")
    cat_budgets = {}
    defaults = {"餐饮": 2000, "交通": 800, "购物": 1500, "娱乐": 500,
                "医疗": 300, "教育": 500, "居住": 3000, "人情往来": 500, "其他": 500}
    cols = st.columns(2)
    for i, cat in enumerate(EXPENSE_CATEGORIES):
        with cols[i % 2]:
            cat_budgets[cat] = st.number_input(cat, value=defaults.get(cat, 300), step=100, key=f"budget_{cat}")

    run_btn = st.button("🚀 开始分析", type="primary", use_container_width=True)

# ── 主区域 ────────────────────────────────────────────────────────
if "report" not in st.session_state:
    st.session_state.report = None

if run_btn:
    # 构建预算配置
    budget_data = {
        "月收入预算": income_budget,
        "月支出预算": cat_budgets,
        "月储蓄目标": savings_goal,
        "紧急备用金目标": emergency_fund,
        "当前储蓄余额": current_savings
    }

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # 临时写预算文件
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as bf:
        json.dump(budget_data, bf, ensure_ascii=False)
        budget_tmp = bf.name

    # 确定CSV路径
    if use_demo:
        csv_path = os.path.join(base_dir, "data", "sample_transactions.csv")
    elif uploaded_file:
        with tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False) as cf:
            cf.write(uploaded_file.getvalue())
            csv_path = cf.name
    else:
        st.error("请上传 CSV 文件或勾选「使用内置模拟数据」")
        st.stop()

    with st.spinner("AI正在分析您的财务数据，约需30秒..."):
        try:
            pipeline = PersonalCFOPipeline()
            report = pipeline.run(csv_path, budget_tmp, output_dir=os.path.join(base_dir, "reports"))
            st.session_state.report = report
            st.success("分析完成！")
        except Exception as e:
            st.error(f"分析失败：{e}")
            st.exception(e)
        finally:
            os.unlink(budget_tmp)
            if not use_demo and uploaded_file and os.path.exists(csv_path):
                os.unlink(csv_path)

# ── 报告展示 ──────────────────────────────────────────────────────
report = st.session_state.report
if report is None:
    st.info("👈 请在左侧配置参数后点击「开始分析」")
    st.stop()

summary = report.get("_summary", {})
tracking = report.get("预算追踪", {})
forecast = report.get("现金流预测", {})
advice = report.get("AI建议", {})
budget_cfg = report.get("_budget", {})

tab1, tab2, tab3, tab4 = st.tabs(["📊 收支总览", "📋 预算追踪", "🔮 现金流预测", "🤖 AI建议"])

# ── Tab 1：收支总览 ───────────────────────────────────────────────
with tab1:
    overview = report.get("收支总览", {})
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("月均收入", f"¥{overview.get('月均收入', 0):,.0f}")
    c2.metric("月均支出", f"¥{overview.get('月均支出', 0):,.0f}")
    c3.metric("月均净结余", f"¥{overview.get('月均净结余', 0):,.0f}")
    c4.metric("储蓄达成率", overview.get("储蓄达成率", "N/A"))

    st.divider()

    monthly_data = summary.get("月度汇总", {})
    months = sorted(monthly_data.keys())

    if months:
        st.subheader("月度收支柱状图")
        bar_df_data = []
        for m in months:
            md = monthly_data.get(m, {})
            income = sum(v for v in md.values() if v > 0)
            expense = abs(sum(v for v in md.values() if v < 0))
            net = income - expense
            bar_df_data.append({"月份": m, "收入": income, "支出": expense, "净结余": net})

        bar_df = pd.DataFrame(bar_df_data).set_index("月份")
        st.bar_chart(bar_df)

    st.subheader("分类支出占比（三月合计）")
    totals = summary.get("三月总计", {})
    pie_data = {cat: abs(totals.get(cat, 0)) for cat in EXPENSE_CATEGORIES if totals.get(cat, 0) < 0}
    if pie_data:
        pie_df = pd.DataFrame(list(pie_data.items()), columns=["类别", "金额"]).set_index("类别")
        st.bar_chart(pie_df)

# ── Tab 2：预算追踪 ───────────────────────────────────────────────
with tab2:
    cat_analysis = tracking.get("类别分析", {})

    col_a, col_b, col_c = st.columns(3)
    col_a.metric("总体状态", tracking.get("总体状态", "N/A"))
    col_b.metric("储蓄达成率", tracking.get("储蓄达成率", "N/A"))
    col_c.metric("最大超支类别", tracking.get("最大超支类别", "无"))

    st.divider()
    st.subheader("各类别预算执行情况")

    for cat in EXPENSE_CATEGORIES:
        if cat not in cat_analysis:
            continue
        data = cat_analysis[cat]
        budget_val = data["预算"]
        actual = data["月均实际"]
        status = data["状态"]
        pct_str = data["超支比例"]

        ratio = min(actual / max(budget_val, 1), 2.0)
        color = "normal" if status == "节余" else ("inverse" if float(pct_str.replace("%","")) > 20 else "off")

        with st.expander(f"{cat}  {actual:,.0f}元 / {budget_val:,}元  [{status}]", expanded=True):
            st.progress(min(ratio, 1.0))
            c1, c2, c3 = st.columns(3)
            c1.metric("月均实际", f"¥{actual:,.0f}")
            c2.metric("预算", f"¥{budget_val:,}")
            delta_val = actual - budget_val
            c3.metric("差额", f"¥{abs(delta_val):,.0f}", delta=f"{'超支' if delta_val > 0 else '节余'}{pct_str}")

    if report.get("消费规律"):
        st.divider()
        st.subheader("💡 消费规律分析")
        st.info(report["消费规律"])

# ── Tab 3：现金流预测 ──────────────────────────────────────────────
with tab3:
    forecast_months = forecast.get("预测月份", [])
    monthly_forecasts = forecast.get("月度预测", {})

    col1, col2 = st.columns(2)
    col1.metric("三月累计预测净结余", f"¥{forecast.get('三月累计预测净结余', 0):,.0f}")
    achieved = forecast.get("是否能达成储蓄目标", False)
    col2.metric("能否达成储蓄目标", "✅ 能" if achieved else "❌ 不能",
                delta=f"缺口 ¥{forecast.get('达成储蓄目标缺口', 0):,.0f}" if not achieved else None)

    st.divider()

    # 历史 + 预测折线图
    st.subheader("净结余趋势（历史 + 预测）")
    line_data = {}

    # 历史数据
    for m in sorted(summary.get("月度汇总", {}).keys()):
        md = summary["月度汇总"][m]
        income = sum(v for v in md.values() if v > 0)
        expense = sum(v for v in md.values() if v < 0)
        line_data[m] = {"历史净结余": income + expense, "预测净结余": None}

    # 预测数据
    for m in forecast_months:
        net = monthly_forecasts.get(m, {}).get("预测净结余", 0)
        if m in line_data:
            line_data[m]["预测净结余"] = net
        else:
            line_data[m] = {"历史净结余": None, "预测净结余": net}

    line_df = pd.DataFrame.from_dict(line_data, orient="index").sort_index()
    st.line_chart(line_df)

    st.subheader("月度预测明细")
    for m in forecast_months:
        mf = monthly_forecasts.get(m, {})
        with st.expander(f"{m}  预测净结余 ¥{mf.get('预测净结余', 0):,.0f}  [置信度：{mf.get('置信度', 'N/A')}]"):
            mf_expenses = mf.get("预测支出", {})
            exp_df = pd.DataFrame(
                [(cat, val) for cat, val in mf_expenses.items()],
                columns=["类别", "预测支出(元)"]
            ).set_index("类别")
            col_a, col_b = st.columns(2)
            col_a.dataframe(exp_df)
            col_b.metric("预测总支出", f"¥{mf.get('预测总支出', 0):,.0f}")
            col_b.metric("预测收入", f"¥{mf.get('预测收入', 0):,.0f}")
            col_b.metric("预测净结余", f"¥{mf.get('预测净结余', 0):,.0f}")

    if report.get("预测叙述"):
        st.divider()
        st.info(report["预测叙述"])

# ── Tab 4：AI建议 ─────────────────────────────────────────────────
with tab4:
    # 财务健康评分
    score = advice.get("财务健康评分", 0)
    score_color = "green" if score >= 75 else ("orange" if score >= 55 else "red")

    st.subheader("财务健康评分")
    col_s1, col_s2 = st.columns([1, 2])
    with col_s1:
        st.metric("综合评分", f"{score} / 100")
        st.progress(score / 100)
    with col_s2:
        st.write(advice.get("评分说明", ""))

    st.divider()

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("⚡ 立即行动")
        for action in advice.get("立即行动", []):
            st.success(f"✅ {action}")

        st.subheader("✂️ 节流重点")
        key_cut = advice.get("节流重点", {})
        if key_cut:
            with st.container(border=True):
                st.markdown(f"**重点类别：{key_cut.get('类别', '')}**")
                st.write(key_cut.get("理由", ""))
                st.metric("建议每月削减", f"¥{key_cut.get('建议削减', 0)}")

    with c2:
        st.subheader("💰 储蓄策略")
        st.info(advice.get("储蓄策略", ""))

        st.subheader("⚠️ 风险提示")
        st.warning(advice.get("风险提示", ""))

        if advice.get("分期贷款提示"):
            st.subheader("💳 分期/贷款评估")
            st.error(advice["分期贷款提示"])

    st.divider()
    st.subheader("📄 完整报告（JSON）")
    with st.expander("展开查看原始数据"):
        report_display = {k: v for k, v in report.items() if not k.startswith("_")}
        st.json(report_display)
