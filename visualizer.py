import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def create_visualizations(df):
    """创建可视化图表"""
    if df.empty:
        st.warning("没有数据可用于可视化")
        return

    st.subheader("📊 数据分析结果")

    # 设置图表风格
    sns.set(style="whitegrid")
    plt.rcParams['font.sans-serif'] = ['SimHei']  # 用于中文显示
    plt.rcParams['axes.unicode_minus'] = False

    # 1. 薪资分布图
    st.markdown("### 薪资分布分析")
    col1, col2 = st.columns(2)

    with col1:
        fig, ax = plt.subplots()
        sns.boxplot(y=df['平均薪资'].dropna(), ax=ax)
        ax.set_title('薪资分布箱线图')
        ax.set_ylabel('平均月薪(千元)')
        st.pyplot(fig)

    with col2:
        fig, ax = plt.subplots()
        salary_counts = df['薪资段位'].value_counts()
        ax.pie(salary_counts, labels=salary_counts.index, autopct='%1.1f%%', startangle=90)
        ax.set_title('薪资段位分布')
        st.pyplot(fig)

    # 2. 学历要求分析
    st.markdown("### 学历要求分析")
    degree_counts = df['学历要求'].value_counts()
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(x=degree_counts.values, y=degree_counts.index, ax=ax, palette="Blues_d")
    ax.set_title('不同学历需求分布')
    ax.set_xlabel('职位数量')
    st.pyplot(fig)

    # 3. 城市岗位分布
    st.markdown("### 城市岗位分布")
    city_counts = df['城市'].value_counts().head(10)
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(x=city_counts.values, y=city_counts.index, ax=ax, palette="viridis")
    ax.set_title('热门城市职位分布TOP10')
    ax.set_xlabel('职位数量')
    st.pyplot(fig)

    # 4. 行业分布
    st.markdown("### 行业分布分析")
    industry_counts = df['行业'].value_counts().head(10)
    fig, ax = plt.subplots(figsize=(10, 8))
    industry_counts.plot(kind='pie', autopct='%1.1f%%', ax=ax)
    ax.set_title('行业分布TOP10')
    ax.set_ylabel('')
    st.pyplot(fig)

    # 5. 公司规模分布
    st.markdown("### 公司规模分布")
    scale_order = ['小型(15人以下)', '中型(50-150人)', '中型(150-500人)', '大型(500-2000人)', '大型(2000人以上)']
    scale_counts = df['公司规模'].value_counts().reindex(scale_order, fill_value=0)
    fig, ax = plt.subplots(figsize=(10, 6))
    scale_counts.plot(kind='bar', ax=ax)
    ax.set_title('公司规模分布')
    ax.set_xlabel('')
    ax.set_ylabel('公司数量')
    st.pyplot(fig)