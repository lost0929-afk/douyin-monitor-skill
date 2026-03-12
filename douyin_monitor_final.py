#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音带货监控最终版
使用网页解析方式，已登录Cookie可获取完整数据
"""

import os
import re
import json
import time
import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict
import argparse
from bs4 import BeautifulSoup

class DouyinMonitor:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
            "Referer": "https://www.douyin.com/",
            "Cookie": self.config.get("cookie", "")
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        self.history_file = "history.json"
        self.history = self._load_history()

    def _load_config(self, config_path: str) -> Dict:
        default_config = {
            "accounts": [],
            "monitor_interval": 300,
            "notify_enabled": True,
            "export_excel": True
        }
        
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                return {**default_config, **json.load(f)}
        return default_config

    def _load_history(self) -> Dict:
        if os.path.exists(self.history_file):
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"processed_videos": {}}

    def _save_history(self):
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    def get_user_videos(self, sec_uid: str, count: int = 20) -> List[Dict]:
        """通过网页解析获取用户最新视频"""
        try:
            url = f"https://www.douyin.com/user/{sec_uid}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                return []
            
            soup = BeautifulSoup(response.text, "html.parser")
            
            # 提取页面中的视频数据
            videos = []
            
            # 查找所有视频卡片
            video_cards = soup.find_all("div", class_="Eie04v0V")
            print(f"找到 {len(video_cards)} 个视频卡片")
            
            for card in video_cards[:count]:
                try:
                    # 提取视频链接
                    link_tag = card.find("a")
                    if not link_tag:
                        continue
                    
                    video_url = link_tag.get("href", "")
                    if not video_url.startswith("/video/"):
                        continue
                    
                    aweme_id = video_url.split("/")[-1]
                    
                    # 提取标题
                    title_tag = card.find("p", class_="riRu6U8K")
                    title = title_tag.get_text(strip=True) if title_tag else "无标题"
                    
                    # 提取播放量、点赞数
                    stats = card.find_all("span", class_="xfS4F8_f")
                    like_count = stats[0].get_text(strip=True) if len(stats) > 0 else "0"
                    comment_count = stats[1].get_text(strip=True) if len(stats) > 1 else "0"
                    
                    # 判断是否为带货视频
                    is_product = False
                    product_links = []
                    if card.find("span", class_="SJiJg77_") or "小黄车" in str(card) or "购物车" in str(card):
                        is_product = True
                        product_links.append("视频有带货商品，点击视频查看详情")
                    
                    video_info = {
                        "aweme_id": aweme_id,
                        "title": title,
                        "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # 页面没有明确时间，使用抓取时间
                        "like_count": like_count,
                        "comment_count": comment_count,
                        "share_count": "0",
                        "is_product": is_product,
                        "product_links": product_links,
                        "video_url": f"https://www.douyin.com{video_url}"
                    }
                    
                    videos.append(video_info)
                    
                except Exception as e:
                    print(f"解析视频卡片失败：{str(e)}")
                    continue
            
            # 如果通过HTML标签没找到，尝试从JSON数据中提取
            if not videos:
                print("尝试从JSON数据中提取...")
                scripts = soup.find_all("script")
                for script in scripts:
                    if script.string and "window._ROUTER_DATA" in script.string:
                        try:
                            json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                            data = json.loads(json_text)
                            
                            # 遍历查找视频数据
                            aweme_list = self._find_aweme_list(data)
                            if aweme_list:
                                for aweme in aweme_list[:count]:
                                    video_info = {
                                        "aweme_id": aweme.get("aweme_id", ""),
                                        "title": aweme.get("desc", ""),
                                        "create_time": datetime.fromtimestamp(aweme.get("create_time", 0)).strftime("%Y-%m-%d %H:%M:%S"),
                                        "like_count": aweme.get("statistics", {}).get("digg_count", 0),
                                        "comment_count": aweme.get("statistics", {}).get("comment_count", 0),
                                        "share_count": aweme.get("statistics", {}).get("share_count", 0),
                                        "is_product": aweme.get("with_goods", False),
                                        "product_links": ["有带货商品"] if aweme.get("with_goods") else [],
                                        "video_url": f"https://www.douyin.com/video/{aweme.get('aweme_id', '')}"
                                    }
                                    videos.append(video_info)
                                break
                        except Exception as e:
                            print(f"解析JSON失败：{str(e)}")
            
            return videos
            
        except Exception as e:
            print(f"获取用户视频失败：{str(e)}")
            return []

    def _find_aweme_list(self, data: Dict) -> List:
        """递归查找aweme_list"""
        if isinstance(data, dict):
            for key, value in data.items():
                if key == "aweme_list" and isinstance(value, list):
                    return value
                elif isinstance(value, (dict, list)):
                    result = self._find_aweme_list(value)
                    if result:
                        return result
        elif isinstance(data, list):
            for item in data:
                result = self._find_aweme_list(item)
                if result:
                    return result
        return []

    def export_to_excel(self, videos: List[Dict], account_name: str = ""):
        """导出数据到Excel"""
        if not videos:
            return
        
        df = pd.DataFrame(videos)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"抖音监控_{account_name}_{timestamp}.xlsx" if account_name else f"抖音监控_{timestamp}.xlsx"
        
        df["product_links"] = df["product_links"].apply(lambda x: "\n".join(x) if x else "")
        df.to_excel(filename, index=False)
        print(f"✅ 数据已导出到：{filename}")
        return filename

    def send_notification(self, video: Dict, account_name: str = ""):
        """发送新视频通知"""
        if not self.config.get("notify_enabled"):
            return
        
        title = f"【抖音监控】新带货视频发布"
        content = f"""
