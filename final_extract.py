#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终版数据提取
"""

import requests
import json
import pandas as pd
from datetime import datetime, timedelta
import re

# 读取配置
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)

cookie = config.get("cookie", "")
sec_uid = "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn"

# 提取Cookie中的必要参数
def get_cookie_value(key):
    match = re.search(fr'{key}=([^;]+)', cookie)
    return match.group(1) if match else ""

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "Referer": f"https://www.douyin.com/user/{sec_uid}",
    "Cookie": cookie,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "sec-ch-ua": '"Not_A Brand";v="99", "Google Chrome";v="109", "Chromium";v="109"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "x-requested-with": "XMLHttpRequest"
}

# 添加鉴权参数
msToken = get_cookie_value("msToken")
a_bogus = get_cookie_value("a_bogus")
webid = get_cookie_value("webid")

print("🔍 正在获取数据...")
print(f"msToken: {msToken[:30]}...")
print(f"a_bogus: {a_bogus[:30]}...")

session = requests.Session()
session.headers.update(headers)

# 直接访问账号页面提取JSON数据
url = f"https://www.douyin.com/user/{sec_uid}"

try:
    response = session.get(url, timeout=20)
    print(f"页面状态码：{response.status_code}")
    
    # 提取页面中的JSON数据
    pattern = re.compile(r'window._ROUTER_DATA\s*=\s*(.*?);', re.DOTALL)
    match = pattern.search(response.text)
    
    if match:
        json_str = match.group(1)
        try:
            data = json.loads(json_str)
            print("✅ 成功解析页面JSON数据")
            
            # 递归查找视频列表
            def find_videos(data):
                results = []
                if isinstance(data, dict):
                    for key, value in data.items():
                        if key == "aweme_list" and isinstance(value, list):
                            results.extend(value)
                        else:
                            results.extend(find_videos(value))
                elif isinstance(data, list):
                    for item in data:
                        results.extend(find_videos(item))
                return results
            
            aweme_list = find_videos(data)
            print(f"找到 {len(aweme_list)} 个视频")
            
            if aweme_list:
                videos = []
                for aweme in aweme_list:
                    if isinstance(aweme, dict) and "aweme_id" in aweme:
                        create_time = datetime.fromtimestamp(aweme.get("create_time", 0))
                        if create_time >= datetime.now() - timedelta(days=30):
                            is_product = aweme.get("with_goods", False)
                            video_info = {
                                "视频ID": aweme.get("aweme_id", ""),
                                "视频标题": aweme.get("desc", ""),
                                "发布时间": create_time.strftime("%Y-%m-%d %H:%M:%S"),
                                "点赞数": aweme.get("statistics", {}).get("digg_count", 0),
                                "评论数": aweme.get("statistics", {}).get("comment_count", 0),
                                "分享数": aweme.get("statistics", {}).get("share_count", 0),
                                "是否带货": "是" if is_product else "否",
                                "视频链接": f"https://www.douyin.com/video/{aweme.get('aweme_id', '')}"
                            }
                            videos.append(video_info)
                
                # 去重
                unique_videos = []
                seen = set()
                for v in videos:
                    if v["视频ID"] not in seen:
                        seen.add(v["视频ID"])
                        unique_videos.append(v)
                
                if unique_videos:
                    df = pd.DataFrame(unique_videos)
                    filename = f"抖音近一个月视频_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                    df.to_excel(filename, index=False)
                    print(f"\n✅ 成功！共提取{len(unique_videos)}个近一个月的视频")
                    print(f"📊 带货视频数量：{len([v for v in unique_videos if v['是否带货'] == '是'])}")
                    print(f"📁 文件保存为：{filename}")
                    
                    # 打印结果
                    print("\n📋 视频列表：")
                    for i, v in enumerate(unique_videos, 1):
                        print(f"{i}. 【{v['是否带货']}】{v['视频标题'][:40]} | {v['发布时间']} | 点赞：{v['点赞数']}")
                else:
                    print("\n❌ 近一个月没有视频数据")
            else:
                print("\n❌ 未找到视频数据")
                
                # 保存页面内容用于分析
                with open("page_content.html", "w", encoding="utf-8") as f:
                    f.write(response.text[:20000])
                print("已保存页面前2万字符到page_content.html")
                
        except json.JSONDecodeError as e:
            print(f"JSON解析失败：{e}")
            print(f"JSON前500字符：{json_str[:500]}")
    else:
        print("❌ 未找到ROUTER_DATA")
        # 检查是否需要验证码
        if "验证码" in response.text or "滑块" in response.text:
            print("⚠️  触发了验证码，需要手动验证")
        
except Exception as e:
    print(f"请求失败：{str(e)}")
    import traceback
    traceback.print_exc()
