import requests
import time
import pandas as pd
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from urllib.parse import quote
import streamlit as st
from utils import setup_directories, create_progress_bar, complete_progress
import concurrent.futures
from threading import Lock
import queue

# 全局锁，用于线程安全的数据操作
data_lock = Lock()
progress_lock = Lock()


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
        degree_tmp = parts[2].strip() if len(parts) > 2 else ''
        degree = parts[3].strip() if len(parts) > 3 else degree_tmp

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
        # 不在子线程中直接调用st.error
        print(f"解析职位信息出错: {e}")
        return None


def crawl_page(args):
    """单页爬取函数，用于线程池"""
    page, keyword_encoded, headers, timeout, delay = args
    url = f"https://www.shixiseng.com/interns?page={page}&type=school&keyword={keyword_encoded}&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="

    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        items = soup.select('.intern-wrap.school-point.intern-item')
        page_jobs = []

        for item in items:
            job_info = extract_job_info(item)
            if job_info:
                page_jobs.append(job_info)

        # 检查是否有下一页
        has_next = True
        next_button = soup.select_one('.btn-next')
        if next_button and 'disabled' in next_button.get('class', []):
            has_next = False

        time.sleep(delay)  # 请求间隔
        return page_jobs, has_next, None

    except requests.exceptions.Timeout:
        error_msg = f"第 {page} 页请求超时，跳过此页"
        return [], True, error_msg
    except requests.exceptions.RequestException as e:
        error_msg = f"第 {page} 页网络请求错误: {e}"
        return [], True, error_msg
    except Exception as e:
        error_msg = f"爬取第 {page} 页时出错: {e}"
        return [], True, error_msg


