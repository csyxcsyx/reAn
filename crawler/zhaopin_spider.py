# crawler/zhaopin_spider.py
import os
import time
import random
import csv
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from config.settings import HEADERS, CITY_CODES, BASE_URL


class ZhaopinSpider:
    def __init__(self, city='北京', keyword='java', max_pages=5, delay=2):
        """
        初始化爬虫

        参数:
            city: 城市名称，默认为'北京'
            keyword: 搜索关键词，默认为'java'
            max_pages: 最大爬取页数，默认为5
            delay: 请求延迟时间(秒)，默认为2秒
        """
        self.city = city
        self.keyword = keyword
        self.max_pages = max_pages
        self.delay = delay
        self.city_code = CITY_CODES.get(city, '530')  # 默认为北京
        self.data = []  # 存储爬取的数据
        self.session = requests.Session()
        self.ua = UserAgent()

        # 确保数据目录存在
        os.makedirs('data/raw', exist_ok=True)
        os.makedirs('data/temp', exist_ok=True)

    def _get_page(self, page):
        """
        获取指定页码的页面内容

        参数:
            page: 页码

        返回:
            BeautifulSoup对象或None(如果请求失败)
        """
        url = BASE_URL.format(city_code=self.city_code, keyword=self.keyword, page=page)

        try:
            # 随机生成User-Agent
            headers = HEADERS.copy()
            headers['User-Agent'] = self.ua.random

            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()  # 检查请求是否成功

            # 检查是否被重定向到验证页面
            if 'verify' in response.url:
                print(f"⚠️ 遇到验证页面，请手动处理: {response.url}")
                return None

            return BeautifulSoup(response.text, 'lxml')
        except requests.exceptions.RequestException as e:
            print(f"❌ 请求页面失败: {e}")
            return None

    def _parse_job_list(self, soup):
        """
        解析职位列表页，提取职位链接

        参数:
            soup: BeautifulSoup对象

        返回:
            职位链接列表
        """
        job_links = []
        job_items = soup.select('.positionlist__list__item')

        if not job_items:
            print("⚠️ 未找到职位列表，页面结构可能已变化")
            return job_links

        for item in job_items:
            link_tag = item.select_one('.positionlist__item__info a')
            if link_tag and 'href' in link_tag.attrs:
                job_links.append(link_tag['href'])

        return job_links

    def _parse_job_detail(self, url):
        """
        解析职位详情页，提取所需信息

        参数:
            url: 职位详情页URL

        返回:
            职位信息字典
        """
        try:
            # 随机生成User-Agent
            headers = HEADERS.copy()
            headers['User-Agent'] = self.ua.random
            headers['Accept'] = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'

            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            # 检查是否被重定向到验证页面
            if 'verify' in response.url:
                print(f"⚠️ 遇到验证页面，请手动处理: {response.url}")
                return None

            soup = BeautifulSoup(response.text, 'lxml')

            # 提取职位信息
            job_info = {
                'city': self.city,
                'keyword': self.keyword,
                'job_title': self._extract_text(soup, '.offer-title'),
                'salary': self._extract_text(soup, '.salary'),
                'experience': self._extract_text(soup, '.job-detail .detail-item:nth-of-type(2)'),
                'education': self._extract_text(soup, '.job-detail .detail-item:nth-of-type(3)'),
                'company': self._extract_text(soup, '.company-info .company-name'),
                'job_description': self._extract_text(soup, '.job-description'),
                'job_url': url
            }

            return job_info
        except requests.exceptions.RequestException as e:
            print(f"❌ 请求职位详情失败: {e}")
            return None

    def _extract_text(self, soup, selector):
        """
        使用CSS选择器提取文本内容

        参数:
            soup: BeautifulSoup对象
            selector: CSS选择器

        返回:
            提取的文本内容，如果找不到则返回空字符串
        """
        element = soup.select_one(selector)
        return element.get_text(strip=True) if element else ''

    def crawl(self):
        """
        执行爬取任务

        返回:
            爬取的数据列表
        """
        print(f"🚀 开始爬取: {self.city}-{self.keyword}，最多{self.max_pages}页")

        for page in range(1, self.max_pages + 1):
            print(f"📄 正在爬取第 {page} 页...")

            # 获取列表页
            soup = self._get_page(page)
            if not soup:
                print(f"⏩ 跳过第 {page} 页")
                continue

            # 解析职位链接
            job_links = self._parse_job_list(soup)
            if not job_links:
                print(f"⏩ 第 {page} 页没有找到职位链接")
                break

            print(f"🔗 在第 {page} 页找到 {len(job_links)} 个职位")

            # 爬取每个职位详情
            for i, link in enumerate(job_links):
                print(f"  正在处理职位 {i + 1}/{len(job_links)}")
                job_info = self._parse_job_detail(link)

                if job_info:
                    self.data.append(job_info)

                # 随机延迟，避免请求过快
                time.sleep(random.uniform(self.delay, self.delay + 1))

            # 页间延迟
            time.sleep(random.uniform(3, 5))

        print(f"✅ 爬取完成! 共获取 {len(self.data)} 个职位信息")
        return self.data

    def save_to_csv(self, filename=None):
        """
        将爬取的数据保存到CSV文件

        参数:
            filename: 文件名，默认为None(自动生成)
        """
        if not self.data:
            print("⚠️ 没有数据可保存")
            return

        if not filename:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"data/raw/{self.city}_{self.keyword}_{timestamp}.csv"

        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=self.data[0].keys())
            writer.writeheader()
            writer.writerows(self.data)

        print(f"💾 数据已保存到: {filename}")