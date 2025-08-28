from crawler import get_spider

# 获取爬虫实例
spider = get_spider()

# 爬取所有数据
# jobs = spider.run()

# 或者指定关键词和城市
jobs = spider.run(keywords=['Python'], cities=['上海'])