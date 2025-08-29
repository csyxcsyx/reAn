import streamlit as st
from crawler import crawl_jobs
from data_processor import process_data
from visualizer import create_visualizations
from utils import get_city_mapping, setup_directories
import pandas as pd

# 设置页面
st.set_page_config(
    page_title="招聘数据分析平台",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 设置目录
setup_directories()

# 自定义CSS样式
st.markdown("""
<style>
    .reportview-container {
        background: #f0f2f6;
    }
    .sidebar .sidebar-content {
        background: #2e5266;
        color: white;
    }
    .stButton>button {
        background-color: #4CAF50;
        color: white;
        border-radius: 5px;
        padding: 0.5rem 1rem;
    }
    .stTextInput>div>div>input, .stSelectbox>div>div>select {
        border-radius: 5px;
    }
    .css-1d391kg, .st-bv {
        background-color: #fff;
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0px 2px 10px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# 侧边栏 - 控制面板
with st.sidebar:
    st.title("🔍 招聘数据分析平台")
    st.markdown("---")

    # 职位搜索
    job_keyword = st.text_input("职位名称", placeholder="输入职位名称如'软件工程师'")

    # 城市选择
    cities = list(get_city_mapping().keys())
    selected_cities = st.multiselect(
        "选择城市",
        options=cities,
        default=["上海", "北京", "深圳"]
    )

    if not selected_cities:
        selected_city = "全国"
    elif len(selected_cities) > 1:
        selected_city = "多城市"
    else:
        selected_city = selected_cities[0]

    # 爬取按钮
    if st.button("开始数据分析"):
        with st.spinner("正在从实习僧校招平台获取数据..."):
            raw_df = crawl_jobs(job_keyword, selected_city)

            if not raw_df.empty:
                # 数据处理
                processed_df = process_data(raw_df)

                # 保存处理后的数据
                processed_file = f"data/processed/{job_keyword or 'all'}_{selected_city}_processed.csv"
                processed_df.to_csv(processed_file, index=False)

                # 分析及可视化
                create_visualizations(processed_df)

                # 显示原始数据预览
                st.subheader("📋 原始数据预览")
                st.dataframe(processed_df.head(10))

# 主页面内容
st.title("📈 招聘网站数据分析平台")
st.markdown("""
### 使用说明
1. 在左侧边栏输入要分析的职位名称
2. 选择一个或多个城市进行分析
3. 点击 **开始数据分析** 按钮启动分析流程
4. 系统将自动从实习僧校招平台抓取数据
5. 分析结果将以可视化图表形式展示

> **注意**：本平台仅用于教育目的，数据分析结果仅供参考
""")

# 示例展示
st.subheader("示例分析：软件工程师岗位（上海）")
example_df = pd.DataFrame({
    '职位名称': ['Java开发工程师', 'Python工程师', '前端开发', '大数据工程师'],
    '平均薪资': [15.5, 17.2, 14.8, 18.5],
    '城市': ['上海', '上海', '上海', '上海'],
    '学历要求': ['本科', '硕士', '本科', '硕士'],
    '行业': ['互联网/软件', '人工智能', '电子商务', '金融科技']
})
st.dataframe(example_df)

# 页面底部信息
st.markdown("---")
st.caption("© 2025 招聘数据分析平台 | 使用Python & Streamlit构建")