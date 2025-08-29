import requests
import time
import pandas as pd
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from urllib.parse import quote
import streamlit as st
from utils import setup_directories


def get_headers():
    ua = UserAgent()
    return {
        'User-Agent': ua.random,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }


def parse_salary(salary_str):
    """解析薪资范围字符串，返回平均值（单位：千元/月）"""
    if not salary_str or '面议' in salary_str:
        return None

    # 处理不同单位
    if '天' in salary_str:
        daily_range = salary_str.split('-')[0]
        daily_low = float(''.join(filter(str.isdigit, daily_range.split('元')[0])))
        return round(daily_low * 21 / 1000, 1)  # 估算月薪

    # 处理月薪
    salary_clean = salary_str.replace('k', '000').replace('K', '000').replace('以上', '')
    numbers = [float(''.join(filter(str.isdigit, part))) for part in salary_clean.split('-')]

    if len(numbers) >= 2:
        return round(sum(numbers) / len(numbers), 1)
    elif len(numbers) == 1:
        return numbers[0]
    return None


def extract_job_info(item):
    """从HTML元素中提取职位信息"""
    try:
        title = item.select_one('.intern-detail__job a.title').text.strip()
        salary_range = item.select_one('.day.font').text.strip()
        avg_salary = parse_salary(salary_range)

        job_tip = item.select_one('.intern-detail__job .tip').text.strip()
        parts = job_tip.split('|')
        city = parts[0].strip() if len(parts) > 0 else ''
        experience = parts[1].strip() if len(parts) > 1 else ''
        degree = parts[2].strip() if len(parts) > 2 else ''

        company_name = item.select_one('.intern-detail__company a.title').text.strip()
        industry_info = item.select_one('.intern-detail__company .tip').text.strip().split('/')
        industry = industry_info[0].strip() if len(industry_info) > 0 else ''
        scale = industry_info[-1].strip() if len(industry_info) > 1 else ''

        tags = [tag.text.strip() for tag in item.select('.f-l .intern-label')]

        return {
            '职位名称': title,
            '薪资范围': salary_range,
            '平均薪资': avg_salary,
            '城市': city,
            '经验要求': experience,
            '学历要求': degree,
            '公司名称': company_name,
            '行业': industry,
            '公司规模': scale,
            '职位标签': ', '.join(tags)
        }
    except Exception as e:
        st.error(f"解析职位信息出错: {e}")
        return None


def crawl_jobs(keyword, city):
    setup_directories()
    headers = get_headers()
    base_url = "https://www.shixiseng.com/interns?page={}&type=school&keyword={}&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city={}&internExtend="
    city_encoded = quote(city) if city else ''
    keyword_encoded = quote(keyword) if keyword else ''

    all_jobs = []
    page = 1
    max_pages = 10  # 限制最多爬取的页数
    progress_bar = st.progress(0)

    while page <= max_pages:
        url = base_url.format(page, keyword_encoded, city_encoded)
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            items = soup.select('.intern-wrap.school-point.intern-item')
            if not items:
                st.warning(f"第{page}页未找到职位信息，停止爬取")
                break

            for item in items:
                job_info = extract_job_info(item)
                if job_info:
                    all_jobs.append(job_info)

            # 更新进度条
            progress = min(page / max_pages, 1.0)
            progress_bar.progress(progress)

            # 检查是否有下一页
            if soup.select_one('.btn-next[disabled]'):
                break

            page += 1
            time.sleep(1)  # 礼貌性延时

        except Exception as e:
            st.error(f"爬取第{page}页时出错: {e}")
            break

    # 保存原始数据
    filename = f"data/raw/{keyword or 'all'}_{city or 'all'}_jobs.csv"
    if all_jobs:
        df = pd.DataFrame(all_jobs)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        st.success(f"爬取完成! 共获取{len(all_jobs)}个职位，已保存到 {filename}")
        return df
    else:
        st.error("未爬取到任何职位信息")
        return pd.DataFrame()


# 测试代码
if __name__ == "__main__":
    # 测试爬虫功能
    test_df = crawl_jobs("软件工程师", "上海")
    print(test_df.head())