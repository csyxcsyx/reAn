import requests
import time
import pandas as pd
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from urllib.parse import quote
import streamlit as st
from utils import setup_directories, create_progress_bar, complete_progress
import re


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
    if not salary_str or '面议' in salary_str:
        return None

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


def crawl_jobs(keyword):
    setup_directories()
    headers = get_headers()
    base_url = "https://www.shixiseng.com/interns?page={}&type=school&keyword={}&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="
    keyword_encoded = quote(keyword) if keyword else ''

    all_jobs = []
    page = 1
    max_pages = 10

    progress_bar, status_text = create_progress_bar()
    status_text.text(f"开始爬取: {keyword or '全部'} 职位...")

    while page <= max_pages:
        url = base_url.format(page, keyword_encoded)
        try:
            status_text.text(f"正在爬取第 {page} 页...")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            items = soup.select('.intern-wrap.school-point.intern-item')
            if not items:
                complete_progress(progress_bar, status_text, f"第{page}页未找到职位信息，停止爬取")
                break

            for item in items:
                job_info = extract_job_info(item)
                if job_info:
                    all_jobs.append(job_info)

            progress = min((page / max_pages) * 100, 90)
            progress_bar.progress(int(progress))

            if soup.select_one('.btn-next[disabled]'):
                break

            page += 1
            time.sleep(1)

        except Exception as e:
            complete_progress(progress_bar, status_text, f"爬取第{page}页时出错: {e}")
            break

    filename = f"data/raw/{keyword or 'all'}_jobs.csv"
    if all_jobs:
        df = pd.DataFrame(all_jobs)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        complete_progress(progress_bar, status_text, f"爬取完成! 共获取{len(all_jobs)}个职位")
        return df
    else:
        complete_progress(progress_bar, status_text, "未爬取到任何职位信息")
        return pd.DataFrame()


def crawl_global_data():
    """全局数据抓取函数"""
    setup_directories()
    headers = get_headers()

    # 定义多个热门职位关键词进行全局抓取
    global_keywords = ['']
    all_global_jobs = []

    progress_bar, status_text = create_progress_bar()
    total_keywords = len(global_keywords)

    for index, keyword in enumerate(global_keywords):
        keyword_encoded = quote(keyword) if keyword else ''
        status_text.text(f"正在抓取关键词: {keyword or '全部职位'} ({index + 1}/{total_keywords})")

        page = 1
        max_pages_per_keyword = 13  # 每个关键词最多抓取13页

        while page <= max_pages_per_keyword:
            url = f"https://www.shixiseng.com/interns?page={page}&type=school&keyword={keyword_encoded}&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="

            try:
                response = requests.get(url, headers=headers)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, 'html.parser')

                items = soup.select('.intern-wrap.school-point.intern-item')
                if not items:
                    break

                for item in items:
                    job_info = extract_job_info(item)
                    if job_info:
                        all_global_jobs.append(job_info)

                # 检查是否有下一页
                if soup.select_one('.btn-next[disabled]'):
                    break

                page += 1
                time.sleep(0.5)  # 减少等待时间

            except Exception as e:
                st.error(f"抓取关键词 '{keyword}' 第{page}页时出错: {e}")
                break

        # 更新进度
        progress = ((index + 1) / total_keywords) * 100
        progress_bar.progress(int(progress))

    # 去重处理
    if all_global_jobs:
        df = pd.DataFrame(all_global_jobs)
        df = df.drop_duplicates(subset=['职位名称', '公司名称', '城市'])

        filename = "data/raw/global_jobs.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')

        complete_progress(progress_bar, status_text, f"全局数据抓取完成! 共获取{len(df)}个职位")
        return df
    else:
        complete_progress(progress_bar, status_text, "未爬取到任何全局职位信息")
        return pd.DataFrame()