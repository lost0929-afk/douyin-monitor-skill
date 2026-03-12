#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音数据抓取Selenium版本
使用浏览器自动化，稳定获取数据
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
import pandas as pd
from datetime import datetime, timedelta

def init_driver():
    """初始化浏览器"""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")  # 无头模式
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("window-size=1920,1080")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    from selenium.webdriver.chrome.service import Service
    service = Service(executable_path="/usr/bin/chromedriver")
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver

def add_cookies(driver, cookie_str):
    """添加Cookie"""
    driver.get("https://www.douyin.com")
    time.sleep(2)
    
    # 解析Cookie字符串
    cookies = {}
    for cookie in cookie_str.split("; "):
        if "=" in cookie:
            key, value = cookie.split("=", 1)
            cookies[key.strip()] = value.strip()
    
    # 添加到浏览器
    for name, value in cookies.items():
        try:
            driver.add_cookie({
                "name": name,
                "value": value,
                "domain": ".douyin.com",
                "path": "/"
            })
        except Exception as e:
            print(f"添加Cookie失败：{name} - {e}")
    
    # 刷新页面
    driver.refresh()
    time.sleep(3)
    print("✅ Cookie添加完成")

def get_user_videos(driver, sec_uid, max_videos=50):
    """获取用户视频列表"""
    url = f"https://www.douyin.com/user/{sec_uid}"
    driver.get(url)
    print(f"🔍 正在访问账号页面：{url}")
    time.sleep(5)
    
    # 滚动加载更多视频
    videos = []
    last_height = driver.execute_script("return document.body.scrollHeight")
    scroll_count = 0
    
    while len(videos) < max_videos and scroll_count < 10:  # 最多滚动10次
        # 提取当前页面的视频
        video_cards = driver.find_elements(By.XPATH, "//div[contains(@class, 'Eie04v0V')]//a")
        print(f"当前页面找到 {len(video_cards)} 个视频")
        
        for card in video_cards:
            try:
                video_url = card.get_attribute("href")
                if video_url and "/video/" in video_url:
                    video_id = video_url.split("/")[-1]
                    if video_id not in [v["video_id"] for v in videos]:
                        title = card.get_attribute("title") or ""
                        videos.append({
                            "video_id": video_id,
                            "video_url": video_url,
                            "title": title
                        })
            except Exception as e:
                continue
        
        # 滚动到底部
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        
        # 计算新的页面高度
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break  # 没有更多内容了
        last_height = new_height
        scroll_count += 1
        print(f"滚动第{scroll_count}次，已获取{len(videos)}个视频")
    
    print(f"✅ 共获取到 {len(videos)} 个视频链接")
    return videos

