#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Cookie是否有效
"""

import requests
import json
from bs4 import BeautifulSoup
import re

# 从config.json读取Cookie
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)

cookie = config.get("cookie", "")
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "Referer": "https://www.douyin.com/",
    "Cookie": cookie
}

session = requests.Session()
session.headers.update(headers)

print("🔍 测试Cookie有效性...")
try:
    # 访问抖音主页
    response = session.get("https://www.douyin.com/", timeout=10)
    print(f"主页请求状态码：{response.status_code}")
    
    if "登录" in response.text and "我的" not in response.text:
        print("❌ Cookie无效，未登录")
    else:
        print("✅ Cookie有效，已登录")
    
    # 测试访问目标账号
    sec_uid = "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn"
    url = f"https://www.douyin.com/user/{sec_uid}"
    response = session.get(url, timeout=15)
    print(f"\n账号页面请求状态码：{response.status_code}")
    
    # 提取页面数据
    soup = BeautifulSoup(response.text, "html.parser")
    scripts = soup.find_all("script")
    
    for script in scripts:
        if script.string and "window._ROUTER_DATA" in script.string:
            print("\n✅ 找到页面数据")
            try:
                json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                data = json.loads(json_text)
                print(f"数据结构：{list(data.keys())}")
                
                # 尝试找到视频数据
                if "loaderData" in data:
                    print("loaderData keys:", list(data["loaderData"].keys()))
                    
            except Exception as e:
                print(f"解析数据失败：{str(e)}")
                # 打印部分内容看看
                print(f"前500字符：{script.string[:500]}")
    
    # 尝试调用API接口
    api_url = "https://www.douyin.com/aweme/v1/web/aweme/post/"
    params = {
        "sec_uid": sec_uid,
        "count": 10,
        "offset": 0,
        "source": "0"
    }
    
    print("\n🔍 尝试调用API接口...")
    api_response = session.get(api_url, params=params, timeout=10)
    print(f"API请求状态码：{api_response.status_code}")
    print(f"API响应前1000字符：{api_response.text[:1000]}")
    
except Exception as e:
    print(f"请求失败：{str(e)}")
