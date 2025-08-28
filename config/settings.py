# config/settings.py
HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Connection': 'keep-alive',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
}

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
    '郑州': '719'
}

BASE_URL = 'https://sou.zhaopin.com/?jl={city_code}&kw={keyword}&p={page}'