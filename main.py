import streamlit as st
from crawler import crawl_jobs
from data_processor import process_data
from visualizer import create_visualizations
from utils import setup_directories
import pandas as pd
import time

# 页面设置
st.set_page_config(
    page_title="招聘（校招）数据分析平台",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    /* 主容器样式 */
    .main {
        background-color: #f8f9fa;
    }

    /* 标题样式 */
    .title {
        color: #2c3e50;
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 1rem;
    }

    /* 卡片样式 */
    .card {
        background-color: white;
        border-radius: 10px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 1.5rem;
    }

    /* 按钮样式 */
    .stButton>button {
        background-color: #4CAF50;
        color: white;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: bold;
        border: none;
        transition: all 0.3s;
    }

    .stButton>button:hover {
        background-color: #45a049;
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }

    /* 输入框样式 */
    .stTextInput>div>div>input {
        border-radius: 8px;
        padding: 0.5rem 1rem;
        border: 1px solid #ddd;
    }

    /* 侧边栏样式 */
    .sidebar .sidebar-content {
        background-color: #2c3e50;
        color: white;
    }

    /* 表格样式 */
    .stDataFrame {
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }

    /* 图表容器样式 */
    .stPlotlyChart, .stPyplot {
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        background-color: white;
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# 初始化目录
setup_directories()

# 侧边栏 - 控制面板
with st.sidebar:
    st.title("🔍 控制面板")
    st.markdown("---")

    # 职位搜索
    job_keyword = st.text_input("输入职位名称", placeholder="如: 软件工程师")

    # 爬取按钮
    if st.button("开始数据分析", key="analyze_btn"):
        with st.spinner("正在从实习僧校招平台获取数据..."):
            raw_df = crawl_jobs(job_keyword)

            if not raw_df.empty:
                # 数据处理
                processed_df = process_data(raw_df)

                # 保存处理后的数据
                processed_file = f"data/processed/{job_keyword or 'all'}_processed.csv"
                processed_df.to_csv(processed_file, index=False)

                # 将数据存入session state
                st.session_state.processed_df = processed_df

                # 显示成功消息
                st.success("数据分析完成!")

# 主页面内容
st.title("📈 招聘（校招）数据分析平台")
st.markdown("""
<div class="card">
    <h3>使用说明</h3>
    <ol>
        <li>在左侧边栏输入要分析的职位名称</li>
        <li>点击 <strong>开始数据分析</strong> 按钮</li>
        <li>系统将自动从实习僧校招平台抓取数据</li>
        <li>分析结果将以可视化图表形式展示</li>
    </ol>
    <p><small>注意：本平台仅用于教育目的，数据分析结果仅供参考</small></p>
</div>
""", unsafe_allow_html=True)


if 'processed_df' in st.session_state:
    st.markdown("---")
    st.subheader("📋 职位数据表格")
    st.dataframe(
        st.session_state.processed_df,
        height=500,
        width='stretch'
    )

    # 数据分析可视化
    create_visualizations(st.session_state.processed_df)
# 页面底部信息
st.markdown("---")
st.caption("© 2025 招聘（校招）数据分析平台 | 使用Python & Streamlit构建 | 数据来自实习僧校招平台 | by YUXIAN")