#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音带货监控简化版
使用网页解析方式获取视频信息，无需API权限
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

class DouyinMonitorSimple:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.douyin.com/",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        self.history_file = "history_simple.json"
        self.history = self._load_history()

    def _load_config(self, config_path: str) -> Dict:
        default_config = {
            "accounts": [],
            "monitor_interval": 300,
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
        """通过网页获取用户最新视频"""
        try:
            url = f"https://www.douyin.com/user/{sec_uid}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                return []
            
            soup = BeautifulSoup(response.text, "html.parser")
            
            # 提取页面中的JSON数据
            script_tags = soup.find_all("script")
            for script in script_tags:
                if script.string and "window._ROUTER_DATA" in script.string:
                    try:
                        # 提取JSON数据
                        json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                        data = json.loads(json_text)
                        
                        # 提取视频列表
                        aweme_list = data.get("loaderData", {}).get("user_(userId)", {}).get("post", {}).get("aweme_list", [])
                        
                        videos = []
                        for aweme in aweme_list[:count]:
                            video_info = {
                                "aweme_id": aweme.get("aweme_id", ""),
                                "title": aweme.get("desc", ""),
                                "create_time": datetime.fromtimestamp(aweme.get("create_time", 0)).strftime("%Y-%m-%d %H:%M:%S"),
                                "duration": aweme.get("duration", 0) / 1000,
                                "like_count": aweme.get("statistics", {}).get("digg_count", 0),
                                "comment_count": aweme.get("statistics", {}).get("comment_count", 0),
                                "share_count": aweme.get("statistics", {}).get("share_count", 0),
                                "is_product": aweme.get("with_goods", False),
                                "product_links": [],
                                "video_url": f"https://www.douyin.com/video/{aweme.get('aweme_id', '')}"
                            }
                            
                            # 提取商品信息
                            if video_info["is_product"]:
                                if "cart" in aweme:
                                    video_info["product_links"].append("视频小黄车商品")
                                if "promotions" in aweme:
                                    video_info["product_links"].append("橱窗商品")
                            
                            videos.append(video_info)
                        
                        return videos
                        
                    except Exception as e:
                        print(f"解析数据失败：{str(e)}")
                        return []
            
            print("未找到视频数据")
            return []
            
        except Exception as e:
            print(f"获取用户视频失败：{str(e)}")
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

    def query_account(self, sec_uid: str, count: int = 10):
        """查询账号最新视频"""
        print(f"🔍 正在查询账号：{sec_uid} 的最新视频...")
        videos = self.get_user_videos(sec_uid, count)
        
        if not videos:
            print("❌ 未获取到视频数据，可能需要配置Cookie")
            return
        
        product_videos = [v for v in videos if v["is_product"]]
        print(f"\n📊 查询结果：找到 {len(videos)} 个视频，其中 {len(product_videos)} 个是带货视频")
        
        for i, video in enumerate(videos, 1):
            status = "🛍️ 带货" if video["is_product"] else "📹 普通"
            print(f"\n{i}. {status} | {video['title'][:30]}...")
            print(f"   发布时间：{video['create_time']}")
            print(f"   点赞：{video['like_count']}，评论：{video['comment_count']}")
            if video['product_links']:
                print(f"   商品：{', '.join(video['product_links'])}")
            print(f"   链接：{video['video_url']}")
        
        # 导出Excel
        if product_videos and self.config.get("export_excel"):
            self.export_to_excel(videos, "查询结果")
        
        return videos

def main():
    parser = argparse.ArgumentParser(description="抖音带货监控工具（简化版）")
    parser.add_argument("sec_uid", help="要查询的账号sec_uid")
    parser.add_argument("--count", type=int, default=10, help="查询的视频数量")
    
    args = parser.parse_args()
    monitor = DouyinMonitorSimple()
    monitor.query_account(args.sec_uid, args.count)

if __name__ == "__main__":
    main()
