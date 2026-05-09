import streamlit as st
import pandas as pd
import plotly.express as px
import os
from datetime import datetime

# ================= 核心配置 =================
PROJECT_NAME = "书亦烧仙草"
INITIAL_INVESTMENT = 40000.0  # 初始投资额
DATA_FILE = "shuyi_investment_data.csv" # 本地数据存储文件

st.set_page_config(page_title=f"{PROJECT_NAME} 投资追踪", layout="wide", page_icon="🧋")
st.title(f"🧋 {PROJECT_NAME} - 实体投资回报追踪系统")

# ================= 数据持久化 =================
def load_data():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        df['日期'] = pd.to_datetime(df['日期']).dt.date
        return df.to_dict('records')
    return []

def save_data(records):
    df = pd.DataFrame(records)
    df.to_csv(DATA_FILE, index=False)

if 'records' not in st.session_state:
    st.session_state.records = load_data()

# ================= 左侧控制台：添加记录 =================
with st.sidebar:
    st.header("📝 记录新账目")
    record_date = st.date_input("入账日期", datetime.today())
    record_type = st.selectbox("账目类型", ["分红/收益 (+)", "追加投资/成本 (-)"])
    record_amount = st.number_input("金额 (元)", min_value=0.0, value=5000.0, step=500.0)
    record_note = st.text_input("备注说明 (如：5月营业分红)")
    
    if st.button("💾 确认添加记录", use_container_width=True):
        actual_amount = record_amount if "+" in record_type else -record_amount
        st.session_state.records.append({
            "日期": record_date,
            "类型": "收益" if "+" in record_type else "成本",
            "金额": actual_amount,
            "备注": record_note
        })
        save_data(st.session_state.records) # 保存到CSV
        st.success("账目添加成功并已保存！")
        st.rerun() # 刷新页面更新图表

    st.markdown("---")
    st.caption(f"当前固定初始投资: ¥{INITIAL_INVESTMENT:,.2f}")

# ================= 右侧主界面：数据处理与看板 =================
if st.session_state.records:
    df = pd.DataFrame(st.session_state.records)
    df = df.sort_values("日期").reset_index(drop=True)
    
    # 计算核心财务指标
    total_dividends = df[df["金额"] > 0]["金额"].sum()
    total_additional_cost = abs(df[df["金额"] < 0]["金额"].sum())
    total_cost = INITIAL_INVESTMENT + total_additional_cost
    
    # 顶部 KPI 数据概览
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("总投入成本 (含初始)", f"¥{total_cost:,.2f}")
    col2.metric("累计已收回分红", f"¥{total_dividends:,.2f}")
    
    net_profit = total_dividends - total_cost
    recovery_rate = (total_dividends / total_cost) * 100 if total_cost > 0 else 0
    
    col3.metric("当前净盈亏", f"¥{net_profit:,.2f}", 
                delta="未回本" if net_profit < 0 else "纯盈利!", 
                delta_color="normal" if net_profit >= 0 else "inverse")
    col4.metric("整体回本进度", f"{recovery_rate:.2f}%")

    # 动态进度条
    progress_val = min(recovery_rate / 100.0, 1.0)
    st.progress(progress_val)
    if recovery_rate >= 100:
        st.balloons()
        st.success("🎉 恭喜老板！书亦烧仙草项目已完全回本，正式进入纯利润阶段！")

    # 计算时间序列现金流
    df["累计收益与追加"] = df["金额"].cumsum()
    df["净现金流 (含初始)"] = df["累计收益与追加"] - INITIAL_INVESTMENT

    st.markdown("---")
    
    # 可视化图表
    st.subheader("📈 现金流与回本折线图")
    # 添加初始投资点作为图表起点，使得曲线更连贯
    start_date = df["日期"].min() - pd.Timedelta(days=1)
    chart_df = pd.concat([
        pd.DataFrame([{"日期": start_date, "净现金流 (含初始)": -INITIAL_INVESTMENT, "备注": "初始投资 4W"}]),
        df
    ], ignore_index=True)
    
    fig = px.line(chart_df, x="日期", y="净现金流 (含初始)", markers=True, text="备注")
    fig.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="回本盈亏平衡线 (0轴)")
    fig.update_traces(textposition="top left")
    fig.update_layout(yaxis_title="净现金流 (元)", xaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

    # 详细流水表格
    st.subheader("📋 详细账目流水 (本地 CSV 存储)")
    # 提供一个可交互的 DataFrame 显示
    st.dataframe(df[["日期", "类型", "金额", "备注", "净现金流 (含初始)"]], 
                 use_container_width=True, hide_index=True)

else:
    # 引导状态
    st.info("👈 欢迎使用！请在左侧输入你的第一笔分红或后期支出记录，系统将自动生成专业的财务看板。")
    st.markdown(f"**项目说明**：本系统已锁定初始投资为 **¥{INITIAL_INVESTMENT:,.2f}**，所有后续流水将自动保存在代码同目录的 CSV 文件中。")
