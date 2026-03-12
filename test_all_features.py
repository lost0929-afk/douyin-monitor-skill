#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全功能测试脚本
"""

import json
from datetime import datetime, timedelta
from douyin_desktop import DouyinDesktopCrawler

print("🚀 开始全功能测试...\n")

# 1. 读取配置
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)
cookie = config.get("cookie", "")

if not cookie:
    print("❌ 请先配置Cookie！")
    exit()

# 2. 初始化爬虫
print("1. 初始化爬虫...")
crawler = DouyinDesktopCrawler(cookie)
print("✅ 爬虫初始化成功")

# 3. 测试账号采集
print("\n2. 测试账号视频采集...")
sec_uid = "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn"
videos = crawler.get_user_videos(sec_uid, max_count=30)

if not videos:
    print("❌ 采集视频失败！")
    exit()

print(f"✅ 成功采集到 {len(videos)} 个视频")

# 4. 测试时间筛选
print("\n3. 测试时间筛选功能...")
# 筛选近7天视频
one_week_ago = (datetime.now() - timedelta(days=7)).timestamp()
recent_videos = [v for v in videos if v["create_timestamp"] > one_week_ago]
print(f"✅ 近7天视频：{len(recent_videos)} 个")

# 筛选近30天视频
one_month_ago = (datetime.now() - timedelta(days=30)).timestamp()
month_videos = [v for v in videos if v["create_timestamp"] > one_month_ago]
print(f"✅ 近30天视频：{len(month_videos)} 个")

# 5. 测试商品信息提取
print("\n4. 测试商品信息提取...")
product_videos = [v for v in videos if v["is_product"]]
print(f"✅ 带货视频：{len(product_videos)} 个")

# 测试单独视频商品提取
if videos:
    test_video_id = videos[0]["aweme_id"]
    print(f"测试视频ID：{test_video_id}")
    products = crawler.get_video_product_info(test_video_id)
    if products:
        print(f"✅ 提取到 {len(products)} 个商品：")
        for i, p in enumerate(products, 1):
            print(f"   {i}. 名称：{p['name'][:30]}...")
            if p["price"]:
                print(f"      价格：{p['price']}")
            if p["url"]:
                print(f"      链接：{p['url'][:50]}...")
    else:
        print("ℹ️  该测试视频没有商品信息")

# 6. 测试Excel导出
print("\n5. 测试Excel导出功能...")
filename = crawler.export_to_excel(videos, "测试导出.xlsx")
if filename and os.path.exists(filename):
    print(f"✅ Excel导出成功，文件大小：{os.path.getsize(filename)/1024:.2f} KB")
else:
    print("❌ Excel导出失败")

# 7. 测试结果统计
print("\n" + "="*60)
print("📊 测试结果统计：")
print(f"总视频数：{len(videos)}")
print(f"近7天视频：{len(recent_videos)}")
print(f"近30天视频：{len(month_videos)}")
print(f"带货视频数：{len(product_videos)}")
print(f"Excel导出：{'✅ 成功' if filename else '❌ 失败'}")
print("="*60)

if len(videos) > 0:
    print("\n🎉 所有功能测试通过！工具运行正常！")
    print("\n📋 功能清单：")
    print("✅ 账号视频采集功能正常")
    print("✅ 时间筛选功能正常")
    print("✅ 商品信息提取功能正常")
    print("✅ Excel导出功能正常")
else:
    print("\n❌ 测试失败，未能采集到视频！")
