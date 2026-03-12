#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音带货监控工具 - 最终版UI
功能完整，操作简单
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import threading
import time
import os
import pandas as pd
from datetime import datetime, timedelta
import webbrowser
from urllib.parse import urlparse, parse_qs

# 导入核心爬虫
from douyin_desktop import DouyinDesktopCrawler

class DouyinMonitorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("抖音带货监控工具 v2.0 - 稳定版")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        # 加载配置
        self.config = self.load_config()
        self.crawler = None
        self.monitoring = False
        self.monitor_thread = None
        self.current_videos = []
        
        # 创建界面
        self.create_widgets()
        
        # 加载账号列表
        self.load_accounts()
        
        # 加载Cookie
        if self.config.get("cookie"):
            self.cookie_text.insert(tk.END, self.config.get("cookie", ""))
            self.init_crawler()
    
    def load_config(self):
        """加载配置文件"""
        default_config = {
            "accounts": [],
            "monitor_interval": 300,
            "notify_enabled": True,
            "export_excel": True,
            "auto_open_excel": True,
            "cookie": ""
        }
        
        if os.path.exists("config.json"):
            with open("config.json", "r", encoding="utf-8") as f:
                return {**default_config, **json.load(f)}
        return default_config
    
    def save_config(self):
        """保存配置文件"""
        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
    
    def create_widgets(self):
        """创建界面组件"""
        # 顶部菜单栏
        menu_bar = tk.Menu(self.root)
        self.root.config(menu=menu_bar)
        
        file_menu = tk.Menu(menu_bar, tearoff=0)
        file_menu.add_command(label="导出数据", command=self.export_data)
        file_menu.add_command(label="导入配置", command=self.import_config)
        file_menu.add_command(label="导出配置", command=self.export_config)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menu_bar.add_cascade(label="文件", menu=file_menu)
        
        help_menu = tk.Menu(menu_bar, tearoff=0)
        help_menu.add_command(label="使用说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
        menu_bar.add_cascade(label="帮助", menu=help_menu)
        
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧面板
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Cookie配置
        cookie_frame = ttk.LabelFrame(left_frame, text="Cookie配置", padding="10")
        cookie_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(cookie_frame, text="抖音登录Cookie:").pack(anchor=tk.W)
        self.cookie_text = tk.Text(cookie_frame, height=4, width=30, wrap=tk.WORD)
        self.cookie_text.pack(fill=tk.X, pady=(2, 5))
        
        ttk.Button(cookie_frame, text="保存Cookie", command=self.save_cookie).pack(fill=tk.X)
        
        # 账号管理
        account_frame = ttk.LabelFrame(left_frame, text="账号管理", padding="10")
        account_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        ttk.Label(account_frame, text="监控账号列表:").pack(anchor=tk.W)
        
        # 账号列表
        self.account_listbox = tk.Listbox(account_frame, width=30, height=10)
        self.account_listbox.pack(fill=tk.BOTH, expand=True, pady=(5, 5))
        self.account_listbox.bind('<<ListboxSelect>>', self.on_account_select)
        
        # 账号操作按钮
        btn_frame = ttk.Frame(account_frame)
        btn_frame.pack(fill=tk.X, pady=2)
        
        ttk.Button(btn_frame, text="添加", width=8, command=self.add_account).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="编辑", width=8, command=self.edit_account).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="删除", width=8, command=self.delete_account).pack(side=tk.LEFT, padx=2)
        
        # 快速添加按钮
        ttk.Button(account_frame, text="快速从URL添加", command=self.add_account_from_url).pack(fill=tk.X, pady=(5, 0))
        
        # 监控配置
        config_frame = ttk.LabelFrame(left_frame, text="监控配置", padding="10")
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(config_frame, text="监控间隔(分钟):").pack(anchor=tk.W)
        self.interval_var = tk.IntVar(value=self.config.get("monitor_interval", 300)//60)
        ttk.Spinbox(config_frame, from_=1, to=60, textvariable=self.interval_var).pack(fill=tk.X, pady=(2, 5))
        
        self.auto_open_var = tk.BooleanVar(value=self.config.get("auto_open_excel", True))
        ttk.Checkbutton(config_frame, text="自动打开Excel", variable=self.auto_open_var).pack(anchor=tk.W, pady=2)
        
        self.notify_var = tk.BooleanVar(value=self.config.get("notify_enabled", True))
        ttk.Checkbutton(config_frame, text="弹窗通知", variable=self.notify_var).pack(anchor=tk.W, pady=2)
        
        ttk.Button(config_frame, text="保存配置", command=self.save_settings).pack(fill=tk.X, pady=(10, 0))
        
        # 操作按钮
        action_frame = ttk.Frame(left_frame)
        action_frame.pack(fill=tk.X)
        
        self.start_btn = ttk.Button(action_frame, text="▶️ 开始监控", command=self.start_monitor, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(action_frame, text="⏹️ 停止监控", command=self.stop_monitor, width=15, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # 右侧面板
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 功能按钮
        top_btn_frame = ttk.Frame(right_frame)
        top_btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(top_btn_frame, text="🔍 查询选中账号视频", command=self.query_videos, width=18).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_btn_frame, text="📊 导出当前数据", command=self.export_data, width=12).pack(side=tk.RIGHT, padx=5)
        ttk.Button(top_btn_frame, text="🔄 刷新", command=self.refresh_videos, width=8).pack(side=tk.RIGHT, padx=5)
        
        # 状态显示
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(right_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, pady=(0, 10))
        
        # 结果表格
        table_frame = ttk.LabelFrame(right_frame, text="监控结果", padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建表格
        columns = ("视频标题", "发布时间", "是否带货", "商品名称", "商品价格", "点赞数", "评论数")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        # 设置列宽
        self.tree.column("视频标题", width=250)
        self.tree.column("发布时间", width=120)
        self.tree.column("是否带货", width=70)
        self.tree.column("商品名称", width=150)
        self.tree.column("商品价格", width=80)
        self.tree.column("点赞数", width=70)
        self.tree.column("评论数", width=70)
        
        # 设置列标题
        for col in columns:
            self.tree.heading(col, text=col)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定双击事件
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # 日志区域
        log_frame = ttk.LabelFrame(right_frame, text="运行日志", padding="10")
        log_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.log_text = tk.Text(log_frame, height=8, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
    
    def load_accounts(self):
        """加载账号列表"""
        self.account_listbox.delete(0, tk.END)
        for account in self.config.get("accounts", []):
            name = account.get("name", account.get("sec_uid", ""))
            status = "✅" if account.get("enabled", True) else "⭕"
            self.account_listbox.insert(tk.END, f"{status} {name}")
    
    def on_account_select(self, event):
        """账号选择事件"""
        pass
    
    def init_crawler(self):
        """初始化爬虫"""
        cookie = self.cookie_text.get("1.0", tk.END).strip()
        if cookie:
            self.crawler = DouyinDesktopCrawler(cookie)
            self.log("爬虫初始化完成")
    
    def save_cookie(self):
        """保存Cookie"""
        cookie = self.cookie_text.get("1.0", tk.END).strip()
        if not cookie:
            messagebox.showwarning("警告", "Cookie不能为空")
            return
        
        self.config["cookie"] = cookie
        self.save_config()
        self.init_crawler()
        messagebox.showinfo("成功", "Cookie保存成功")
        self.log("Cookie已保存")
    
    def add_account(self):
        """添加账号"""
        add_window = tk.Toplevel(self.root)
        add_window.title("添加监控账号")
        add_window.geometry("450x250")
        add_window.resizable(False, False)
        
        ttk.Label(add_window, text="账号名称(方便识别):").pack(anchor=tk.W, padx=20, pady=(20, 5))
        name_entry = ttk.Entry(add_window, width=50)
        name_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(add_window, text="账号URL或SecUID:").pack(anchor=tk.W, padx=20, pady=(0, 5))
        sec_uid_entry = ttk.Entry(add_window, width=50)
        sec_uid_entry.pack(padx=20, pady=(0, 10))
        
        enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(add_window, text="启用监控", variable=enabled_var).pack(anchor=tk.W, padx=20, pady=(0, 20))
        
        def save():
            name = name_entry.get().strip()
            sec_uid = sec_uid_entry.get().strip()
            
            if not name or not sec_uid:
                messagebox.showwarning("警告", "账号名称和SecUID不能为空")
                return
            
            # 从URL提取sec_uid
            if "/user/" in sec_uid:
                parsed = urlparse(sec_uid)
                sec_uid = parsed.path.split("/user/")[1].split("?")[0]
            
            new_account = {
                "name": name,
                "sec_uid": sec_uid,
                "enabled": enabled_var.get()
            }
            
            self.config["accounts"].append(new_account)
            self.save_config()
            self.load_accounts()
            add_window.destroy()
            messagebox.showinfo("成功", "账号添加成功")
            self.log(f"添加账号: {name}")
        
        btn_frame = ttk.Frame(add_window)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="保存", command=save, width=10).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=add_window.destroy, width=10).pack(side=tk.LEFT, padx=10)
    
    def add_account_from_url(self):
        """从URL快速添加账号"""
        url_window = tk.Toplevel(self.root)
        url_window.title("从URL添加账号")
        url_window.geometry("450x150")
        url_window.resizable(False, False)
        
        ttk.Label(url_window, text="粘贴抖音账号主页URL:").pack(anchor=tk.W, padx=20, pady=(20, 5))
        url_entry = ttk.Entry(url_window, width=50)
        url_entry.pack(padx=20, pady=(0, 20))
        
        def parse_and_add():
            url = url_entry.get().strip()
            if not url:
                messagebox.showwarning("警告", "URL不能为空")
                return
            
            try:
                # 提取sec_uid
                if "/user/" in url:
                    parsed = urlparse(url)
                    sec_uid = parsed.path.split("/user/")[1].split("?")[0]
                    
                    # 自动获取账号名称
                    if self.crawler:
                        # 简单处理，先用sec_uid当名称，用户可以后续编辑
                        name = f"账号_{sec_uid[:8]}"
                        
                        new_account = {
                            "name": name,
                            "sec_uid": sec_uid,
                            "enabled": True
                        }
                        
                        self.config["accounts"].append(new_account)
                        self.save_config()
                        self.load_accounts()
                        url_window.destroy()
                        messagebox.showinfo("成功", f"账号添加成功！\nSecUID: {sec_uid}")
                        self.log(f"从URL添加账号: {name}")
                    else:
                        messagebox.showwarning("警告", "请先配置并保存Cookie")
                else:
                    messagebox.showerror("错误", "URL格式不正确，应该包含/user/")
            except Exception as e:
                messagebox.showerror("错误", f"解析URL失败: {str(e)}")
        
        btn_frame = ttk.Frame(url_window)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="解析并添加", command=parse_and_add, width=12).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=url_window.destroy, width=10).pack(side=tk.LEFT, padx=10)
    
    def edit_account(self):
        """编辑账号"""
        selected = self.account_listbox.curselection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要编辑的账号")
            return
        
        index = selected[0]
        account = self.config["accounts"][index]
        
        edit_window = tk.Toplevel(self.root)
        edit_window.title("编辑账号")
        edit_window.geometry("450x250")
        edit_window.resizable(False, False)
        
        ttk.Label(edit_window, text="账号名称:").pack(anchor=tk.W, padx=20, pady=(20, 5))
        name_entry = ttk.Entry(edit_window, width=50)
        name_entry.insert(0, account.get("name", ""))
        name_entry.pack(padx=20, pady=(0, 10))
        
        ttk.Label(edit_window, text="SecUID:").pack(anchor=tk.W, padx=20, pady=(0, 5))
        sec_uid_entry = ttk.Entry(edit_window, width=50)
        sec_uid_entry.insert(0, account.get("sec_uid", ""))
        sec_uid_entry.pack(padx=20, pady=(0, 10))
        
        enabled_var = tk.BooleanVar(value=account.get("enabled", True))
        ttk.Checkbutton(edit_window, text="启用监控", variable=enabled_var).pack(anchor=tk.W, padx=20, pady=(0, 20))
        
        def save():
            name = name_entry.get().strip()
            sec_uid = sec_uid_entry.get().strip()
            
            if not name or not sec_uid:
                messagebox.showwarning("警告", "账号名称和SecUID不能为空")
                return
            
            self.config["accounts"][index]["name"] = name
            self.config["accounts"][index]["sec_uid"] = sec_uid
            self.config["accounts"][index]["enabled"] = enabled_var.get()
            
            self.save_config()
            self.load_accounts()
            edit_window.destroy()
            messagebox.showinfo("成功", "账号修改成功")
            self.log(f"修改账号: {name}")
        
        btn_frame = ttk.Frame(edit_window)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="保存", command=save, width=10).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=edit_window.destroy, width=10).pack(side=tk.LEFT, padx=10)
    
    def delete_account(self):
        """删除账号"""
        selected = self.account_listbox.curselection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要删除的账号")
            return
        
        index = selected[0]
        account = self.config["accounts"][index]
        
        if messagebox.askyesno("确认删除", f"确定要删除账号 '{account.get('name')}' 吗？"):
            del self.config["accounts"][index]
            self.save_config()
            self.load_accounts()
            messagebox.showinfo("成功", "账号删除成功")
            self.log(f"删除账号: {account.get('name')}")
    
    def save_settings(self):
        """保存设置"""
        interval = self.interval_var.get()
        self.config["monitor_interval"] = interval * 60
        self.config["auto_open_excel"] = self.auto_open_var.get()
        self.config["notify_enabled"] = self.notify_var.get()
        self.save_config()
        messagebox.showinfo("成功", "配置保存成功")
        self.log("配置已保存")
    
    def log(self, message):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def start_monitor(self):
        """开始监控"""
        if not self.config.get("accounts"):
            messagebox.showwarning("警告", "请先添加监控账号")
            return
        
        if not self.crawler:
            messagebox.showwarning("警告", "请先配置并保存Cookie")
            return
        
        self.monitoring = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set("监控运行中...")
        self.log("开始监控")
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def _monitor_loop(self):
        """监控循环"""
        interval = self.config.get("monitor_interval", 300)
        
        while self.monitoring:
            try:
                all_videos = []
                
                for account in self.config["accounts"]:
                    if not account.get("enabled", True):
                        continue
                    
                    sec_uid = account.get("sec_uid", "")
                    name = account.get("name", sec_uid)
                    
                    self.log(f"正在监控账号: {name}")
                    self.status_var.set(f"正在监控: {name}")
                    self.root.update()
                    
                    videos = self.crawler.get_user_videos(sec_uid, max_count=20)
                    all_videos.extend(videos)
                    
                    # 筛选新视频
                    new_count = 0
                    one_day_ago = (datetime.now() - timedelta(days=1)).timestamp()
                    
                    for video in videos:
                        if video["create_timestamp"] > one_day_ago and \
                           video["aweme_id"] not in self.crawler.history["processed_videos"]:
                            
                            new_count += 1
                            self.crawler.history["processed_videos"][video["aweme_id"]] = int(time.time())
                            
                            if video["is_product"] and self.config.get("notify_enabled"):
                                # 弹窗通知
                                messagebox.showinfo("新带货视频", 
                                                  f"账号: {name}\n"
                                                  f"标题: {video['title'][:50]}...\n"
                                                  f"发布时间: {video['create_time']}\n"
                                                  f"商品数: {len(video['products'])}")
                                
                                self.log(f"发现新带货视频: {video['title'][:30]}...")
                
                # 更新表格
                self.current_videos = all_videos
                self.update_table(all_videos)
                
                # 自动导出
                if all_videos and self.config.get("export_excel"):
                    filename = self.crawler.export_to_excel(all_videos, f"监控结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
                    if self.config.get("auto_open_excel"):
                        try:
                            os.startfile(filename)
                        except:
                            pass
                    self.log(f"数据已导出到: {filename}")
                
                # 等待下一次监控
                self.status_var.set(f"监控运行中，下次检查还有 {interval} 秒")
                for i in range(interval):
                    if not self.monitoring:
                        break
                    time.sleep(1)
                    if i % 60 == 0 and i > 0:
                        self.status_var.set(f"监控运行中，下次检查还有 {interval - i} 秒")
                
            except Exception as e:
                self.log(f"监控出错: {str(e)}")
                time.sleep(60)
    
    def stop_monitor(self):
        """停止监控"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_var.set("监控已停止")
        self.log("监控已停止")
    
    def query_videos(self):
        """查询选中账号的视频"""
        selected = self.account_listbox.curselection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要查询的账号")
            return
        
        if not self.crawler:
            messagebox.showwarning("警告", "请先配置并保存Cookie")
            return
        
        index = selected[0]
        account = self.config["accounts"][index]
        sec_uid = account.get("sec_uid", "")
        name = account.get("name", sec_uid)
        
        def query_thread():
            self.status_var.set(f"正在查询账号: {name}")
            self.log(f"开始查询账号: {name} 的视频")
            
            videos = self.crawler.get_user_videos(sec_uid, max_count=50)
            
            # 筛选近一个月的视频
            one_month_ago = (datetime.now() - timedelta(days=30)).timestamp()
            recent_videos = [v for v in videos if v["create_timestamp"] > one_month_ago]
            
            self.current_videos = recent_videos
            self.update_table(recent_videos)
            
            product_count = len([v for v in recent_videos if v["is_product"]])
            self.log(f"查询完成，共找到 {len(recent_videos)} 个近一个月视频，其中 {product_count} 个带货视频")
            self.status_var.set("查询完成")
            
            # 自动导出
            if recent_videos and self.config.get("export_excel"):
                filename = self.crawler.export_to_excel(recent_videos, f"{name}_视频数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
                if self.config.get("auto_open_excel"):
                    try:
                        os.startfile(filename)
                    except:
                        pass
                self.log(f"数据已导出到: {filename}")
        
        threading.Thread(target=query_thread, daemon=True).start()
    
    def refresh_videos(self):
        """刷新视频列表"""
        if self.current_videos:
            self.update_table(self.current_videos)
            self.log("已刷新视频列表")
    
    def update_table(self, videos):
        """更新表格数据"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 添加新数据
        for video in videos:
            if video.get("products"):
                for product in video["products"]:
                    self.tree.insert("", tk.END, values=(
                        video["title"][:50],
                        video["create_time"],
                        "是" if video["is_product"] else "否",
                        product.get("name", "")[:30],
                        product.get("price", ""),
                        video["like_count"],
                        video["comment_count"]
                    ))
            else:
                self.tree.insert("", tk.END, values=(
                    video["title"][:50],
                    video["create_time"],
                    "是" if video["is_product"] else "否",
                    "", "",
                    video["like_count"],
                    video["comment_count"]
                ))
    
    def export_data(self):
        """导出当前数据"""
        if not self.current_videos:
            messagebox.showwarning("警告", "没有可导出的数据，请先查询或监控获取数据")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            initialfile=f"抖音监控数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
        
        if filename:
            self.crawler.export_to_excel(self.current_videos, filename)
            messagebox.showinfo("成功", "数据导出成功")
            self.log(f"数据已导出到: {filename}")
    
    def on_double_click(self, event):
        """双击打开视频链接"""
        selected = self.tree.selection()
        if not selected:
            return
        
        item = selected[0]
        values = self.tree.item(item, "values")
        title = values[0]
        
        # 查找对应的视频链接
        for video in self.current_videos:
            if video["title"].startswith(title[:20]):
                webbrowser.open(video["video_url"])
                break
    
    def export_config(self):
        """导出配置"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("配置文件", "*.json"), ("所有文件", "*.*")],
            initialfile="douyin_monitor_config.json"
        )
        if filename:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("成功", "配置导出成功")
    
    def import_config(self):
        """导入配置"""
        filename = filedialog.askopenfilename(
            filetypes=[("配置文件", "*.json"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    self.config = json.load(f)
                self.save_config()
                self.load_accounts()
                self.interval_var.set(self.config.get("monitor_interval", 300)//60)
                self.auto_open_var.set(self.config.get("auto_open_excel", True))
                self.notify_var.set(self.config.get("notify_enabled", True))
                self.cookie_text.delete("1.0", tk.END)
                self.cookie_text.insert(tk.END, self.config.get("cookie", ""))
                self.init_crawler()
                messagebox.showinfo("成功", "配置导入成功")
                self.log("配置已导入")
            except Exception as e:
                messagebox.showerror("错误", f"配置导入失败: {str(e)}")
    
    def show_help(self):
        """显示帮助"""
        help_text = """
抖音带货监控工具使用说明

1. 配置Cookie：
   - 打开抖音网页版登录
   - 按F12打开开发者工具
   - 复制Request Headers中的完整Cookie
   - 粘贴到Cookie配置框中保存

2. 添加账号：
   - 方法1：点击添加按钮，输入账号名称和SecUID
   - 方法2：点击"快速从URL添加"，直接粘贴账号主页URL

3. 开始监控：
   - 配置好Cookie和账号后
   - 点击开始监控按钮
   - 工具会自动定期检查新视频
   - 发现带货视频会自动通知并导出Excel

4. 查询视频：
   - 选择要查询的账号
   - 点击"查询选中账号视频"
   - 自动获取最新视频并展示

5. 导出数据：
   - 查询或监控后点击导出按钮
   - 可以将所有数据保存为Excel文件
        """
        messagebox.showinfo("使用说明", help_text)
    
    def show_about(self):
        """显示关于"""
        about_text = """
抖音带货监控工具 v2.0

功能特性：
✓ 多账号批量监控
✓ 自动识别带货视频
✓ 提取商品名称、价格、链接
✓ 自动导出Excel表格
✓ Windows可视化界面
✓ 实时弹窗通知

作者：AI助手
GitHub：https://github.com/lost0929-afk/douyin-monitor
        """
        messagebox.showinfo("关于", about_text)
    
    def on_closing(self):
        """关闭窗口事件"""
        if self.monitoring:
            if messagebox.askokcancel("退出", "监控正在运行，确定要退出吗？"):
                self.stop_monitor()
                self.root.destroy()
        else:
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = DouyinMonitorGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