def crawl_jobs(keyword):
    """关键词爬取 - 使用三线程"""
    setup_directories()
    headers = get_headers()
    keyword_encoded = quote(keyword) if keyword else ''

    all_jobs = []
    all_errors = []  # 收集错误信息
    max_pages = 170  # 初始最大页数
    threads = 10  # 使用线程

    progress_bar, status_text = create_progress_bar()
    status_text.text(f"开始爬取: {keyword or '全部'} 职位... (使用{threads}线程)")

    # 首先获取实际总页数
    try:
        first_page_url = f"https://www.shixiseng.com/interns?page=1&type=school&keyword={keyword_encoded}&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="
        response = requests.get(first_page_url, headers=headers, timeout=13)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        page_links = soup.select('.number')
        if page_links:
            actual_pages = int(page_links[-1].text) if page_links else 1
            max_pages = min(actual_pages, max_pages)  # 使用实际页数和70中的较小值
            status_text.text(f"检测到共有 {max_pages} 页数据，开始爬取...")
    except Exception as e:
        st.warning(f"获取总页数时出错: {e}, 将使用默认最大页数 {max_pages}")

    # 创建页面队列
    page_queue = queue.Queue()
    for page in range(1, max_pages + 1):
        page_queue.put(page)

    def worker():
        nonlocal all_jobs, all_errors
        while not page_queue.empty():
            try:
                page = page_queue.get_nowait()

                # 爬取页面
                page_jobs, has_next, error_msg = crawl_page((page, keyword_encoded, headers, 15, 1))

                # 线程安全地添加数据
                with data_lock:
                    all_jobs.extend(page_jobs)
                    if error_msg:
                        all_errors.append(error_msg)

                # 如果没有下一页，清空队列
                if not has_next:
                    while not page_queue.empty():
                        page_queue.get_nowait()
                    break  # 退出循环，不再处理后续页面

            except queue.Empty:
                break
            except Exception as e:
                error_msg = f"线程处理第 {page} 页时出错: {e}"
                with data_lock:
                    all_errors.append(error_msg)
            finally:
                page_queue.task_done()

    # 启动线程池
    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        # 提交所有任务
        futures = [executor.submit(worker) for _ in range(threads)]

        # 在主线程中更新进度
        while not all(future.done() for future in futures):
            with data_lock:
                remaining_pages = page_queue.qsize()
                completed_pages = max_pages - remaining_pages
                current_progress = completed_pages / max_pages * 90
                status_text.text(
                    f"正在爬取 {completed_pages}/{max_pages} 页，已获取到 {len(all_jobs)} 个职位...")
                progress_bar.progress(int(current_progress))

            time.sleep(0.5)  # 降低更新频率

        # 等待所有任务完成
        concurrent.futures.wait(futures)

    # 显示错误信息
    if all_errors:
        for error in all_errors[-5:]:  # 只显示最后5个错误
            st.warning(error)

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
    """全局数据抓取函数 - 使用三线程"""
    setup_directories()
    headers = get_headers()

    # 获取前端设置
    crawl_settings = st.session_state.get('crawl_settings', {})
    max_pages_config = crawl_settings.get('max_pages', 370)
    delay_time = crawl_settings.get('delay_time', 1.3)
    timeout_setting = crawl_settings.get('timeout', 13)
    threads = 10  # 使用线程

    all_global_jobs = []
    all_errors = []  # 收集错误信息
    progress_bar, status_text = create_progress_bar()
    status_text.text(f"开始全局数据抓取... (使用{threads}线程)")

    # 首先获取总页数
    try:
        first_page_url = "https://www.shixiseng.com/interns?page=1&type=school&keyword=&area=&months=&days=&degree=&official=&enterprise=&salary=-0&publishTime=&sortType=&city=%E5%85%A8%E5%9B%BD&internExtend="
        response = requests.get(first_page_url, headers=headers, timeout=timeout_setting)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        page_links = soup.select('.number')
        if page_links:
            total_pages = int(page_links[-1].text) if page_links else 1
        else:
            total_pages = 1

        status_text.text(f"检测到共有 {total_pages} 页数据，开始爬取...")

    except Exception as e:
        st.error(f"获取总页数时出错: {e}")
        total_pages = max_pages_config
        status_text.text(f"无法获取总页数，将爬取最多 {max_pages_config} 页...")

    max_pages_to_crawl = min(total_pages, max_pages_config)
    st.info(
        f"爬取配置: 实际最大页数={max_pages_to_crawl}, 请求间隔={delay_time}秒, 超时={timeout_setting}秒, 线程数={threads}")

    # 创建页面队列
    page_queue = queue.Queue()
    for page in range(1, max_pages_to_crawl + 1):
        page_queue.put(page)

    successful_pages = 0

    def global_worker():
        nonlocal all_global_jobs, successful_pages, all_errors
        while not page_queue.empty():
            try:
                page = page_queue.get_nowait()

                # 爬取页面
                page_jobs, has_next, error_msg = crawl_page((page, '', headers, timeout_setting, delay_time))

                # 线程安全地更新数据
                with data_lock:
                    all_global_jobs.extend(page_jobs)
                    if page_jobs:
                        successful_pages += 1
                    if error_msg:
                        all_errors.append(error_msg)

                # 如果没有下一页，清空队列
                if not has_next:
                    while not page_queue.empty():
                        page_queue.get_nowait()

            except queue.Empty:
                break
            except Exception as e:
                error_msg = f"线程处理第 {page} 页时出错: {e}"
                with data_lock:
                    all_errors.append(error_msg)
            finally:
                page_queue.task_done()

    # 启动线程池
    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        futures = [executor.submit(global_worker) for _ in range(threads)]

        # 在主线程中更新进度
        while not all(future.done() for future in futures):
            with data_lock:
                current_progress = (max_pages_to_crawl - page_queue.qsize()) / max_pages_to_crawl * 90
                status_text.text(
                    f"正在爬取 {max_pages_to_crawl - page_queue.qsize()}/{max_pages_to_crawl} 页，已获取到 {len(all_global_jobs)} 个职位...")
                progress_bar.progress(int(current_progress))

            time.sleep(0.5)  # 降低更新频率

        concurrent.futures.wait(futures)

    # 显示错误信息
    if all_errors:
        for error in all_errors[-5:]:  # 只显示最后5个错误
            st.warning(error)

    # 数据处理
    if all_global_jobs:
        df = pd.DataFrame(all_global_jobs)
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
                          f"未爬取到任何职位信息，尝试了{max_pages_to_crawl - page_queue.qsize()}页")
        return pd.DataFrame()