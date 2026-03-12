#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提取近一周视频，重点识别带货视频
"""

from douyin_stable import DouyinStableMonitor
import json
from datetime import datetime, timedelta
import pandas as pd

# 读取配置中的Cookie
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)
cookie = config.get("cookie", "")

monitor = DouyinStableMonitor(cookie)

print("🔍 正在获取账号视频数据...")
sec_uid = "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn"
videos = monitor.get_user_videos(sec_uid, max_count=100)

# 筛选近一周的视频
one_week_ago = (datetime.now() - timedelta(days=7)).timestamp()
recent_videos = [v for v in videos if v["create_timestamp"] > one_week_ago]

# 额外识别带货视频（标题关键词匹配）
print("\n🔍 正在识别带货视频...")
product_keywords = ["下单", "购买", "小黄车", "购物车", "商品", "链接", "福利", "拍一发", "包邮", "券", "到手价", "元", "¥", "多少钱", "价格"]

for video in recent_videos:
    if not video["is_product"]:
        # 检查标题是否有带货关键词
        title = video["title"].lower()
        for keyword in product_keywords:
            if keyword in title:
                video["is_product"] = True
                video["product_names"].append("标题识别：" + keyword)
                break

print(f"\n✅ 提取完成！")
print(f"近一周发布视频总数：{len(recent_videos)} 个")

# 筛选带货视频
product_videos = [v for v in recent_videos if v["is_product"]]
print(f"其中带货视频：{len(product_videos)} 个")

# 提取每个带货视频的商品ID和链接
if product_videos:
    print("\n🛍️  正在提取带货视频的商品信息...")
    for video in product_videos:
        products = monitor.get_product_info(video["aweme_id"])
        if products:
            video["products"] = products
            video["product_count"] = len(products)
            product_ids = [p["product_id"] for p in products]
            video["product_ids"] = ",".join(product_ids)
            video["product_urls"] = "\n".join([p["url"] for p in products])
            print(f"✅ 视频【{video['title'][:30]}...】提取到 {len(products)} 个商品")
        else:
            video["products"] = []
            video["product_count"] = 0
            video["product_ids"] = ""
            video["product_urls"] = ""

# 导出Excel
if recent_videos:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"近一周视频_{timestamp}.xlsx"
    
    # 展开数据
    export_data = []
    for video in recent_videos:
        base = {
            "视频标题": video["title"],
            "发布时间": video["create_time"],
            "是否带货": "是" if video["is_product"] else "否",
            "点赞数": video["like_count"],
            "评论数": video["comment_count"],
            "分享数": video["share_count"],
            "视频链接": video["video_url"]
        }
        
        if video.get("products", []):
            for i, product in enumerate(video["products"]):
                item = base.copy()
                item["商品名称"] = product["name"]
                item["商品价格"] = product["price"]
                item["商品ID"] = product["product_id"]
                item["商品链接"] = product["url"]
                export_data.append(item)
        elif video["product_names"]:
            for i in range(len(video["product_names"])):
                item = base.copy()
                item["商品名称"] = video["product_names"][i] if i < len(video["product_names"]) else ""
                item["商品价格"] = video["product_prices"][i] if i < len(video["product_prices"]) else ""
                item["商品ID"] = ""
                item["商品链接"] = video["product_links"][i] if i < len(video["product_links"]) else ""
                export_data.append(item)
        else:
            item = base.copy()
            item["商品名称"] = ""
            item["商品价格"] = ""
            item["商品链接"] = ""
            export_data.append(item)
    
    df = pd.DataFrame(export_data)
    columns = ["视频标题", "发布时间", "是否带货", "商品名称", "商品价格", "商品ID", "商品链接", "点赞数", "评论数", "分享数", "视频链接"]
    df = df[columns]
    df.to_excel(filename, index=False)
    print(f"📁 数据已导出到：{filename}")

# 打印结果
print("\n📋 近一周视频列表：")
print("="*150)
print(f"| {'序号':<3} | {'视频标题':<60} | {'发布时间':<18} | {'是否带货':<6} | {'点赞数':<6} | {'商品':<20} |")
print("="*150)

for i, video in enumerate(recent_videos, 1):
    title = video["title"][:58] + "..." if len(video["title"]) > 58 else video["title"]
    is_product = "✅" if video["is_product"] else "❌"
    product = video["product_names"][0][:18] + "..." if video["product_names"] else ""
    
    print(f"| {i:<3} | {title:<60} | {video['create_time']:<18} | {is_product:<6} | {video['like_count']:<6} | {product:<20} |")

print("="*150)

# 单独打印带货视频详情
if product_videos:
    print("\n🛍️  带货视频详情：")
    print("-"*100)
    for i, video in enumerate(product_videos, 1):
        print(f"\n{i}. 标题：{video['title']}")
        print(f"   发布时间：{video['create_time']}")
        print(f"   点赞数：{video['like_count']}，评论数：{video['comment_count']}")
        if video["product_names"]:
            print(f"   商品信息：")
            for j, name in enumerate(video["product_names"], 1):
                price = video["product_prices"][j-1] if j-1 < len(video["product_prices"]) else ""
                link = video["product_links"][j-1] if j-1 < len(video["product_links"]) else ""
                print(f"     {j}. {name} | 价格：{price}")
                if link:
                    print(f"        链接：{link[:80]}...")
        print(f"   视频链接：{video['video_url']}")
else:
    print("\nℹ️  近一周没有识别到带货视频")
