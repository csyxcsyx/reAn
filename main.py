import streamlit as st
import pandas as pd
from crawler import ShixisengCrawler
from data_processor import DataProcessor
from visualizer import DataVisualizer
import os
from datetime import datetime


def main():
    st.set_page_config(page_title="实习僧招聘分析", page_icon="📊", layout="wide")

    st.title("📊 实习僧招聘数据分析平台")
    st.markdown("---")

    # 创建数据目录
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)

    # 用户输入
    col1, col2 = st.columns(2)
    with col1:
        keyword = st.text_input("🔍 职位关键词", value="数据分析")
    with col2:
        city = st.text_input("🏙️ 城市", value="全国")

    pages = st.slider("📄 爬取页数", min_value=1, max_value=50, value=5)

    if st.button("🚀 开始爬取和分析"):
        with st.spinner("正在爬取数据，请稍候..."):
            # 爬取数据
            crawler = ShixisengCrawler()
            df = crawler.crawl(keyword, city, pages)

            if df is not None and len(df) > 0:
                # 保存原始数据
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                raw_filename = f"data/raw/shixiseng_{keyword}_{city}_{timestamp}.csv"
                df.to_csv(raw_filename, index=False, encoding='utf-8-sig')

                # 数据处理
                processor = DataProcessor()
                processed_df = processor.process_data(df)

                # 保存处理后的数据
                processed_filename = f"data/processed/shixiseng_processed_{keyword}_{city}_{timestamp}.csv"
                processed_df.to_csv(processed_filename, index=False, encoding='utf-8-sig')

                st.success(f"✅ 成功爬取 {len(df)} 条数据!")

                # 显示数据
                st.subheader("📋 数据预览")
                st.dataframe(processed_df.head(10))

                # 可视化
                st.subheader("📈 数据分析可视化")
                visualizer = DataVisualizer(processed_df)

                # 创建选项卡
                tab1, tab2, tab3, tab4, tab5 = st.tabs([
                    "薪资分析", "地域分布", "学历要求", "公司分析", "技能词云"
                ])

                with tab1:
                    visualizer.plot_salary_analysis()

                with tab2:
                    visualizer.plot_location_distribution()

                with tab3:
                    visualizer.plot_education_requirements()

                with tab4:
                    visualizer.plot_company_analysis()

                with tab5:
                    visualizer.plot_skill_wordcloud()

                # 显示统计信息
                st.subheader("📊 数据统计摘要")
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("总职位数", len(processed_df))
                with col2:
                    avg_salary = processed_df['salary_avg'].mean()
                    st.metric("平均薪资", f"{avg_salary:.1f} 元/天")
                with col3:
                    top_city = processed_df['city'].mode()[0] if not processed_df['city'].mode().empty else "N/A"
                    st.metric("热门城市", top_city)
                with col4:
                    common_edu = processed_df['education'].mode()[0] if not processed_df[
                        'education'].mode().empty else "N/A"
                    st.metric("常见学历", common_edu)

            else:
                st.error("❌ 没有爬取到数据，请检查参数或网络连接")


if __name__ == "__main__":
    main()