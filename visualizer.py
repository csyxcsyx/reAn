import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from matplotlib import font_manager as fm
import warnings

# 忽略Seaborn的FutureWarning
warnings.filterwarnings('ignore', category=FutureWarning, module='seaborn')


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
        st.metric("有效职位总数", len(df), help="当前分析的所有有效职位数量（已去除重复项）")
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
    sns.barplot(x=degree_counts.values, y=degree_counts.index, hue=degree_counts.index,
                palette="viridis", edgecolor='black', linewidth=0.5, legend=False)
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
    sns.barplot(x=city_counts.values, y=city_counts.index, hue=city_counts.index,
                palette="plasma", edgecolor='black', linewidth=0.5, legend=False)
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
    sns.barplot(x=scale_counts.values, y=scale_counts.index, hue=scale_counts.index,
                palette="coolwarm", edgecolor='black', linewidth=0.5, legend=False)
    plt.title('公司规模分布', fontsize=14)
    plt.xlabel('公司数量', fontsize=12)
    plt.ylabel('公司规模', fontsize=12)
    plt.grid(axis='x', linestyle='--', alpha=0.7)
    st.pyplot(fig)


def create_global_visualizations(df):
    """全局数据分析可视化"""
    if df.empty:
        st.warning("没有数据可用于可视化")
        return

    try:
            plt.style.use('seaborn-v0_8')  # 首先尝试新版本的seaborn样式
    except OSError:
            try:
                plt.style.use('ggplot')  # 其次尝试ggplot样式
            except OSError:
                plt.style.use('default')  # 最后回退到默认样式

    sns.set_palette("husl")
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

    st.subheader("🌍 全局数据分析仪表板")

    # 1. 全局关键指标
    col1, col2, col3 = st.columns(3)
    with col1:
        unique_companies = df['职位名称'].nunique()
        st.metric("有效职位总数", len(df), help="当前分析的所有有效职位数量（已去除重复项）")
    with col2:
        unique_companies = df['公司名称'].nunique()
        st.metric("涉及公司数量", unique_companies, help="在获取到的数据中涉及的公司数量")
    with col3:
        unique_cities = df['城市'].nunique()
        st.metric("覆盖城市数量", unique_cities, help="职位分布的城市数量")

    # 2. 行业薪资对比分析
    st.markdown("### 💰 行业薪资对比分析")

    # 首先获取行业薪资数据
    industry_salary = analyze_industry_salary(df)

    if not industry_salary.empty:
        # 获取每个行业的职位数量
        industry_counts = df['行业'].value_counts()

        # 显示过滤前的统计信息
        st.write(f"**数据概览**: 共 {len(industry_salary)} 个行业，{len(df)} 个职位")

        # 应用过滤条件
        filtered_mask = (industry_salary['行业'] != '不限') & \
                        (industry_salary['行业'].isin(industry_counts[industry_counts >= 17].index))

        filtered_industry_salary = industry_salary[filtered_mask]
        removed_industries = industry_salary[~filtered_mask]

        if not filtered_industry_salary.empty:
            # 取前15个薪资最高的行业
            top_industries = filtered_industry_salary.head(15)

            fig, ax = plt.subplots(figsize=(14, 8))
            sns.barplot(x='平均月薪', y='行业', data=top_industries, hue='行业',
                        palette="RdYlGn", edgecolor='black', linewidth=0.5, legend=False)
            plt.title('各行业平均月薪TOP15 (已过滤数据不足行业)', fontsize=16, fontweight='bold')
            plt.xlabel('平均月薪(元)', fontsize=12)
            plt.ylabel('行业', fontsize=12)
            plt.grid(axis='x', linestyle='--', alpha=0.7)

            # 在柱状图上添加数值标签
            for i, v in enumerate(top_industries['平均月薪']):
                ax.text(v + 100, i, f'{v:.0f}', va='center', fontweight='bold')

            st.pyplot(fig)

            # 显示过滤详情
            with st.expander("查看过滤详情"):
                st.write(f"**保留的行业**: {len(filtered_industry_salary)} 个 (数据量≥17且非'不限')")
                st.write(f"**过滤掉的行业**: {len(removed_industries)} 个")
                if not removed_industries.empty:
                    st.write("过滤掉的行业列表:")
                    for industry in removed_industries['行业']:
                        count = industry_counts.get(industry, 0)
                        st.write(f"- {industry}: {count} 个职位")
        else:
            st.warning("经过过滤后没有符合条件的行业数据")

            # 显示为什么没有数据
            with st.expander("查看详细原因"):
                st.write("所有行业都被过滤掉了，原因可能是:")
                st.write(f"- '不限'行业: {len(industry_salary[industry_salary['行业'] == '不限'])} 个")
                st.write(
                    f"- 数据量<17的行业: {len(industry_salary[industry_salary['行业'].isin(industry_counts[industry_counts < 17].index)])} 个")
    else:
        st.warning("没有行业薪资数据可供分析")

    # 3. 学历要求与薪资关系
    st.markdown("### 🎓 学历要求与薪资关系")
    degree_salary = analyze_degree_salary(df)
    if not degree_salary.empty:
        fig, ax = plt.subplots(figsize=(12, 8))
        sns.barplot(x='学历要求', y='平均月薪', data=degree_salary, hue='学历要求',
                    palette="Set2", edgecolor='black', linewidth=0.5, legend=False)
        plt.title('不同学历要求下的平均月薪', fontsize=16, fontweight='bold')
        plt.xlabel('学历要求', fontsize=12)
        plt.ylabel('平均月薪(元)', fontsize=12)
        plt.xticks(rotation=45)
        plt.grid(axis='y', linestyle='--', alpha=0.7)

        # 在柱状图上添加数值标签
        for i, v in enumerate(degree_salary['平均月薪']):
            ax.text(i, v + 100, f'{v:.0f}', ha='center', fontweight='bold')

        st.pyplot(fig)

    # 4. 公司规模与薪资关系
    st.markdown("### 🏢 公司规模与薪资关系")
    scale_salary = analyze_scale_salary(df)
    if not scale_salary.empty:
        fig, ax = plt.subplots(figsize=(12, 8))

        # 定义期望的公司规模顺序
        scale_order = ['小型(15人以下)', '中型(50-150人)', '中型(150-500人)', '大型(500-2000人)', '大型(2000人以上)']

        # 只保留实际存在于数据中的规模类别
        valid_scales = [scale for scale in scale_order if scale in scale_salary.index]

        if valid_scales:  # 确保有有效的数据
            # 按期望顺序筛选数据
            scale_salary_filtered = scale_salary.loc[valid_scales]

            # 创建条形图
            bars = sns.barplot(x=scale_salary_filtered.index, y='平均月薪', data=scale_salary_filtered,
                               hue=scale_salary_filtered.index, palette="magma",
                               edgecolor='black', linewidth=0.5, ax=ax, legend=False)

            plt.title('不同公司规模的平均月薪', fontsize=16, fontweight='bold')
            plt.xlabel('公司规模', fontsize=12)
            plt.ylabel('平均月薪(元)', fontsize=12)
            plt.xticks(rotation=45)
            plt.grid(axis='y', linestyle='--', alpha=0.7)

            # 在柱状图上添加数值标签
            for i, (index, row) in enumerate(scale_salary_filtered.iterrows()):
                ax.text(i, row['平均月薪'] + 100, f'{row["平均月薪"]:.0f}',
                        ha='center', va='bottom', fontweight='bold', fontsize=10)

            st.pyplot(fig)
        else:
            st.warning("没有有效的公司规模薪资数据")
    else:
        st.warning("没有公司规模与薪资关系数据")

    # 5. 数据统计摘要
    st.markdown("### 📊 数据统计摘要")
    col1, col2 = st.columns(2)

    with col1:
        st.write("**行业分布统计**")
        industry_stats = df['行业'].value_counts().head(10)
        st.dataframe(industry_stats)

    with col2:
        st.write("**城市分布统计**")
        city_stats = df['城市'].value_counts().head(10)
        st.dataframe(city_stats)


