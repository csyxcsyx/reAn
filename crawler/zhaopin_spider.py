import requests
import pandas as pd
import time
import logging
import random
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from pathlib import Path

from config.settings import CRAWLER_CONFIG, CITY_CODES, KEYWORDS, DATA_FILE
from crawler.user_agents import get_random_user_agent

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ZhiLianSpider:
    def __init__(self):
        self.session = requests.Session()
        # 设置基础headers
        self.session.headers.update(CRAWLER_CONFIG['headers'])
        self.data = []

    def get_headers(self):
        """获取完整的请求头，包含随机User-Agent"""
        headers = CRAWLER_CONFIG['headers'].copy()
        headers['User-Agent'] = get_random_user_agent()
        headers['Referer'] = CRAWLER_CONFIG['base_url']
        return headers

    def make_request(self, url: str, retry_count: int = 0) -> Optional[requests.Response]:
        """发送HTTP请求"""
        try:
            headers = self.get_headers()
            response = self.session.get(
                url,
                headers=headers,
                timeout=CRAWLER_CONFIG['timeout']
            )
            response.raise_for_status()

            # 检查是否被反爬
            if "验证" in response.text or "antispider" in response.text:
                logger.warning("检测到反爬机制，可能需要调整策略")
                return None

            return response
        except requests.RequestException as e:
            if retry_count < CRAWLER_CONFIG['max_retries']:
                logger.warning(f"请求失败，第{retry_count + 1}次重试: {e}")
                time.sleep(2 ** retry_count)  # 指数退避
                return self.make_request(url, retry_count + 1)
            else:
                logger.error(f"请求失败，已达最大重试次数: {e}")
                return None

    def parse_job_list(self, html: str, keyword: str, city: str) -> List[Dict]:
        """解析职位列表页 - 根据参考代码调整字段"""
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []

        # 使用参考代码中的选择器
        job_items = soup.select('.contentpile__content__wrapper .contentpile__content__item')

        for item in job_items:
            try:
                # 获取所有基础信息项
                location_items = item.select('.jobinfo__other-info-item')

                job = {
                    'job_title': self._get_text(item, '.jobinfo__name'),
                    'company': self._get_text(item, '.companyinfo__name'),
                    'salary': self._get_text(item, '.jobinfo__salary'),
                    'location': location_items[0].get_text(strip=True) if len(location_items) > 0 else '',
                    'experience': location_items[1].get_text(strip=True) if len(location_items) > 1 else '',
                    'education': location_items[2].get_text(strip=True) if len(location_items) > 2 else '',
                    'job_url': self._get_attr(item, '.jobinfo__name', 'href'),
                    'company_url': self._get_attr(item, '.companyinfo__name', 'href'),
                    'welfare': self._get_text(item, '.welfare__item'),
                    'publish_time': self._get_text(item, '.jobinfo__time'),
                    'search_keyword': keyword,
                    'search_city': city,
                    'crawl_time': pd.Timestamp.now()
                }

                # 添加招聘岗位基础信息字段
                job['basic_info'] = f"{job['job_title']}|{job['company']}|{job['location']}"

                jobs.append(job)
            except Exception as e:
                logger.warning(f"解析职位信息失败: {e}")
                continue

        return jobs

    def _get_text(self, element, selector: str, default: str = '') -> str:
        """获取元素文本"""
        selected = element.select_one(selector)
        return selected.get_text(strip=True) if selected else default

    def _get_attr(self, element, selector: str, attr: str, default: str = '') -> str:
        """获取元素属性"""
        selected = element.select_one(selector)
        return selected.get(attr, default) if selected else default

    def crawl_keyword_city(self, keyword: str, city: str = '全国') -> List[Dict]:
        """爬取特定关键词和城市的职位"""
        all_jobs = []
        city_code = CITY_CODES.get(city, '0')

        for page in range(1, CRAWLER_CONFIG['max_pages'] + 1):
            # 构建正确的URL格式
            url = CRAWLER_CONFIG['search_url'].format(
                city_code=city_code,
                keyword=requests.utils.quote(keyword),
                page=page
            )

            logger.info(f"正在爬取: {keyword} - {city} - 第{page}页 - {url}")

            response = self.make_request(url)
            if not response:
                logger.warning(f"第{page}页爬取失败")
                break

            # 检查是否到达末页
            if "暂无符合条件" in response.text:
                logger.info(f"第{page}页没有找到职位，停止爬取")
                break

            jobs = self.parse_job_list(response.text, keyword, city)
            if not jobs:
                logger.info(f"第{page}页解析到0个职位，停止爬取")
                break

            all_jobs.extend(jobs)

            # 随机延迟，避免被封
            delay = random.uniform(*CRAWLER_CONFIG['delay_range'])
            time.sleep(delay)

        return all_jobs

    def save_data(self, jobs: List[Dict], filename: Path = DATA_FILE):
        """保存数据到CSV文件 - 调整字段顺序以匹配参考代码"""
        if not jobs:
            logger.warning("没有数据可保存")
            return

        # 定义字段顺序
        columns = [
            'job_title', 'company', 'salary', 'location',
            'experience', 'education', 'job_url', 'company_url',
            'basic_info', 'welfare', 'publish_time',
            'search_keyword', 'search_city', 'crawl_time'
        ]

        df = pd.DataFrame(jobs)

        # 确保所有字段都存在
        for col in columns:
            if col not in df.columns:
                df[col] = ''

        # 按指定顺序排列字段
        df = df[columns]

        # 重命名列名为中文（可选）
        column_mapping = {
            'job_title': '岗位名称',
            'company': '公司名称',
            'salary': '薪资范围',
            'location': '岗位地址',
            'experience': '工作经验',
            'education': '学历要求',
            'job_url': '岗位链接',
            'company_url': '公司链接',
            'basic_info': '招聘岗位基础信息',
            'welfare': '福利待遇',
            'publish_time': '发布时间',
            'search_keyword': '搜索关键词',
            'search_city': '搜索城市',
            'crawl_time': '爬取时间'
        }

        df.rename(columns=column_mapping, inplace=True)

        # 如果文件已存在，追加数据
        if filename.exists():
            existing_df = pd.read_csv(filename)
            df = pd.concat([existing_df, df], ignore_index=True)

        df.to_csv(filename, index=False, encoding='utf-8-sig')
        logger.info(f"数据已保存到: {filename}, 共{len(df)}条记录")

    def run(self, keywords: List[str] = None, cities: List[str] = None):
        """运行爬虫"""
        if keywords is None:
            keywords = KEYWORDS
        if cities is None:
            cities = list(CITY_CODES.keys())

        all_jobs = []

        for keyword in keywords:
            for city in cities:
                logger.info(f"开始爬取: {keyword} - {city}")

                jobs = self.crawl_keyword_city(keyword, city)
                all_jobs.extend(jobs)

                logger.info(f"完成爬取: {keyword} - {city}, 获取{len(jobs)}个职位")

                # 保存每个关键词和城市的数据
                self.save_data(jobs)

                time.sleep(2)  # 城市间延迟

        # 保存所有数据
        self.save_data(all_jobs)
        return all_jobs


# 单例模式
spider_instance = None


def get_spider():
    """获取爬虫实例"""
    global spider_instance
    if spider_instance is None:
        spider_instance = ZhiLianSpider()
    return spider_instance


def main():
    """主函数"""
    spider = get_spider()

    # 示例：爬取Java开发在北京和上海的职位
    jobs = spider.run(keywords=['Java开发'], cities=['北京', '上海'])

    print(f"爬取完成，共获取{len(jobs)}个职位")
    if jobs:
        print("示例数据:")
        for i, job in enumerate(jobs[:3]):
            print(f"{i + 1}. {job['job_title']} - {job['company']} - {job['salary']}")


if __name__ == "__main__":
    main()