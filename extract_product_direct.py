#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接提取视频商品信息
"""

import requests
import json
import re
from urllib.parse import urlparse, parse_qs

# 读取配置中的Cookie
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)
cookie = config.get("cookie", "")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.douyin.com/",
    "Cookie": cookie,
    "Accept": "application/json, text/plain, */*",
    "X-Requested-With": "XMLHttpRequest"
}

session = requests.Session()
session.headers.update(headers)

def get_product_info(aweme_id: str):
    """通过API获取商品信息"""
    print(f"🔍 正在获取视频 {aweme_id} 的商品信息...")
    
    try:
        # 方法1：调用商品信息API
        urls = [
            f"https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={aweme_id}",
            f"https://www.douyin.com/aweme/v1/web/goods/detail/?aweme_id={aweme_id}",
            f"https://haohuo.jinritemai.com/aweme/v1/h5/goods/detail/?aweme_id={aweme_id}"
        ]
        
        for url in urls:
            try:
                print(f"尝试API：{url.split('?')[0]}...")
                response = session.get(url, timeout=15)
                if response.status_code == 200:
                    data = response.json()
                    status_code = data.get("status_code", -1)
                    print(f"状态码：{status_code}")
                    
                    if status_code == 0:
                        # 查找商品信息
                        if "goods_info" in data:
                            goods = data["goods_info"]
                            print("\n✅ 找到商品信息：")
                            print(f"商品名称：{goods.get('name', '')}")
                            print(f"价格：¥{goods.get('price', 0)/100}")
                            print(f"销量：{goods.get('sales', '')}")
                            return goods
                        
                        elif "aweme_detail" in data:
                            aweme = data["aweme_detail"]
                            print(f"\n视频标题：{aweme.get('desc', '')}")
                            print(f"是否带货：{aweme.get('with_goods', False)}")
                            
                            # 提取商品
                            products = []
                            if "promotions" in aweme:
                                for promo in aweme["promotions"]:
                                    products.append({
                                        "name": promo.get("title", ""),
                                        "price": promo.get("price", ""),
                                        "url": promo.get("product_url", "")
                                    })
                            
                            if "cart" in aweme:
                                cart = aweme["cart"]
                                if "product" in cart:
                                    products.append({
                                        "name": cart["product"].get("name", ""),
                                        "price": cart["product"].get("price", ""),
                                        "url": f"https://haohuo.jinritemai.com/views/product/item?id={cart.get('product_id', '')}"
                                    })
                            
                            if products:
                                print(f"\n✅ 找到 {len(products)} 个商品：")
                                for i, p in enumerate(products, 1):
                                    print(f"\n{i}. 商品名称：{p['name']}")
                                    if p["price"]:
                                        print(f"   价格：¥{float(p['price'])/100 if p['price'].isdigit() else p['price']}")
                                    if p["url"]:
                                        print(f"   链接：{p['url']}")
                                return products
                        
            except Exception as e:
                print(f"API请求失败：{e}")
                continue
        
        # 方法2：直接访问视频页面提取商品链接
        print("\n尝试直接访问视频页面提取...")
        video_url = f"https://www.douyin.com/video/{aweme_id}"
        response = session.get(video_url, timeout=15)
        
        # 查找商品链接
        page_text = response.text
        
        # 匹配各种商品链接
        patterns = [
            r'https?://haohuo\.jinritemai\.com/views/product/item\?id=\d+',
            r'https?://haohuo\.jinritemai\.com/[^\s"\']+',
            r'https?://item\.jc\.jd\.com/\d+\.html',
            r'https?://detail\.tmall\.com/item\.htm\?id=\d+',
            r'productId["\']\s*[:=]\s*["\']?(\d+)["\']?',
            r'goodsId["\']\s*[:=]\s*["\']?(\d+)["\']?'
        ]
        
        links = set()
        for pattern in patterns:
            matches = re.findall(pattern, page_text)
            for match in matches:
                if match.startswith("http"):
                    links.add(match)
                elif match.isdigit():
                    links.add(f"https://haohuo.jinritemai.com/views/product/item?id={match}")
        
        if links:
            print(f"\n✅ 找到 {len(links)} 个商品链接：")
            for i, link in enumerate(links, 1):
                print(f"{i}. {link}")
            return list(links)
        else:
            # 检查页面是否有购物车相关内容
            keywords = ["小黄车", "购物车", "商品橱窗", "去购买", "立即下单", "点击购买"]
            for keyword in keywords:
                if keyword in page_text:
                    print(f"\n⚠️  页面检测到'{keyword}'，但需要登录后才能查看商品详情")
                    print("ℹ️  建议手动打开视频页面查看商品：https://www.douyin.com/video/{aweme_id}")
                    return None
        
        print("\n❌ 未找到商品信息")
        return None
        
    except Exception as e:
        print(f"提取失败：{str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    video_url = "https://www.douyin.com/user/MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn?modal_id=7613944565347649265"
    
    # 提取视频ID
    parsed = urlparse(video_url)
    if "modal_id=" in video_url:
        aweme_id = parse_qs(parsed.query)["modal_id"][0]
    else:
        match = re.search(r'/video/(\d+)', video_url)
        aweme_id = match.group(1) if match else video_url.split("/")[-1]
    
    get_product_info(aweme_id)
