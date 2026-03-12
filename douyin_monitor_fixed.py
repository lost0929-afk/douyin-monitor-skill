#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音带货监控工具 - 修复版
功能：监控抖音账号最新作品，自动识别带货视频，提取完整商品链接，支持Excel导出
"""

import os
import re
import json
import time
import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import argparse
from bs4 import BeautifulSoup

class DouyinMonitor:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.douyin.com/",
            "Cookie": self.config.get("cookie", "")
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        self.history_file = "history.json"
        self.history = self._load_history()

    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        default_config = {
            "accounts": [],
            "monitor_interval": 300,
            "notify_enabled": True,
            "export_excel": True,
            "auto_open_excel": False
        }
        
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                return {**default_config, **json.load(f)}
        return default_config

    def _load_history(self) -> Dict:
        """加载历史记录"""
        if os.path.exists(self.history_file):
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"processed_videos": {}}

    def _save_history(self):
        """保存历史记录"""
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    def get_video_detail(self, aweme_id: str) -> Dict:
        """获取视频详情，包含商品链接"""
        try:
            url = f"https://www.douyin.com/video/{aweme_id}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                return {}
            
            # 提取页面中的商品信息
            product_links = []
            product_names = []
            
            # 查找商品信息
            soup = BeautifulSoup(response.text, "html.parser")
            
            # 提取JSON数据
            scripts = soup.find_all("script")
            for script in scripts:
                if script.string and "window._ROUTER_DATA" in script.string:
                    try:
                        json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                        data = json.loads(json_text)
                        
                        # 查找商品信息
                        def find_products(data):
                            products = []
                            if isinstance(data, dict):
                                # 查找promotions字段
                                if "promotions" in data and isinstance(data["promotions"], list):
                                    for promo in data["promotions"]:
                                        if "title" in promo and "product_url" in promo:
                                            products.append({
                                                "name": promo.get("title", ""),
                                                "url": promo.get("product_url", ""),
                                                "price": promo.get("price", "")
                                            })
                                # 查找cart字段
                                if "cart" in data and isinstance(data["cart"], dict):
                                    cart = data["cart"]
                                    if "product" in cart:
                                        product = cart["product"]
                                        products.append({
                                            "name": product.get("name", ""),
                                            "url": f"https://haohuo.jinritemai.com/views/product/item?id={cart.get('product_id', '')}",
                                            "price": product.get("price", "")
                                        })
                                # 查找goods字段
                                if "goods" in data and isinstance(data["goods"], list):
                                    for good in data["goods"]:
                                        products.append({
                                            "name": good.get("name", ""),
                                            "url": good.get("detail_url", ""),
                                            "price": good.get("price", "")
                                        })
                                # 递归查找
                                for value in data.values():
                                    if isinstance(value, (dict, list)):
                                        products.extend(find_products(value))
                            elif isinstance(data, list):
                                for item in data:
                                    products.extend(find_products(item))
                            return products
                        
                        products = find_products(data)
                        return {"products": products}
                        
                    except Exception as e:
                        print(f"解析商品信息失败：{e}")
                        return {}
            
            return {}
            
        except Exception as e:
            print(f"获取视频详情失败：{e}")
            return {}

    def get_user_videos(self, sec_uid: str, count: int = 20) -> List[Dict]:
        """通过网页获取用户最新视频"""
        try:
            url = f"https://www.douyin.com/user/{sec_uid}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                return []
            
            soup = BeautifulSoup(response.text, "html.parser")
            
            # 提取页面中的视频数据
            videos = []
            
            # 查找所有视频链接
            video_links = soup.find_all("a", href=True)
            seen_ids = set()
            
            for link in video_links:
                href = link["href"]
                if href.startswith("/video/"):
                    aweme_id = href.split("/")[-1]
                    if aweme_id not in seen_ids and len(aweme_id) > 10:
                        seen_ids.add(aweme_id)
                        title = link.get("title", "") or link.get_text(strip=True)
                        
                        # 尝试获取点赞数等信息
                        stats = link.find_all("span", class_="xfS4F8_f")
                        like_count = stats[0].get_text(strip=True) if len(stats) > 0 else "0"
                        comment_count = stats[1].get_text(strip=True) if len(stats) > 1 else "0"
                        
                        videos.append({
                            "aweme_id": aweme_id,
                            "title": title,
                            "like_count": like_count,
                            "comment_count": comment_count,
                            "video_url": f"https://www.douyin.com{href}"
                        })
            
            # 如果通过标签没找到，尝试从JSON中提取
            if not videos:
                scripts = soup.find_all("script")
                for script in scripts:
                    if script.string and "window._ROUTER_DATA" in script.string:
                        try:
                            json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                            data = json.loads(json_text)
                            
                            # 递归查找aweme_list
                            def find_aweme_list(data):
                                if isinstance(data, dict):
                                    for key, value in data.items():
                                        if key == "aweme_list" and isinstance(value, list):
                                            return value
                                        elif isinstance(value, (dict, list)):
                                            result = find_aweme_list(value)
                                            if result:
                                                return result
                                elif isinstance(data, list):
                                    for item in data:
                                        result = find_aweme_list(item)
                                        if result:
                                            return result
                                return []
                            
                            aweme_list = find_aweme_list(data)
                            for aweme in aweme_list[:count]:
                                if isinstance(aweme, dict) and "aweme_id" in aweme:
                                    aweme_id = aweme.get("aweme_id", "")
                                    if aweme_id not in seen_ids:
                                        seen_ids.add(aweme_id)
                                        create_time = datetime.fromtimestamp(aweme.get("create_time", 0)).strftime("%Y-%m-%d %H:%M:%S")
                                        videos.append({
                                            "aweme_id": aweme_id,
                                            "title": aweme.get("desc", ""),
                                            "create_time": create_time,
                                            "like_count": aweme.get("statistics", {}).get("digg_count", 0),
                                            "comment_count": aweme.get("statistics", {}).get("comment_count", 0),
                                            "share_count": aweme.get("statistics", {}).get("share_count", 0),
                                            "is_product": aweme.get("with_goods", False),
                                            "video_url": f"https://www.douyin.com/video/{aweme_id}"
                                        })
                            break
                        except Exception as e:
                            print(f"解析JSON失败：{e}")
            
            # 为每个视频获取商品链接
            print(f"找到 {len(videos)} 个视频，正在获取商品信息...")
            for i, video in enumerate(videos):
                print(f"处理进度：{i+1}/{len(videos)}")
                detail = self.get_video_detail(video["aweme_id"])
                products = detail.get("products", [])
                video["is_product"] = len(products) > 0
                video["products"] = products
                video["product_links"] = [p["url"] for p in products]
                video["product_names"] = [p["name"] for p in products]
                video["product_prices"] = [p["price"] for p in products]
                time.sleep(0.5)  # 避免请求太快
            
            return videos
            
        except Exception as e:
            print(f"获取用户视频失败：{str(e)}")
            import traceback
            traceback.print_exc()
            return []

    def export_to_excel(self, videos: List[Dict], account_name: str = "") -> str:
        """导出数据到Excel"""
        if not videos:
            return ""
        
        # 处理数据，展开商品信息
        export_data = []
        for video in videos:
            base_info = {
                "视频标题": video["title"],
                "发布时间": video.get("create_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                "点赞数": video["like_count"],
                "评论数": video["comment_count"],
                "是否带货": "是" if video["is_product"] else "否",
                "视频链接": video["video_url"]
            }
            
            if video["is_product"] and video["products"]:
                # 每个商品一行
                for product in video["products"]:
                    item = base_info.copy()
                    item["商品名称"] = product.get("name", "")
                    item["商品价格"] = product.get("price", "")
                    item["商品链接"] = product.get("url", "")
                    export_data.append(item)
            else:
                # 普通视频一行
                item = base_info.copy()
                item["商品名称"] = ""
                item["商品价格"] = ""
                item["商品链接"] = ""
                export_data.append(item)
        
        df = pd.DataFrame(export_data)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"抖音监控_{account_name}_{timestamp}.xlsx" if account_name else f"抖音监控_{timestamp}.xlsx"
        
        # 调整列顺序
        columns = ["视频标题", "发布时间", "是否带货", "商品名称", "商品价格", "商品链接", "点赞数", "评论数", "视频链接"]
        df = df[columns]
        
        df.to_excel(filename, index=False, encoding="utf-8")
        print(f"✅ 数据已导出到：{filename}")
        
        # 自动打开Excel
        if self.config.get("auto_open_excel"):
            try:
                os.startfile(filename)  # Windows系统
            except:
                try:
                    import subprocess
                    subprocess.run(["open", filename])  # macOS
                except:
                    pass
        
        return filename

    def send_notification(self, video: Dict, account_name: str = ""):
        """发送新视频通知"""
        if not self.config.get("notify_enabled"):
            return
        
        title = f"【抖音监控】新带货视频发布"
        content = [
            f"账号：{account_name}",
            f"标题：{video['title']}",
            f"发布时间：{video.get('create_time', '未知')}",
            f"点赞数：{video['like_count']}"
        ]
        
        if video.get("products"):
            content.append(f"商品数量：{len(video['products'])}个")
            for i, product in enumerate(video["products"], 1):
                content.append(f"商品{i}：{product.get('name', '')} - {product.get('price', '')}")
                content.append(f"链接：{product.get('url', '')}")
        
        content.append(f"视频链接：{video['video_url']}")
        
        print("\n" + "="*60)
        print(title)
        print("\n".join(content))
        print("="*60 + "\n")

    def monitor_account(self, account: Dict) -> List[Dict]:
        """监控单个账号"""
        sec_uid = account.get("sec_uid", "")
        account_name = account.get("name", sec_uid)
        
        print(f"\n正在监控账号：{account_name} [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
        videos = self.get_user_videos(sec_uid, count=10)
        
        new_product_videos = []
        for video in videos:
            aweme_id = video["aweme_id"]
            
            # 检查是否为新视频且是带货视频
            if aweme_id not in self.history["processed_videos"] and video["is_product"]:
                new_product_videos.append(video)
                self.history["processed_videos"][aweme_id] = int(time.time())
                
                # 发送通知
                self.send_notification(video, account_name)
        
        # 保存历史记录
        self._save_history()
        
        # 导出Excel
        if new_product_videos and self.config.get("export_excel"):
            self.export_to_excel(new_product_videos, account_name)
        
        print(f"本次监控完成，发现 {len(new_product_videos)} 个新带货视频")
        return new_product_videos

    def run_monitor(self):
        """启动监控循环"""
        print("="*60)
        print("🚀 抖音带货监控工具启动成功！")
        print(f"监控间隔：{self.config['monitor_interval']}秒（{self.config['monitor_interval']//60}分钟）")
        print(f"监控账号数量：{len(self.config['accounts'])}")
        print("="*60)
        
        while True:
            try:
                for account in self.config["accounts"]:
                    if account.get("enabled", True):
                        self.monitor_account(account)
                
                print(f"\n等待 {self.config['monitor_interval']} 秒后进行下一次监控...\n")
                time.sleep(self.config["monitor_interval"])
                
            except KeyboardInterrupt:
                print("\n监控已停止")
                break
            except Exception as e:
                print(f"监控出错：{e}")
                time.sleep(60)  # 出错后等待1分钟重试

    def query_account(self, sec_uid: str, count: int = 10, export: bool = True) -> List[Dict]:
        """查询账号最新视频"""
        print(f"🔍 正在查询账号：{sec_uid} 的最新视频...")
        videos = self.get_user_videos(sec_uid, count)
        
        if not videos:
            print("❌ 未获取到视频数据")
            return []
        
        product_videos = [v for v in videos if v["is_product"]]
        print(f"\n📊 查询结果：找到 {len(videos)} 个视频，其中 {len(product_videos)} 个是带货视频")
        
        for i, video in enumerate(videos, 1):
            status = "🛍️ 带货" if video["is_product"] else "📹 普通"
            print(f"\n{i}. {status} | {video['title'][:50]}...")
            print(f"   点赞：{video['like_count']}，评论：{video['comment_count']}")
            if video.get("products"):
                print(f"   商品数量：{len(video['products'])}个")
                for j, product in enumerate(video["products"], 1):
                    print(f"   {j}. {product.get('name', '')} - {product.get('price', '')}")
            print(f"   链接：{video['video_url']}")
        
        # 导出Excel
        if export and videos and self.config.get("export_excel"):
            filename = self.export_to_excel(videos, "查询结果")
            if self.config.get("auto_open_excel"):
                os.startfile(filename)
        
        return videos

def main():
    parser = argparse.ArgumentParser(description="抖音带货监控工具（修复版）")
    parser.add_argument("action", choices=["run", "query"], help="操作类型：run启动监控，query查询账号视频")
    parser.add_argument("sec_uid", nargs="?", help="要查询的账号sec_uid")
    parser.add_argument("--count", type=int, default=20, help="查询的视频数量")
    parser.add_argument("--config", default="config.json", help="配置文件路径")
    parser.add_argument("--no-export", action="store_true", help="查询时不导出Excel")
    
    args = parser.parse_args()
    monitor = DouyinMonitor(args.config)
    
    if args.action == "run":
        monitor.run_monitor()
    elif args.action == "query" and args.sec_uid:
        monitor.query_account(args.sec_uid, args.count, export=not args.no_export)

if __name__ == "__main__":
    main()
