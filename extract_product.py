#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提取单个视频的带货信息
"""

import requests
import json
import re
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs

# 读取配置中的Cookie
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)
cookie = config.get("cookie", "")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.douyin.com/",
    "Cookie": cookie,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2"
}

session = requests.Session()
session.headers.update(headers)

def extract_video_product_info(video_url: str):
    """提取视频的带货信息"""
    print(f"🔍 正在提取视频：{video_url} 的带货信息...")
    
    try:
        # 提取视频ID
        if "modal_id=" in video_url:
            parsed = urlparse(video_url)
            aweme_id = parse_qs(parsed.query)["modal_id"][0]
        else:
            match = re.search(r'/video/(\d+)', video_url)
            aweme_id = match.group(1) if match else video_url.split("/")[-1]
        
        print(f"视频ID：{aweme_id}")
        
        # 访问视频页面
        url = f"https://www.douyin.com/video/{aweme_id}"
        response = session.get(url, timeout=15)
        print(f"页面请求状态码：{response.status_code}")
        
        # 提取页面中的JSON数据
        soup = BeautifulSoup(response.text, "html.parser")
        scripts = soup.find_all("script")
        
        product_info = {
            "video_title": "",
            "author": "",
            "is_product": False,
            "products": [],
            "video_url": url
        }
        
        for script in scripts:
            if script.string and "window._ROUTER_DATA" in script.string:
                try:
                    json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                    data = json.loads(json_text)
                    
                    # 查找视频详情
                    def find_aweme_detail(data):
                        if isinstance(data, dict):
                            if "aweme_detail" in data:
                                return data["aweme_detail"]
                            for key, value in data.items():
                                if key in ["aweme", "video", "item"] and isinstance(value, dict) and "desc" in value:
                                    return value
                                res = find_aweme_detail(value)
                                if res:
                                    return res
                        elif isinstance(data, list):
                            for item in data:
                                res = find_aweme_detail(item)
                                if res:
                                    return res
                        return None
                    
                    aweme_detail = find_aweme_detail(data)
                    if aweme_detail:
                        product_info["video_title"] = aweme_detail.get("desc", "")
                        product_info["author"] = aweme_detail.get("author", {}).get("nickname", "")
                        product_info["is_product"] = aweme_detail.get("with_goods", False)
                        
                        print(f"\n📝 视频标题：{product_info['video_title']}")
                        print(f"👤 作者：{product_info['author']}")
                        print(f"🛍️  是否带货：{'是' if product_info['is_product'] else '否'}")
                        
                        # 提取商品信息
                        products = []
                        
                        # 1. 提取promotions
                        if "promotions" in aweme_detail:
                            for promo in aweme_detail["promotions"]:
                                product = {
                                    "name": promo.get("title", ""),
                                    "price": str(promo.get("price", "")),
                                    "url": promo.get("product_url", ""),
                                    "image": promo.get("img", {}).get("url_list", [""])[0],
                                    "sales": promo.get("sales", "")
                                }
                                products.append(product)
                        
                        # 2. 提取cart信息
                        if "cart" in aweme_detail:
                            cart = aweme_detail["cart"]
                            if "product" in cart:
                                product = cart["product"]
                                products.append({
                                    "name": product.get("name", ""),
                                    "price": str(product.get("price", "")),
                                    "url": f"https://haohuo.jinritemai.com/views/product/item?id={cart.get('product_id', '')}",
                                    "image": product.get("img", {}).get("url_list", [""])[0]
                                })
                        
                        # 3. 提取goods信息
                        if "goods_info" in aweme_detail:
                            goods_info = aweme_detail["goods_info"]
                            if "goods_list" in goods_info:
                                for good in goods_info["goods_list"]:
                                    products.append({
                                        "name": good.get("goods_name", ""),
                                        "price": str(good.get("price", "")),
                                        "url": good.get("promotion_url", ""),
                                        "image": good.get("goods_image", ""),
                                        "sales": good.get("sales_count", "")
                                    })
                        
                        # 4. 查找页面中的商品链接
                        if not products:
                            # 尝试从页面内容中提取商品链接
                            page_text = response.text
                            product_links = re.findall(r'https?://haohuo\.jinritemai\.com/[^\s"\']+', page_text)
                            product_links.extend(re.findall(r'https?://item\.jc\.jd\.com/[^\s"\']+', page_text))
                            product_links.extend(re.findall(r'https?://detail\.tmall\.com/[^\s"\']+', page_text))
                            
                            for link in set(product_links):
                                products.append({
                                    "name": "商品链接",
                                    "price": "",
                                    "url": link
                                })
                        
                        product_info["products"] = products
                        break
                    
                except Exception as e:
                    print(f"解析JSON失败：{e}")
                    # 打印部分内容调试
                    print(f"JSON前500字符：{script.string[:500]}")
        
        # 输出结果
        print("\n" + "="*80)
        if product_info["products"]:
            print(f"✅ 成功提取到 {len(product_info['products'])} 个商品：")
            for i, p in enumerate(product_info["products"], 1):
                print(f"\n{i}. 商品名称：{p['name']}")
                if p["price"]:
                    # 价格转换为元
                    try:
                        price = float(p["price"]) / 100 if len(p["price"]) > 2 else p["price"]
                        print(f"   价格：¥{price}")
                    except:
                        print(f"   价格：{p['price']}")
                if p["url"]:
                    print(f"   购买链接：{p['url']}")
                if p.get("sales"):
                    print(f"   销量：{p['sales']}")
        else:
            print("❌ 未提取到商品信息")
            # 检查是否有购物车按钮
            if "购物车" in response.text or "小黄车" in response.text or "商品橱窗" in response.text:
                print("ℹ️  页面检测到购物车元素，但需要登录后查看商品详情")
        
        print("="*80)
        
        # 保存到文件
        if product_info["products"]:
            with open(f"商品信息_{aweme_id}.json", "w", encoding="utf-8") as f:
                json.dump(product_info, f, ensure_ascii=False, indent=2)
            print(f"\n📁 商品信息已保存到：商品信息_{aweme_id}.json")
        
        return product_info
        
    except Exception as e:
        print(f"提取失败：{str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    video_url = "https://www.douyin.com/user/MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn?modal_id=7613944565347649265"
    extract_video_product_info(video_url)
