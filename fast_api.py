#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音API快速获取数据
"""

import requests
import json
import pandas as pd
from datetime import datetime, timedelta

# 从config读取Cookie
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)

cookie = config.get("cookie", "")
sec_uid = "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn"

headers = {
    "User-Agent": "com.ss.android.ugc.aweme/270201 (Linux; U; Android 12; zh_CN; M2102K1AC; Build/SKQ1.211006.001; Cronet/TTNetVersion:b4d72d21 2023-07-06 QuicVersion:539d421a 2023-05-24)",
    "Cookie": cookie,
    "Accept-Encoding": "gzip",
    "X-Requested-With": "XMLHttpRequest"
}

session = requests.Session()
session.headers.update(headers)

print("🔍 正在调用抖音API获取视频数据...")

# 调用移动端API
url = "https://www.iesdouyin.com/aweme/v1/web/aweme/post/"
params = {
    "sec_uid": sec_uid,
    "count": 50,
    "offset": 0,
    "source": 0,
    "max_cursor": 0,
    "min_cursor": 0,
    "aid": 6383,
    "app_name": "aweme",
    "version_code": "270201",
    "version_name": "27.2.1"
}

try:
    response = session.get(url, params=params, timeout=15)
    print(f"API响应状态码：{response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        aweme_list = data.get("aweme_list", [])
        print(f"获取到 {len(aweme_list)} 个视频")
        
        if aweme_list:
            videos = []
            for aweme in aweme_list:
                create_time = datetime.fromtimestamp(aweme.get("create_time", 0))
                # 只保留近一个月
                if create_time >= datetime.now() - timedelta(days=30):
                    is_product = aweme.get("with_goods", False)
                    product_links = []
                    if is_product:
                        if "promotions" in aweme:
                            for promo in aweme.get("promotions", []):
                                product_links.append(promo.get("product_url", ""))
                        if "cart" in aweme:
                            cart = aweme.get("cart", {})
                            if "product_id" in cart:
                                product_links.append(f"https://haohuo.jinritemai.com/views/product/item?id={cart.get('product_id')}")
                    
                    video_info = {
                        "视频ID": aweme.get("aweme_id", ""),
                        "视频标题": aweme.get("desc", ""),
                        "发布时间": create_time.strftime("%Y-%m-%d %H:%M:%S"),
                        "点赞数": aweme.get("statistics", {}).get("digg_count", 0),
                        "评论数": aweme.get("statistics", {}).get("comment_count", 0),
                        "分享数": aweme.get("statistics", {}).get("share_count", 0),
                        "是否带货": "是" if is_product else "否",
                        "商品链接": "\n".join([link for link in product_links if link]),
                        "视频链接": f"https://www.douyin.com/video/{aweme.get('aweme_id', '')}"
                    }
                    videos.append(video_info)
            
            # 保存Excel
            if videos:
                df = pd.DataFrame(videos)
                filename = f"抖音账号近一个月视频_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                df.to_excel(filename, index=False)
                print(f"\n✅ 提取完成！共找到{len(videos)}个近一个月的视频")
                print(f"📊 其中带货视频：{len([v for v in videos if v['是否带货'] == '是'])}个")
                print(f"📁 文件已保存：{filename}")
                
                # 打印预览
                print("\n📋 预览：")
                for i, v in enumerate(videos[:10], 1):
                    print(f"{i}. 【{v['是否带货']}】{v['视频标题'][:30]}... | {v['发布时间']} | 点赞：{v['点赞数']}")
                    if v['商品链接']:
                        print(f"   商品链接：{v['商品链接'][:100]}...")
            else:
                print("\n❌ 近一个月没有视频")
        else:
            print("\n❌ 未获取到视频列表")
    else:
        print(f"请求失败，状态码：{response.status_code}")
        print(f"响应内容：{response.text[:1000]}")
        
except Exception as e:
    print(f"请求失败：{str(e)}")
    import traceback
    traceback.print_exc()
