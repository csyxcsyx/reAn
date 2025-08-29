import pandas as pd
import numpy as np
import re
import logging
from typing import List, Dict, Any
import json


def setup_logging():
    """设置日志配置"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('app.log'),
            logging.StreamHandler()
        ]
    )


def save_data(df: pd.DataFrame, filename: str, format_type: str = 'csv'):
    """保存数据到文件"""
    try:
        if format_type == 'csv':
            df.to_csv(filename, index=False, encoding='utf-8-sig')
        elif format_type == 'excel':
            df.to_excel(filename, index=False)
        elif format_type == 'json':
            df.to_json(filename, orient='records', force_ascii=False)

        logging.info(f"数据已保存到 {filename}")
        return True
    except Exception as e:
        logging.error(f"保存数据时出错: {e}")
        return False


def load_data(filename: str, format_type: str = 'csv') -> pd.DataFrame:
    """从文件加载数据"""
    try:
        if format_type == 'csv':
            df = pd.read_csv(filename)
        elif format_type == 'excel':
            df = pd.read_excel(filename)
        elif format_type == 'json':
            df = pd.read_json(filename)

        logging.info(f"从 {filename} 加载了 {len(df)} 条数据")
        return df
    except Exception as e:
        logging.error(f"加载数据时出错: {e}")
        return pd.DataFrame()


def validate_data(df: pd.DataFrame) -> bool:
    """验证数据质量"""
    if df.empty:
        logging.warning("数据框为空")
        return False

    # 检查必要字段
    required_columns = ['title', 'company', 'city']
    for col in required_columns:
        if col not in df.columns:
            logging.error(f"缺少必要字段: {col}")
            return False

    # 检查缺失值
    missing_ratio = df.isnull().mean()
    high_missing = missing_ratio[missing_ratio > 0.5]
    if not high_missing.empty:
        logging.warning(f"以下字段缺失值比例超过50%: {list(high_missing.index)}")

    return True


def format_salary(salary_value: float) -> str:
    """格式化薪资显示"""
    if pd.isna(salary_value):
        return "面议"

    if salary_value >= 10000:
        return f"{salary_value / 10000:.1f}万/月"
    elif salary_value >= 1000:
        return f"{salary_value / 1000:.1f}k/月"
    else:
        return f"{salary_value:.0f}元/月"


def extract_emails(text: str) -> List[str]:
    """从文本中提取邮箱地址"""
    if not text:
        return []

    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)


def clean_text(text: str) -> str:
    """清洗文本数据"""
    if not text:
        return ""

    # 移除多余空白字符
    text = re.sub(r'\s+', ' ', text)
    # 移除特殊字符（保留中文、英文、数字和基本标点）
    text = re.sub(r'[^\w\u4e00-\u9fff\s.,!?;:，。！？；：]', '', text)

    return text.strip()