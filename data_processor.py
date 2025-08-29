import pandas as pd
import numpy as np
import re
from typing import Dict, List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataProcessor:
    def __init__(self):
        # 学历映射表
        self.education_map = {
            '不限': '不限',
            '大专': '大专',
            '本科': '本科',
            '硕士': '硕士',
            '博士': '博士',
            '应届毕业生': '本科',
            '在校生': '不限'
        }

    def extract_salary(self, salary_text: str) -> Tuple[float, float, float]:
        """提取薪资信息"""
        if not salary_text or '面议' in salary_text:
            return np.nan, np.nan, np.nan

        try:
            # 处理各种薪资格式
            if '元/天' in salary_text:
                daily_rate = float(re.search(r'(\d+)(\.\d+)?', salary_text.replace(',', '')).group())
                monthly_low = daily_rate * 21.75  # 假设每月21.75个工作日
                monthly_high = monthly_low
                avg_salary = monthly_low
            elif '元/月' in salary_text:
                numbers = re.findall(r'(\d+)(?:-|~)?(\d+)?', salary_text.replace(',', ''))
                if numbers:
                    low = float(numbers[0][0])
                    high = float(numbers[0][1]) if numbers[0][1] else low
                    monthly_low = low
                    monthly_high = high
                    avg_salary = (low + high) / 2
            elif '千/月' in salary_text or 'k/月' in salary_text:
                numbers = re.findall(r'(\d+)(?:-|~)?(\d+)?', salary_text.replace(',', ''))
                if numbers:
                    low = float(numbers[0][0]) * 1000
                    high = float(numbers[0][1]) * 1000 if numbers[0][1] else low
                    monthly_low = low
                    monthly_high = high
                    avg_salary = (low + high) / 2
            elif '万/月' in salary_text:
                numbers = re.findall(r'(\d+)(?:-|~)?(\d+)?', salary_text.replace(',', ''))
                if numbers:
                    low = float(numbers[0][0]) * 10000
                    high = float(numbers[0][1]) * 10000 if numbers[0][1] else low
                    monthly_low = low
                    monthly_high = high
                    avg_salary = (low + high) / 2
            else:
                return np.nan, np.nan, np.nan

            return monthly_low, monthly_high, avg_salary

        except Exception as e:
            logger.warning(f"解析薪资失败: {salary_text}, 错误: {e}")
            return np.nan, np.nan, np.nan

    def clean_education(self, education_text: str) -> str:
        """清洗学历要求"""
        if not education_text:
            return '不限'

        for key, value in self.education_map.items():
            if key in education_text:
                return value

        return '不限'

    def extract_skills(self, job_detail: str) -> List[str]:
        """从职位描述中提取技能关键词 :cite[3]:cite[5]"""
        if not job_detail:
            return []

        # 常见技能关键词
        skill_keywords = [
            'Python', 'SQL', 'Excel', 'Tableau', 'Power BI', 'R语言', 'SPSS', 'SAS',
            '机器学习', '数据挖掘', '统计分析', '数据可视化', 'Hadoop', 'Spark',
            '数据库', 'MySQL', 'PostgreSQL', 'MongoDB', 'Linux', 'Java', 'C++',
            'TensorFlow', 'PyTorch', '深度学习', '自然语言处理', '计算机视觉',
            '大数据', '数据清洗', '数据建模', '业务分析', '需求分析'
        ]

        found_skills = []
        for skill in skill_keywords:
            if skill in job_detail:
                found_skills.append(skill)

        return found_skills

    def process_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理数据主函数"""
        # 复制数据，避免修改原始数据
        processed_df = df.copy()

        # 处理薪资
        salary_data = processed_df['salary'].apply(self.extract_salary)
        processed_df['salary_low'] = salary_data.apply(lambda x: x[0] if x else np.nan)
        processed_df['salary_high'] = salary_data.apply(lambda x: x[1] if x else np.nan)
        processed_df['salary_avg'] = salary_data.apply(lambda x: x[2] if x else np.nan)

        # 处理学历要求
        processed_df['education'] = processed_df['education'].apply(self.clean_education)

        # 提取技能
        processed_df['skills'] = processed_df['job_detail'].apply(self.extract_skills)

        # 处理城市
        processed_df['city'] = processed_df['city'].str.replace('市', '').replace('省', '')

        # 添加数据源标记
        processed_df['source'] = '实习僧'

        # 删除重复数据
        processed_df = processed_df.drop_duplicates(subset=['title', 'company', 'city'])

        # 重置索引
        processed_df = processed_df.reset_index(drop=True)

        return processed_df