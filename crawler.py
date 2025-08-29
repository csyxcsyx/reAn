import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ShixisengCrawler:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36 Edg/139.0.0.0',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

        # 实习僧字体反爬虫映射 :cite[1]:cite[8]
        self.font_dict = {
            '\ueae5': '0', '\ueff5': '1', '\uf17d': '2', '\ue5f2': '3',
            '\uf5ce': '4', '\uf5e8': '5', '\uef8f': '6', '\ue64a': '7',
            '\ued3c': '8', '\uf775': '9', '': '0', '': '1', '': '2',
            '': '3', '': '4', '': '5', '': '6', '': '7', '': '8',
            '': '9'
        }

    def decode_font_text(self, text: str) -> str:
        """解码字体反爬虫的文本"""
        for key, value in self.font_dict.items():
            text = text.replace(key, value)
        return text

    def get_job_list(self, keyword: str, city: str, page: int) -> Optional[List[Dict]]:
        """获取职位列表"""
        try:
            url = f"https://www.shixiseng.com/interns"
            params = {
                'keyword': keyword,
                'city': city,
                'page': page,
                'type': 'intern'
            }

            response = self.session.get(url, params=params, timeout=10)
            response.encoding = 'utf-8'

            if response.status_code != 200:
                logger.warning(f"请求失败，状态码: {response.status_code}")
                return None

            # 解码字体反爬虫
            decoded_text = self.decode_font_text(response.text)
            soup = BeautifulSoup(decoded_text, 'html.parser')

            jobs = []
            job_items = soup.find_all('div', class_='intern-wrap')

            for item in job_items:
                try:
                    # 提取职位信息
                    title_elem = item.find('a', class_='title')
                    title = title_elem.get('title', '').strip() if title_elem else ''

                    # 提取薪资信息
                    salary_elem = item.find('span', class_='day')
                    salary = salary_elem.text.strip() if salary_elem else '面议'

                    # 提取城市信息
                    city_elem = item.find('span', class_='city')
                    city_name = city_elem.text.strip() if city_elem else ''

                    # 提取学历要求
                    education = '不限'
                    education_elems = item.find_all('span', class_='font')
                    for elem in education_elems:
                        text = elem.text.strip()
                        if '本科' in text or '硕士' in text or '博士' in text or '大专' in text:
                            education = text
                            break

                    # 提取公司信息
                    company_elem = item.find('a', class_='title')
                    company = company_elem.text.strip() if company_elem else ''

                    # 提取职位详情链接
                    link_elem = item.find('a', class_='title')
                    detail_url = link_elem.get('href', '') if link_elem else ''
                    if detail_url and not detail_url.startswith('http'):
                        detail_url = 'https://www.shixiseng.com' + detail_url

                    job_info = {
                        'title': title,
                        'salary': salary,
                        'city': city_name,
                        'education': education,
                        'company': company,
                        'detail_url': detail_url,
                        'crawl_time': pd.Timestamp.now()
                    }

                    jobs.append(job_info)

                except Exception as e:
                    logger.error(f"解析职位项时出错: {e}")
                    continue

            return jobs

        except Exception as e:
            logger.error(f"获取职位列表时出错: {e}")
            return None

    def get_job_detail(self, url: str) -> Optional[Dict]:
        """获取职位详细信息"""
        try:
            if not url:
                return None

            response = self.session.get(url, timeout=10)
            response.encoding = 'utf-8'

            if response.status_code != 200:
                return None

            # 解码字体反爬虫
            decoded_text = self.decode_font_text(response.text)
            soup = BeautifulSoup(decoded_text, 'html.parser')

            # 提取职位描述
            job_detail = ''
            detail_elem = soup.find('div', class_='job_detail')
            if detail_elem:
                job_detail = detail_elem.get_text('\n', strip=True)

            # 提取其他信息
            requirements = {}
            requirement_elems = soup.find_all('div', class_='job_require')
            for elem in requirement_elems:
                spans = elem.find_all('span')
                for span in spans:
                    text = span.text.strip()
                    if '实习时间' in text:
                        requirements['duration'] = text.replace('实习时间：', '')
                    elif '转正机会' in text:
                        requirements['conversion'] = text.replace('转正机会：', '')
                    elif '每周天数' in text:
                        requirements['days_per_week'] = text.replace('每周天数：', '')

            return {
                'job_detail': job_detail,
                **requirements
            }

        except Exception as e:
            logger.error(f"获取职位详情时出错: {e}")
            return None

    def crawl(self, keyword: str, city: str, pages: int = 5) -> pd.DataFrame:
        """爬取数据主函数"""
        all_jobs = []

        for page in range(1, pages + 1):
            logger.info(f"正在爬取第 {page} 页...")

            jobs = self.get_job_list(keyword, city, page)
            if not jobs:
                logger.warning(f"第 {page} 页没有获取到数据")
                continue

            for job in jobs:
                # 获取详细信息
                detail_info = self.get_job_detail(job['detail_url'])
                if detail_info:
                    job.update(detail_info)

                all_jobs.append(job)

                # 随机延迟，避免被封IP
                time.sleep(random.uniform(1, 3))

            # 页间延迟
            time.sleep(random.uniform(2, 5))

        # 转换为DataFrame
        df = pd.DataFrame(all_jobs)
        return df