import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from matplotlib import font_manager as fm


def create_visualizations(df):
    if df.empty:
        st.warning("没有数据可用于可视化")
        return

    # 设置全局样式
    available_styles = plt.style.available
    preferred_styles = ['seaborn', 'ggplot', 'fivethirtyeight', 'bmh', 'dark_background']
    selected_style = None

    for style in preferred_styles:
        if style in available_styles:
            selected_style = style
            break

    if selected_style is None and available_styles:
        selected_style = available_styles[0]

    if selected_style:
        plt.style.use(selected_style)

    sns.set_palette("husl")
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

    st.subheader("📊 数据分析仪表板")

    # 1. 关键指标卡片
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("职位总数", len(df), help="当前分析的所有职位数量")
    with col2:
        top_city = df['城市'].mode()[0] if not df['城市'].empty else "N/A"
        st.metric("热门城市", top_city, help="职位数量最多的城市")
    with col3:
        top_degree = df['学历要求'].mode()[0] if not df['学历要求'].empty else "N/A"
        st.metric("主要学历要求", top_degree, help="最常见的学历要求")

    # 2. 学历要求分析
    st.markdown("### 🎓 学历要求分析")
    fig, ax = plt.subplots(figsize=(10, 6))
    degree_counts = df['学历要求'].value_counts()
    sns.barplot(x=degree_counts.values, y=degree_counts.index,
                palette="viridis", edgecolor='black', linewidth=0.5)
    plt.title('不同学历需求分布', fontsize=14)
    plt.xlabel('职位数量', fontsize=12)
    plt.ylabel('学历要求', fontsize=12)
    plt.grid(axis='x', linestyle='--', alpha=0.7)
    st.pyplot(fig)

    # 3. 薪酬分析
    st.markdown("### 💰 薪酬分析")

    # 从原始薪资范围字符串中提取最低和最高薪资
    def extract_salary_values(salary_str):
        if not salary_str or '面议' in salary_str:
            return None, None

        salary_clean = salary_str.replace('k', '000').replace('K', '000').replace('以上', '')
        ranges = salary_clean.split('-')

        if len(ranges) >= 2:
            low = float(''.join(filter(str.isdigit, ranges[0])))
            high = float(''.join(filter(str.isdigit, ranges[1])))
            return low, high
        else:
            val = float(''.join(filter(str.isdigit, ranges[0])))
            return val, val

    # 准备数据
    salary_data = []
    for _, row in df.iterrows():
        low, high = extract_salary_values(row['薪资范围'])
        if low is not None and high is not None:
            salary_data.append({'最低薪资': low, '最高薪资': high})

    if salary_data:
        salary_df = pd.DataFrame(salary_data)

        # 创建箱线图
        fig, ax = plt.subplots(figsize=(12, 6))

        # 绘制箱线图
        sns.boxplot(data=salary_df[['最低薪资', '最高薪资']],
                    palette=["#4c72b0", "#dd8452"],
                    width=0.6)

        # 添加统计信息标注
        for i, col in enumerate(['最低薪资', '最高薪资']):
            median = salary_df[col].median()

            ax.text(i, median, f'中位数: {median:.0f}元',
                    ha='center', va='bottom', fontsize=12, fontweight='bold')

        plt.title('薪资范围分布箱线图', fontsize=14)
        plt.ylabel('月薪(元)')
        plt.xticks([0, 1], ['最低薪资', '最高薪资'])
        plt.grid(axis='y', linestyle='--', alpha=0.7)

        st.pyplot(fig)

        # 添加数据统计表
        st.markdown("#### 薪资统计摘要")
        stats_df = salary_df.agg(['count', 'min', 'median', 'mean', 'max', 'std']).T
        stats_df.columns = ['数量', '最小值', '中位数', '平均值', '最大值', '标准差']
        st.dataframe(stats_df.style.format("{:.0f}"), width=1200)
    else:
        st.warning("没有有效的薪资数据可供分析")

    # 4. 城市岗位分布
    st.markdown("### 🌆 城市岗位分布")
    fig, ax = plt.subplots(figsize=(12, 6))
    city_counts = df['城市'].value_counts().head(15)
    sns.barplot(x=city_counts.values, y=city_counts.index,
                palette="plasma", edgecolor='black', linewidth=0.5)
    plt.title('热门城市职位分布TOP15', fontsize=14)
    plt.xlabel('职位数量', fontsize=12)
    plt.ylabel('城市', fontsize=12)
    plt.grid(axis='x', linestyle='--', alpha=0.7)
    st.pyplot(fig)

    # 5. 行业分布
    st.markdown("### 🏭 行业分布分析")
    fig, ax = plt.subplots(figsize=(12, 8))
    industry_counts = df['行业'].value_counts().head(10)

    if len(industry_counts) > 7:  # 如果行业太多
        small_categories = industry_counts[industry_counts / industry_counts.sum() < 0.03]
        if len(small_categories) > 0:
            industry_counts = industry_counts[industry_counts / industry_counts.sum() >= 0.03]
            industry_counts['其他'] = small_categories.sum()

    # 使用圆环图
    plt.pie(industry_counts, labels=industry_counts.index, autopct='%1.1f%%',
            startangle=90, colors=sns.color_palette("Set3"),
            wedgeprops={'width': 0.6, 'edgecolor': 'w', 'linewidth': 1})

    # 添加中心圆圈
    circle = plt.Circle((0, 0), 0.3, fc='white')
    plt.gca().add_artist(circle)

    plt.title('行业分布TOP10', fontsize=14)
    st.pyplot(fig)

    # 6. 公司规模分布
    st.markdown("### 🏢 公司规模分布")
    fig, ax = plt.subplots(figsize=(10, 6))
    scale_order = ['小型(15人以下)', '中型(50-150人)', '中型(150-500人)', '大型(500-2000人)', '大型(2000人以上)']
    scale_counts = df['公司规模'].value_counts().reindex(scale_order, fill_value=0)

    # 使用水平柱状图
    sns.barplot(x=scale_counts.values, y=scale_counts.index,
                palette="coolwarm", edgecolor='black', linewidth=0.5)
    plt.title('公司规模分布', fontsize=14)
    plt.xlabel('公司数量', fontsize=12)
    plt.ylabel('公司规模', fontsize=12)
    plt.grid(axis='x', linestyle='--', alpha=0.7)
    st.pyplot(fig)