def get_video_detail(driver, video_info):
    """获取视频详情"""
    try:
        driver.get(video_info["video_url"])
        time.sleep(2)
        
        # 等待页面加载
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        # 提取发布时间、点赞数等信息
        try:
            # 点赞数
            like_count = driver.find_element(By.XPATH, "//span[contains(@class, 'xfS4F8_f')]").text or "0"
        except:
            like_count = "0"
        
        try:
            # 评论数
            comment_count = driver.find_elements(By.XPATH, "//span[contains(@class, 'xfS4F8_f')]")[1].text or "0"
        except:
            comment_count = "0"
        
        # 判断是否有带货并提取商品信息
        is_product = False
        product_links = []
        product_infos = []
        try:
            # 检查是否有小黄车/购物车按钮
            cart_buttons = []
            # 尝试多种定位方式（2026年最新抖音页面结构）
            cart_selectors = [
                "//div[contains(@class, 'SJiJg77_')]",
                "//div[contains(@class, 'bottom-btn')]//*[contains(text(), '购物车')]",
                "//div[contains(@class, 'product-entry')]",
                "//div[contains(@class, 'goods-entry')]",
                "//span[contains(text(), '购物车')]",
                "//span[contains(text(), '小黄车')]",
                "//span[contains(text(), '商品')]",
                "//div[contains(@class, 'cart')]",
                "//button[contains(@class, 'goods')]",
                "//div[contains(@class, 'good-card')]",
                "//div[contains(@class, 'promotion')]"
            ]
            
            for selector in cart_selectors:
                buttons = driver.find_elements(By.XPATH, selector)
                if buttons:
                    cart_buttons.extend(buttons)
                    break
            
            if cart_buttons:
                is_product = True
                print(f"🛍️  检测到购物车，尝试提取商品信息...")
                
                # 点击购物车按钮
                try:
                    cart_buttons[0].click()
                    time.sleep(3)
                    
                    # 等待商品弹窗加载
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'goods-list') or contains(@class, 'product-list')]"))
                    )
                    
                    # 提取商品列表
                    goods_items = driver.find_elements(By.XPATH, "//div[contains(@class, 'goods-item') or contains(@class, 'product-item')]")
                    
                    for item in goods_items[:3]:  # 最多提取3个商品
                        try:
                            # 提取商品名称
                            name = item.find_element(By.XPATH, ".//div[contains(@class, 'title') or contains(@class, 'name')]").text.strip()
                            
                            # 提取商品价格
                            price = item.find_element(By.XPATH, ".//span[contains(@class, 'price') or contains(@class, 'money')]").text.strip()
                            
                            # 点击商品进入详情页
                            item.click()
                            time.sleep(2)
                            
                            # 切换到新打开的商品标签页
                            if len(driver.window_handles) > 1:
                                driver.switch_to.window(driver.window_handles[1])
                                
                                # 从URL中提取商品ID
                                current_url = driver.current_url
                                product_id = ""
                                if "id=" in current_url:
                                    product_id = current_url.split("id=")[1].split("&")[0]
                                elif "product_id=" in current_url:
                                    product_id = current_url.split("product_id=")[1].split("&")[0]
                                elif "item/" in current_url:
                                    product_id = current_url.split("item/")[1].split("?")[0]
                                
                                product_info = {
                                    "name": name,
                                    "price": price,
                                    "url": current_url,
                                    "product_id": product_id
                                }
                                product_infos.append(product_info)
                                product_links.append(f"{name} (ID: {product_id}) - {current_url}")
                                
                                print(f"✅ 提取到商品：{name} | ID: {product_id} | 价格：{price}")
                                
                                # 关闭商品标签页，回到视频页
                                driver.close()
                                driver.switch_to.window(driver.window_handles[0])
                                time.sleep(1)
                                
                        except Exception as e:
                            print(f"提取商品详情失败：{e}")
                            continue
                            
                except Exception as e:
                    print(f"点击购物车失败：{e}")
        except Exception as e:
            print(f"检测带货信息失败：{e}")
        
        # 提取发布时间（从页面JSON中提取）
        create_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            scripts = driver.find_elements(By.TAG_NAME, "script")
            for script in scripts:
                script_text = script.get_attribute("innerHTML")
                if script_text and "window._ROUTER_DATA" in script_text:
                    import re
                    import json
                    match = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script_text)
                    if match:
                        data = json.loads(match.group(1))
                        # 查找create_time
                        def find_create_time(data):
                            if isinstance(data, dict):
                                if "create_time" in data:
                                    return data["create_time"]
                                for v in data.values():
                                    res = find_create_time(v)
                                    if res:
                                        return res
                            elif isinstance(data, list):
                                for item in data:
                                    res = find_create_time(item)
                                    if res:
                                        return res
                            return None
                        
                        timestamp = find_create_time(data)
                        if timestamp:
                            create_time = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                    break
        except:
            pass
        
        return {
            "视频ID": video_info["video_id"],
            "视频标题": video_info["title"],
            "发布时间": create_time,
            "点赞数": like_count,
            "评论数": comment_count,
            "是否带货": "是" if is_product else "否",
            "商品数量": len(product_infos),
            "商品信息": json.dumps(product_infos, ensure_ascii=False) if product_infos else "",
            "商品链接": "\n".join(product_links) if product_links else "",
            "视频链接": video_info["video_url"]
        }
        
    except Exception as e:
        print(f"获取视频详情失败：{video_info['video_url']} - {e}")
        return None

def main():
    # 读取配置
    with open("config.json", "r", encoding="utf-8") as f:
        config = json.load(f)
    
    cookie = config.get("cookie", "")
    sec_uid = "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn"
    
    # 初始化浏览器
    print("🚀 启动浏览器...")
    driver = init_driver()
    
    try:
        # 添加Cookie
        if cookie:
            add_cookies(driver, cookie)
        
        # 获取视频列表
        videos = get_user_videos(driver, sec_uid, max_videos=50)
        
        if not videos:
            print("❌ 未找到视频")
            return
        
        # 获取每个视频的详情
        print("\n📝 正在获取视频详情...")
        video_details = []
        for i, video in enumerate(videos, 1):
            print(f"处理进度：{i}/{len(videos)}")
            detail = get_video_detail(driver, video)
            if detail:
                # 只保留近一个月的视频
                try:
                    video_time = datetime.strptime(detail["发布时间"], "%Y-%m-%d %H:%M:%S")
                    if video_time >= datetime.now() - timedelta(days=30):
                        video_details.append(detail)
                except:
                    video_details.append(detail)  # 时间解析失败也保留
            
            time.sleep(1)  # 避免请求太快
        
        # 保存到Excel
        if video_details:
            df = pd.DataFrame(video_details)
            filename = f"抖音账号近一个月视频_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            df.to_excel(filename, index=False)
            print(f"\n✅ 提取完成！共获取{len(video_details)}个视频")
            print(f"📊 其中带货视频：{len([v for v in video_details if v['是否带货'] == '是'])}个")
            print(f"📁 文件已保存为：{filename}")
            
            # 打印预览
            print("\n📋 视频列表预览：")
            for i, v in enumerate(video_details[:10], 1):
                print(f'{i}. 【{v["是否带货"]}】{v["视频标题"][:30]}... | {v["发布时间"]} | 点赞：{v["点赞数"]}')
        else:
            print("\n❌ 未获取到有效视频数据")
            
    finally:
        driver.quit()
        print("\n✅ 浏览器已关闭")

if __name__ == "__main__":
    main()
