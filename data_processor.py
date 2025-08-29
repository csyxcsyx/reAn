import pandas as pd
import re
import streamlit as st


def clean_experience(text):
    """清洗经验要求字段"""
    if not text or not isinstance(text, str):
        return text
    return re.sub(r'应届生|毕业\d+年以内|在校生', '应届生', text)


def clean_degree(text):
    """清洗学历要求字段"""
    if not text or not isinstance(text, str):
        return text
    mappings = {
        '本科': '本科',
        '硕士': '硕士',
        '博士': '博士',
        '大专': '大专',
        '不限': '无要求',
        '高中': '高中及以下'
    }
    for k, v in mappings.items():
        if k in text:
            return v
    return '其他'


def clean_scale(text):
    """清洗公司规模字段"""
    if not text or not isinstance(text, str):
        return text
    mappings = {
        '少于15人': '小型(15人以下)',
        '50-150人': '中型(50-150人)',
        '150-500人': '中型(150-500人)',
        '500-2000人': '大型(500-2000人)',
        '2000人以上': '大型(2000人以上)'
    }
    for k, v in mappings.items():
        if k in text:
            return v
    return text


def process_data(raw_df):
    """数据处理主函数"""
    if raw_df.empty:
        st.warning("没有数据需要处理")
        return raw_df

    df = raw_df.copy()

    with st.spinner("正在进行数据清洗..."):
        df['经验要求'] = df['经验要求'].apply(clean_experience)
        df['学历要求'] = df['学历要求'].apply(clean_degree)
        df['公司规模'] = df['公司规模'].apply(clean_scale)
        df['城市'] = df['城市'].str.replace('·.+', '', regex=True)

    st.success("数据清洗完成!")
    return df