def calculate_average_salary(df):
    """计算平均月薪"""
    salary_data = []
    for _, row in df.iterrows():
        salary_str = row['薪资范围']
        if salary_str and '面议' not in salary_str:
            salary_clean = salary_str.replace('k', '000').replace('K', '000').replace('以上', '')
            numbers = [float(''.join(filter(str.isdigit, part))) for part in salary_clean.split('-')]
            if numbers:
                salary_data.append(sum(numbers) / len(numbers))

    return sum(salary_data) / len(salary_data) if salary_data else 0


def analyze_industry_salary(df):
    """分析各行业薪资水平"""
    industry_salary = {}
    for industry in df['行业'].unique():
        industry_df = df[df['行业'] == industry]
        salaries = []
        for _, row in industry_df.iterrows():
            salary_str = row['薪资范围']
            if salary_str and '面议' not in salary_str:
                salary_clean = salary_str.replace('k', '000').replace('K', '000').replace('以上', '')
                numbers = [float(''.join(filter(str.isdigit, part))) for part in salary_clean.split('-')]
                if numbers:
                    salaries.append(sum(numbers) / len(numbers))

        if salaries:
            industry_salary[industry] = sum(salaries) / len(salaries)

    return pd.DataFrame({
        '行业': list(industry_salary.keys()),
        '平均月薪': list(industry_salary.values())
    }).sort_values('平均月薪', ascending=False)


def analyze_degree_salary(df):
    """分析学历与薪资关系"""
    degree_salary = {}
    for degree in df['学历要求'].unique():
        degree_df = df[df['学历要求'] == degree]
        salaries = []
        for _, row in degree_df.iterrows():
            salary_str = row['薪资范围']
            if salary_str and '面议' not in salary_str:
                salary_clean = salary_str.replace('k', '000').replace('K', '000').replace('以上', '')
                numbers = [float(''.join(filter(str.isdigit, part))) for part in salary_clean.split('-')]
                if numbers:
                    salaries.append(sum(numbers) / len(numbers))

        if salaries:
            degree_salary[degree] = sum(salaries) / len(salaries)

    return pd.DataFrame({
        '学历要求': list(degree_salary.keys()),
        '平均月薪': list(degree_salary.values())
    }).sort_values('平均月薪', ascending=False)


def analyze_scale_salary(df):
    """分析公司规模与薪资关系"""
    scale_salary = {}
    for scale in df['公司规模'].unique():
        if pd.notna(scale):  # 确保scale不是NaN
            scale_df = df[df['公司规模'] == scale]
            salaries = []
            for _, row in scale_df.iterrows():
                salary_str = row['薪资范围']
                if salary_str and '面议' not in salary_str:
                    salary_clean = salary_str.replace('k', '000').replace('K', '000').replace('以上', '')
                    numbers = [float(''.join(filter(str.isdigit, part))) for part in salary_clean.split('-')]
                    if numbers:
                        salaries.append(sum(numbers) / len(numbers))

            if salaries:  # 只有有薪资数据时才添加
                scale_salary[scale] = sum(salaries) / len(salaries)

    if scale_salary:  # 确保有数据
        return pd.DataFrame({
            '平均月薪': list(scale_salary.values())
        }, index=list(scale_salary.keys()))
    else:
        return pd.DataFrame()  # 返回空DataFrame