账号：{account_name}
标题：{video['title']}
发布时间：{video['create_time']}
点赞数：{video['like_count']}
商品信息：{chr(10).join(video['product_links'])}
视频链接：{video['video_url']}
        """
        
        print("\n" + "="*50)
        print(title)
        print(content.strip())
        print("="*50 + "\n")

    def monitor_account(self, account: Dict) -> List[Dict]:
        """监控单个账号"""
        sec_uid = account.get("sec_uid", "")
        account_name = account.get("name", sec_uid)
        
        print(f"正在监控账号：{account_name}")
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
        
        return new_product_videos

    def run_monitor(self):
        """启动监控循环"""
        print("抖音带货监控启动...")
        print(f"监控间隔：{self.config['monitor_interval']}秒")
        print(f"监控账号数量：{len(self.config['accounts'])}")
        
        while True:
            for account in self.config["accounts"]:
                if account.get("enabled", True):
                    self.monitor_account(account)
            
            print(f"本轮监控完成，等待{self.config['monitor_interval']}秒后继续...")
            time.sleep(self.config["monitor_interval"])

    def query_account(self, sec_uid: str, count: int = 10):
        """查询账号最新视频"""
        print(f"🔍 正在查询账号：{sec_uid} 的最新视频...")
        videos = self.get_user_videos(sec_uid, count)
        
        if not videos:
            print("❌ 未获取到视频数据")
            return
        
        product_videos = [v for v in videos if v["is_product"]]
        print(f"\n📊 查询结果：找到 {len(videos)} 个视频，其中 {len(product_videos)} 个是带货视频")
        
        for i, video in enumerate(videos, 1):
            status = "🛍️ 带货" if video["is_product"] else "📹 普通"
            print(f"\n{i}. {status} | {video['title'][:50]}...")
            print(f"   点赞：{video['like_count']}，评论：{video['comment_count']}")
            if video['product_links']:
                print(f"   商品：{', '.join(video['product_links'])}")
            print(f"   链接：{video['video_url']}")
        
        # 导出Excel
        if videos and self.config.get("export_excel"):
            self.export_to_excel(videos, "查询结果")
        
        return videos

def main():
    parser = argparse.ArgumentParser(description="抖音带货监控工具")
    parser.add_argument("action", choices=["run", "query"], help="操作类型：run启动监控，query查询账号视频")
    parser.add_argument("sec_uid", nargs="?", help="要查询的账号sec_uid")
    parser.add_argument("--count", type=int, default=10, help="查询的视频数量")
    parser.add_argument("--config", default="config.json", help="配置文件路径")
    
    args = parser.parse_args()
    monitor = DouyinMonitor(args.config)
    
    if args.action == "run":
        monitor.run_monitor()
    elif args.action == "query" and args.sec_uid:
        monitor.query_account(args.sec_uid, args.count)

if __name__ == "__main__":
    main()
