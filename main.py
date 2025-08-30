import streamlit as st
from crawler import crawl_jobs, crawl_global_data
from data_processor import process_data
from visualizer import create_visualizations, create_global_visualizations
from utils import setup_directories
import pandas as pd
import time
from ai_analyzer import integrate_ai_features
import datetime

# 页面设置
st.set_page_config(
    page_title="招聘（校招）数据分析平台",
    page_icon=":star2:",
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

    /* 全局分析按钮样式 */
    .global-btn {
        background-color: #FF6B35 !important;
    }

    .global-btn:hover {
        background-color: #E85D31 !important;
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

    # 分析模式选择
    analysis_mode = st.radio(
        "选择分析模式:",
        ["关键词分析", "全局数据分析"],
        help="关键词分析：针对特定职位进行分析；全局数据分析：获取平台所有职位进行横向对比"
    )

    st.markdown("---")

    if analysis_mode == "关键词分析":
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
                    st.session_state.analysis_mode = "keyword"

                    # 显示成功消息
                    st.success("数据分析完成!")

    else:  # 全局数据分析
        st.info("全局分析将抓取平台所有职位数据，进行横向对比分析")

        # 添加最大爬取页数控制
        st.markdown("---")
        st.subheader("⚙️ 爬取设置")

        max_pages = st.slider(
            "最大爬取页数（获取的数据越多，分析结果越客观）",
            min_value=70,
            max_value=700,
            value=130,
            step=30,
            help="设置最多爬取多少页数据（每页约20个职位）"
        )

        # 高级设置（可折叠）
        with st.expander("高级设置"):
            delay_time = st.slider(
                "请求间隔(秒)",
                min_value=0.7,
                max_value=5.3,
                value=1.3,
                step=0.1,
                help="设置每次请求之间的延迟时间，避免请求过快"
            )

            timeout_setting = st.slider(
                "请求超时(秒)",
                min_value=3,
                max_value=27,
                value=13,
                step=1,
                help="设置每个请求的超时时间"
            )

        if st.button("🚀 开始全局数据分析", key="global_analyze_btn",
                     help="这将花费较长时间抓取大量数据"):
            # 将设置保存到session state
            st.session_state.crawl_settings = {
                'max_pages': max_pages,
                'delay_time': delay_time,
                'timeout': timeout_setting
            }

            with st.spinner("正在获取全局数据，这可能需要几分钟..."):
                raw_df = crawl_global_data()

                if not raw_df.empty:
                    # 数据处理
                    processed_df = process_data(raw_df)

                    # 保存处理后的数据
                    processed_file = "data/processed/global_processed.csv"
                    processed_df.to_csv(processed_file, index=False)

                    # 将数据存入session state
                    st.session_state.processed_df = processed_df
                    st.session_state.analysis_mode = "global"

                    # 显示成功消息
                    st.success("全局数据分析完成!")

# 主页面内容
st.title(":sparkles: 招聘（校招）数据分析平台")
st.markdown("""
<div class="card">
    <h3>使用说明</h3>
    <ol>
        <li>在左侧边栏选择分析模式：
            <ul>
                <li><strong>关键词分析</strong>：针对特定职位进行深度分析</li>
                <li><strong>全局数据分析</strong>：获取平台所有热门职位进行横向对比</li>
            </ul>
        </li>
        <li>点击相应的开始分析按钮</li>
        <li>系统将自动从<strong>实习僧</strong>校招平台抓取数据</li>
        <li>分析结果将以可视化图表形式展示</li>
        <li>在获取完数据后，您可以使用控制面板中的<strong>AI智能分析</strong>功能来获得更多分析</li>
    </ol>
    <p><small>注意：本平台仅用于教育目的，数据分析结果仅供参考</small></p>
</div>
""", unsafe_allow_html=True)


if 'processed_df' in st.session_state:
    nowT = datetime.date.today()
    st.markdown("---")
    st.subheader("📋 职位数据表格")
    st.markdown(f"该数据样本生成于 {nowT}")
    st.dataframe(
        st.session_state.processed_df,
        height=500,
        width='stretch'
    )


    # 集成AI功能
    integrate_ai_features()

    # 原有的可视化代码
    if st.session_state.get('analysis_mode') == 'global':
        create_global_visualizations(st.session_state.processed_df)
    else:
        create_visualizations(st.session_state.processed_df)

# 页面底部信息
st.markdown("---")
st.caption("© 2025 招聘（校招）数据分析平台 | 使用Python & Streamlit构建 | 数据来自实习僧校招平台 | by YUXIAN")