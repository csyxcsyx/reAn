# test_crawler.py
import time
from crawler.zhaopin_spider import ZhaopinSpider


def test_crawler():
    """测试爬虫功能"""
    print("=== 开始测试智联招聘爬虫 ===")

    # 创建爬虫实例
    spider = ZhaopinSpider(
        city='北京',
        keyword='java',
        max_pages=2,  # 测试时只爬取2页
        delay=1  # 缩短延迟时间用于测试
    )

    # 执行爬取
    start_time = time.time()
    data = spider.crawl()
    elapsed = time.time() - start_time

    print(f"\n⏱ 爬取耗时: {elapsed:.2f}秒")
    print(f"📊 获取职位数量: {len(data)}")

    if data:
        # 打印前3个职位信息
        print("\n前3个职位信息:")
        for i, job in enumerate(data[:3]):
            print(f"\n职位 {i + 1}:")
            print(f"  职位名称: {job['job_title']}")
            print(f"  薪资: {job['salary']}")
            print(f"  经验要求: {job['experience']}")
            print(f"  学历要求: {job['education']}")
            print(f"  公司名称: {job['company']}")
            print(f"  职位描述: {job['job_description'][:100]}...")  # 只显示前100个字符

        # 保存到CSV
        spider.save_to_csv()

    print("\n=== 测试完成 ===")


if __name__ == '__main__':
    test_crawler()