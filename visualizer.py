import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
import jieba
from collections import Counter
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings

warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class DataVisualizer:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def plot_salary_analysis(self):
        """薪资分析可视化"""
        if self.df.empty:
            st.warning("没有数据可可视化")
            return

        # 创建子图
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('平均薪资分布', '各城市平均薪资', '学历与薪资关系', '薪资区间分布'),
            specs=[[{"type": "box"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "histogram"}]]
        )

        # 平均薪资分布箱线图
        fig.add_trace(
            go.Box(y=self.df['salary_avg'].dropna(), name='平均薪资', boxmean=True),
            row=1, col=1
        )

        # 各城市平均薪资（取前10个城市）
        city_salary = self.df.groupby('city')['salary_avg'].mean().sort_values(ascending=False).head(10)
        fig.add_trace(
            go.Bar(x=city_salary.index, y=city_salary.values, name='城市平均薪资'),
            row=1, col=2
        )

        # 学历与薪资关系
        edu_salary = self.df.groupby('education')['salary_avg'].mean().sort_values()
        fig.add_trace(
            go.Bar(x=edu_salary.index, y=edu_salary.values, name='学历薪资'),
            row=2, col=1
        )

        # 薪资区间分布
        fig.add_trace(
            go.Histogram(x=self.df['salary_avg'], nbinsx=20, name='薪资分布'),
            row=2, col=2
        )

        fig.update_layout(height=600, showlegend=False, title_text="薪资分析")
        st.plotly_chart(fig, use_container_width=True)

        # 额外统计信息
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("最高薪资",
                      f"{self.df['salary_avg'].max():.1f} 元/天" if not self.df['salary_avg'].isna().all() else "N/A")
        with col2:
            st.metric("最低薪资",
                      f"{self.df['salary_avg'].min():.1f} 元/天" if not self.df['salary_avg'].isna().all() else "N/A")
        with col3:
            st.metric("中位数薪资", f"{self.df['salary_avg'].median():.1f} 元/天" if not self.df[
                'salary_avg'].isna().all() else "N/A")

    def plot_location_distribution(self):
        """地域分布可视化"""
        if self.df.empty:
            st.warning("没有数据可可视化")
            return

        # 城市分布
        city_counts = self.df['city'].value_counts().head(15)

        fig = px.bar(
            x=city_counts.index,
            y=city_counts.values,
            labels={'x': '城市', 'y': '职位数量'},
            title='热门城市职位分布TOP15'
        )
        st.plotly_chart(fig, use_container_width=True)

        # 地图分布（简化版）
        st.info("地图可视化需要城市经纬度数据，此处显示城市分布条形图")

    def plot_education_requirements(self):
        """学历要求可视化 :cite[4]:cite[8]"""
        if self.df.empty:
            st.warning("没有数据可可视化")
            return

        edu_counts = self.df['education'].value_counts()

        fig = make_subplots(rows=1, cols=2, specs=[[{"type": "pie"}, {"type": "bar"}]])

        # 饼图
        fig.add_trace(
            go.Pie(labels=edu_counts.index, values=edu_counts.values, name="学历分布"),
            row=1, col=1
        )

        # 柱状图
        fig.add_trace(
            go.Bar(x=edu_counts.index, y=edu_counts.values, name="学历要求"),
            row=1, col=2
        )

        fig.update_layout(title_text="学历要求分布", height=400)
        st.plotly_chart(fig, use_container_width=True)

        # 学历统计
        st.write("**学历要求统计:**")
        for edu, count in edu_counts.items():
            st.write(f"- {edu}: {count} 个职位 ({count / len(self.df) * 100:.1f}%)")

    def plot_company_analysis(self):
        """公司分析可视化"""
        if self.df.empty:
            st.warning("没有数据可可视化")
            return

        # 公司职位数量TOP10
        company_counts = self.df['company'].value_counts().head(10)

        fig = px.bar(
            x=company_counts.index,
            y=company_counts.values,
            labels={'x': '公司', 'y': '招聘职位数'},
            title='招聘最多职位的公司TOP10'
        )
        fig.update_xaxis(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)

    def plot_skill_wordcloud(self):
        """技能词云图 :cite[3]:cite[5]"""
        if self.df.empty or 'skills' not in self.df.columns:
            st.warning("没有技能数据可可视化")
            return

        # 提取所有技能
        all_skills = []
        for skills in self.df['skills'].dropna():
            all_skills.extend(skills)

        if not all_skills:
            st.warning("没有提取到技能关键词")
            return

        # 统计技能频率
        skill_counts = Counter(all_skills)

        # 创建词云
        wc = WordCloud(
            width=800,
            height=400,
            background_color='white',
            font_path='SimHei.ttf',  # 需要中文字体文件
            max_words=50
        ).generate_from_frequencies(skill_counts)

        # 显示词云
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.imshow(wc, interpolation='bilinear')
        ax.axis('off')
        ax.set_title('技能要求词云图')
        st.pyplot(fig)

        # 显示技能频率表
        st.write("**技能要求频率TOP10:**")
        top_skills = pd.DataFrame(skill_counts.most_common(10), columns=['技能', '出现次数'])
        st.dataframe(top_skills)