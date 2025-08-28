"""
爬虫模块
包含智联招聘网站的数据爬取功能
"""

from .zhaopin_spider import ZhiLianSpider, get_spider

__all__ = ['ZhiLianSpider', 'get_spider']