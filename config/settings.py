import os
from pathlib import Path

# 基础路径配置
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
RAW_DATA_DIR = DATA_DIR / 'raw'
PROCESSED_DATA_DIR = DATA_DIR / 'processed'
TEMP_DATA_DIR = DATA_DIR / 'temp'

# 创建数据目录
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, TEMP_DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# 爬虫配置 - 更新URL格式和headers
CRAWLER_CONFIG = {
    'base_url': 'https://sou.zhaopin.com/',
    'search_url': 'https://sou.zhaopin.com/?jl={city_code}&kw={keyword}&p={page}',
    'detail_url': 'https://jobs.zhaopin.com/',
    'timeout': 30,
    'max_retries': 3,
    'delay_range': (1, 3),
    'max_pages': 50,

    # 更新headers配置
    'headers': {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Cache-Control': 'max-age=0',
    }
}

# 城市代码映射（更新更全的列表）
CITY_CODES = {
    '全国': '0',
    '北京': '530',
    '上海': '538',
    '广州': '763',
    '深圳': '765',
    '杭州': '653',
    '南京': '635',
    '苏州': '639',
    '成都': '801',
    '武汉': '736',
    '西安': '854',
    '重庆': '551',
    '天津': '531',
    '长沙': '749',
    '郑州': '719',
    '青岛': '703',
    '宁波': '654',
    '大连': '600',
    '厦门': '682',
    '合肥': '664',
    '佛山': '768'
}

# 关键词列表
KEYWORDS = [
    'Python', 'Java', '前端', '后端', '数据分析',
    '机器学习', '人工智能', '大数据', '运维', '测试',
    'Java开发', 'Python开发', 'Web前端', '后端开发'
]

# 数据存储配置
DATA_FILE = RAW_DATA_DIR / 'zhaopin_data.csv'