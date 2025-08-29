# test.py - 爬虫模块测试
import pandas as pd
from crawler import ShixisengCrawler


def test_crawler():
    """测试爬虫模块功能"""
    print("🚀 开始测试爬虫模块...")

    # 初始化爬虫
    crawler = ShixisengCrawler()

    # 测试单页爬取
    print("\n📄 测试单页爬取...")
    jobs = crawler.get_job_list("数据分析", "全国", 1)

    if jobs:
        print(f"✅ 成功爬取 {len(jobs)} 个职位")

        # 显示前3个职位信息
        for i, job in enumerate(jobs[:3]):
            print(f"\n{i + 1}. {job['title']}")
            print(f"   公司: {job['company']}")
            print(f"   薪资: {job['salary']}")
            print(f"   城市: {job['city']}")

        # 测试详情页爬取（测试第一个职位）
        print("\n🔍 测试详情页爬取...")
        if jobs and jobs[0]['detail_url']:
            detail = crawler.get_job_detail(jobs[0]['detail_url'])
            if detail:
                print("✅ 详情页爬取成功")
                if detail.get('job_detail'):
                    print(f"   描述长度: {len(detail['job_detail'])} 字符")
            else:
                print("❌ 详情页爬取失败")

        # 测试完整爬取流程
        print("\n📊 测试完整爬取流程...")
        df = crawler.crawl("Python", "全国", pages=2)

        if df is not None and not df.empty:
            print(f"✅ 完整爬取成功，获取 {len(df)} 条数据")
            print(f"   列名: {list(df.columns)}")
            print(f"   数据样例:")
            print(df[['title', 'company', 'city', 'salary']].head(2).to_string(index=False))
        else:
            print("❌ 完整爬取失败")

    else:
        print("❌ 爬取失败，请检查网络连接或网站结构变化")


if __name__ == "__main__":
    test_crawler()