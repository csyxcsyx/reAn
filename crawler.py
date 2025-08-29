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
    """全局数据抓取函数 - 直接爬取所有页面（增强版）"""
    setup_directories()
    headers = get_headers()

    all_global_jobs = []

    progress_bar, status_text = create_progress_bar()
    status_text.text("开始全局数据抓取...")

    # 首先获取总页数（多种方法尝试）
    total_pages = 1
    try:
        first_page_url = "https://www.shixiseng.com/interns?page=1&type=school&keyword=&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="
        response = requests.get(first_page_url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # 方法1：通过分页按钮获取总页数
        page_buttons = soup.select('.number')
        if page_buttons:
            total_pages = int(page_buttons[-1].text)
        else:
            # 方法2：通过最后一页按钮获取
            last_page_btn = soup.select_one('.btn-next')
            if last_page_btn and last_page_btn.get('href'):
                # 从href中提取页数
                import re
                match = re.search(r'page=(\d+)', last_page_btn.get('href', ''))
                if match:
                    total_pages = int(match.group(1))

            # 方法3：通过职位数量估算（每页通常20个职位）
            total_jobs_elem = soup.select_one('.total.j_tip')
            if total_jobs_elem:
                match = re.search(r'(\d+)', total_jobs_elem.text)
                if match:
                    total_jobs = int(match.group(1))
                    total_pages = max(1, (total_jobs + 19) // 20)  # 向上取整

        status_text.text(f"检测到共有 {total_pages} 页数据，开始爬取...")

    except Exception as e:
        st.warning(f"获取总页数时出错: {e}，将尝试爬取前50页")
        total_pages = 50

    # 设置最大爬取页数限制
    max_pages_to_crawl = min(total_pages, 1000)

    # 开始爬取每一页
    current_page = 1
    successful_pages = 0

    while current_page <= max_pages_to_crawl:
        url = f"https://www.shixiseng.com/interns?page={current_page}&type=school&keyword=&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="

        try:
            status_text.text(f"正在爬取第 {current_page}/{max_pages_to_crawl} 页...")
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()

            # 检查是否返回了有效内容
            if len(response.text) < 1000:
                status_text.text(f"第 {current_page} 页返回内容过少，可能已到达末尾")
                break

            soup = BeautifulSoup(response.text, 'html.parser')

            items = soup.select('.intern-wrap.school-point.intern-item')
            if not items:
                status_text.text(f"第 {current_page} 页未找到职位信息，停止爬取")
                break

            page_jobs_count = 0
            for item in items:
                job_info = extract_job_info(item)
                if job_info:
                    all_global_jobs.append(job_info)
                    page_jobs_count += 1

            successful_pages += 1
            status_text.text(f"第 {current_page}/{max_pages_to_crawl} 页完成，获取 {page_jobs_count} 个职位")

            # 更新进度
            progress = (current_page / max_pages_to_crawl) * 100
            progress_bar.progress(int(progress))

            # 检查是否应该停止（空页或错误页）
            if page_jobs_count == 0:
                status_text.text("连续获取到空页面，停止爬取")
                break

            current_page += 1
            time.sleep(1.5)  # 添加延迟避免请求过快

        except requests.exceptions.Timeout:
            st.warning(f"第 {current_page} 页请求超时，跳过此页")
            current_page += 1
            time.sleep(3)
        except requests.exceptions.RequestException as e:
            st.error(f"网络请求错误（第{current_page}页）: {e}")
            time.sleep(3)
            current_page += 1
        except Exception as e:
            st.error(f"爬取第{current_page}页时出错: {e}")
            current_page += 1
            time.sleep(2)

    # 数据处理
    if all_global_jobs:
        df = pd.DataFrame(all_global_jobs)

        # 去重处理
        initial_count = len(df)
        df = df.drop_duplicates(subset=['职位名称', '公司名称', '城市'])
        final_count = len(df)

        filename = "data/raw/global_jobs.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')

        complete_progress(progress_bar, status_text,
                          f"全局数据抓取完成! 共爬取{successful_pages}页，获取{initial_count}个职位，去重后{final_count}个职位")
        return df
    else:
        complete_progress(progress_bar, status_text,
                          f"未爬取到任何职位信息，尝试了{current_page - 1}页")
        return pd.DataFrame()