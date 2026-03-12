#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音带货监控工具
功能：监控抖音账号最新作品，识别带货视频，提取商品链接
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

class DouyinMonitor:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "Referer": "https://www.douyin.com/",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # 加载历史记录
        self.history_file = "history.json"
        self.history = self._load_history()

    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        default_config = {
            "accounts": [],
            "monitor_interval": 300,
            "notify_enabled": True,
            "export_excel": True,
            "cookie": "",
            "proxy": ""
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

    def get_user_videos(self, sec_uid: str, count: int = 20) -> List[Dict]:
        """获取用户最新视频列表"""
        try:
            # 抖音Web API接口
            url = f"https://www.douyin.com/aweme/v1/web/aweme/post/"
            params = {
                "sec_uid": sec_uid,
                "count": count,
                "offset": 0,
                "source": "0"
            }
            
            if self.config.get("cookie"):
                self.session.headers["Cookie"] = self.config["cookie"]
            
            if self.config.get("proxy"):
                proxies = {"http": self.config["proxy"], "https": self.config["proxy"]}
                response = self.session.get(url, params=params, proxies=proxies, timeout=10)
            else:
                response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                return []
            
            data = response.json()
            aweme_list = data.get("aweme_list", [])
            
            videos = []
            for aweme in aweme_list:
                video_info = {
                    "aweme_id": aweme.get("aweme_id", ""),
                    "title": aweme.get("desc", ""),
                    "create_time": datetime.fromtimestamp(aweme.get("create_time", 0)).strftime("%Y-%m-%d %H:%M:%S"),
                    "duration": aweme.get("duration", 0) / 1000,
                    "like_count": aweme.get("statistics", {}).get("digg_count", 0),
                    "comment_count": aweme.get("statistics", {}).get("comment_count", 0),
                    "share_count": aweme.get("statistics", {}).get("share_count", 0),
                    "is_product": False,
                    "product_links": [],
                    "video_url": f"https://www.douyin.com/video/{aweme.get('aweme_id', '')}"
                }
                
                # 检查是否有带货信息
                if aweme.get("with_goods"):
                    video_info["is_product"] = True
                    # 提取商品链接
                    video_info["product_links"] = self._extract_product_links(aweme)
                
                videos.append(video_info)
            
            return videos
            
        except Exception as e:
            print(f"获取用户视频失败：{str(e)}")
            return []

    def _extract_product_links(self, aweme: Dict) -> List[str]:
        """提取视频中的商品链接"""
        product_links = []
        
        # 检查商品橱窗
        if "promotions" in aweme:
            for promotion in aweme.get("promotions", []):
                product_url = promotion.get("product_url", "")
                if product_url:
                    product_links.append(product_url)
        
        # 检查小黄车信息
        if "cart" in aweme:
            cart_info = aweme.get("cart", {})
            if "product_id" in cart_info:
                product_links.append(f"https://haohuo.jinritemai.com/views/product/item?id={cart_info.get('product_id')}")
        
        return product_links

    def get_product_links(self, aweme_id: str) -> List[str]:
        """单独获取视频的商品链接"""
        try:
            url = f"https://www.douyin.com/aweme/v1/web/aweme/detail/"
            params = {"aweme_id": aweme_id}
            
            response = self.session.get(url, params=params, timeout=10)
            if response.status_code != 200:
                return []
            
            data = response.json()
            aweme = data.get("aweme_detail", {})
            return self._extract_product_links(aweme)
            
        except Exception as e:
            print(f"获取商品链接失败：{str(e)}")
            return []

    def export_to_excel(self, videos: List[Dict], account_name: str = ""):
        """导出数据到Excel"""
        if not videos:
            return
        
        df = pd.DataFrame(videos)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"抖音监控_{account_name}_{timestamp}.xlsx" if account_name else f"抖音监控_{timestamp}.xlsx"
        
        # 处理商品链接（列表转字符串）
        df["product_links"] = df["product_links"].apply(lambda x: "\n".join(x) if x else "")
        
        df.to_excel(filename, index=False, encoding="utf-8")
        print(f"数据已导出到：{filename}")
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
商品链接：{chr(10).join(video['product_links'])}
视频链接：{video['video_url']}
        """
        
        # 这里可以扩展支持飞书、企业微信、邮件等通知方式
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
        print(f"查询账号：{args.sec_uid} 的最新视频")
        videos = monitor.get_user_videos(args.sec_uid, args.count)
        
        # 筛选带货视频
        product_videos = [v for v in videos if v["is_product"]]
        print(f"\n找到 {len(videos)} 个视频，其中 {len(product_videos)} 个是带货视频")
        
        for i, video in enumerate(videos, 1):
            print(f"\n{i}. {video['title']}")
            print(f"   发布时间：{video['create_time']}")
            print(f"   点赞：{video['like_count']}，评论：{video['comment_count']}")
            print(f"   带货：{'是' if video['is_product'] else '否'}")
            if video['product_links']:
                print(f"   商品链接：{video['product_links']}")
            print(f"   视频链接：{video['video_url']}")
        
        # 导出Excel
        if product_videos:
            monitor.export_to_excel(videos, "查询结果")

if __name__ == "__main__":
    main()
