
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取抖音视频的商品ID和链接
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
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
    "Referer": "https://www.douyin.com/",
    "Cookie": cookie,
    "Accept": "application/json, text/plain, */*",
}

def get_product_by_aweme_id(aweme_id):
    """通过视频ID获取商品信息"""
    print(f"🔍 正在获取视频 {aweme_id} 的商品信息...")
    
    # 方法1：使用抖音商品API
    api_url = f"https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={aweme_id}"
    
    try:
        response = requests.get(api_url, headers=headers, timeout=15)
        print(f"API响应状态码：{response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                status_code = data.get("status_code", -1)
                print(f"API状态码：{status_code}")
                
                if status_code == 0:
                    aweme_detail = data.get("aweme_detail", {})
                    
                    # 提取商品信息
                    products = []
                    
                    # 检查promotions字段
                    if "promotions" in aweme_detail:
                        for promo in aweme_detail["promotions"]:
                            product_id = promo.get("product_id", "")
                            if product_id:
                                products.append({
                                    "name": promo.get("title", ""),
                                    "price": str(promo.get("price", "")),
                                    "product_id": product_id,
                                    "url": f"https://haohuo.jinritemai.com/views/product/item?id={product_id}"
                                })
                    
                    # 检查cart字段
                    if "cart" in aweme_detail:
                        cart = aweme_detail["cart"]
                        product_id = cart.get("product_id", "")
                        if product_id:
                            products.append({
                                "name": cart.get("product", {}).get("name", ""),
                                "price": str(cart.get("product", {}).get("price", "")),
                                "product_id": product_id,
                                "url": f"https://haohuo.jinritemai.com/views/product/item?id={product_id}"
                            })
                    
                    # 检查goods_info字段
                    if "goods_info" in aweme_detail:
                        goods_info = aweme_detail["goods_info"]
                        if "goods_list" in goods_info:
                            for good in goods_info["goods_list"]:
                                product_id = good.get("product_id", good.get("goods_id", ""))
                                if product_id:
                                    products.append({
                                        "name": good.get("goods_name", ""),
                                        "price": str(good.get("price", "")),
                                        "product_id": product_id,
                                        "url": good.get("promotion_url", f"https://haohuo.jinritemai.com/views/product/item?id={product_id}")
                                    })
                    
                    if products:
                        print(f"\n✅ 成功提取到 {len(products)} 个商品：")
                        for i, p in enumerate(products, 1):
                            print(f"\n{i}. 商品名称：{p['name']}")
                            if p['price']:
                                try:
                                    price = float(p['price']) / 100
                                    print(f"   价格：¥{price:.2f}")
                                except:
                                    print(f"   价格：{p['price']}")
                            print(f"   商品ID：{p['product_id']}")
                            print(f"   购买链接：{p['url']}")
                        return products
                    else:
                        print("❌ API中未找到商品信息")
                        
            except Exception as e:
                print(f"解析API响应失败：{e}")
                print(f"响应内容：{response.text[:500]}")
    
    except Exception as e:
        print(f"API请求失败：{e}")
    
    # 方法2：解析视频页面
    print("\n🔄 尝试从视频页面解析商品信息...")
    video_url = f"https://www.douyin.com/video/{aweme_id}"
    
    try:
        response = requests.get(video_url, headers=headers, timeout=15)
        
        # 查找商品ID
        product_ids = set()
        
        # 匹配商品ID模式
        patterns = [
            r'product_id\\?[\'"]?\s*[:=]\s*\\?[\'"]?(\d+)\\?[\'"]?',
            r'goods_id\\?[\'"]?\s*[:=]\s*\\?[\'"]?(\d+)\\?[\'"]?',
            r'item/(\d+)',
            r'id=(\d{10,20})'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, response.text)
            for match in matches:
                if match and len(match) >= 10:  # 商品ID一般是10位以上数字
                    product_ids.add(match)
        
        if product_ids:
            print(f"\n✅ 找到 {len(product_ids)} 个商品ID：")
            products = []
            for pid in product_ids:
                products.append({
                    "name": "未获取到名称",
                    "price": "",
                    "product_id": pid,
                    "url": f"https://haohuo.jinritemai.com/views/product/item?id={pid}"
                })
                print(f"- 商品ID：{pid} | 链接：https://haohuo.jinritemai.com/views/product/item?id={pid}")
            return products
        else:
            print("❌ 页面中未找到商品ID")
            
    except Exception as e:
        print(f"页面解析失败：{e}")
    
    return None

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("使用方法：python get_product_id.py <视频ID或链接>")
        sys.exit(1)
    
    input_str = sys.argv[1]
    
    # 提取视频ID
    if "douyin.com/video/" in input_str:
        match = re.search(r'/video/(\d+)', input_str)
        if match:
            aweme_id = match.group(1)
        else:
            aweme_id = input_str.split("/")[-1]
    else:
        aweme_id = input_str
    
    get_product_by_aweme_id(aweme_id)
