#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
导出抖音账号近一个月的视频数据
"""

import requests
from bs4 import BeautifulSoup
import json
import re
import time
import pandas as pd
from datetime import datetime, timedelta

# 读取配置中的Cookie
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)
cookie = config.get('cookie', '')

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36',
    'Referer': 'https://www.douyin.com/',
    'Cookie': cookie
}

session = requests.Session()
session.headers.update(headers)

print('🔍 正在获取账号视频列表...')
sec_uid = 'MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn'
url = f'https://www.douyin.com/user/{sec_uid}'

videos = []

try:
    response = session.get(url, timeout=20)
    print(f'页面请求状态码：{response.status_code}')
    
    # 保存页面内容用于调试
    with open('page.html', 'w', encoding='utf-8') as f:
        f.write(response.text[:50000])  # 保存前5万字符
    print('页面内容已保存到page.html')
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 查找所有a标签，提取视频链接
    video_links = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.startswith('/video/'):
            video_id = href.split('/')[-1]
            if video_id not in video_links:
                video_links.append(video_id)
    
    print(f'找到 {len(video_links)} 个视频链接')
    
    # 遍历视频ID获取详情
    for i, video_id in enumerate(video_links[:20]):  # 先获取20个
        try:
            print(f'正在获取第{i+1}/{len(video_links)}个视频详情...')
            video_url = f'https://www.douyin.com/video/{video_id}'
            video_response = session.get(video_url, timeout=10)
            
            # 提取视频数据
            video_soup = BeautifulSoup(video_response.text, 'html.parser')
            scripts = video_soup.find_all('script')
            
            for script in scripts:
                if script.string and 'window._ROUTER_DATA' in script.string:
                    try:
                        json_text = re.search(r'window._ROUTER_DATA\s*=\s*(.*?);', script.string).group(1)
                        data = json.loads(json_text)
                        
                        # 查找视频详情
                        def find_aweme_detail(data):
                            if isinstance(data, dict):
                                if 'aweme_detail' in data:
                                    return data['aweme_detail']
                                for k, v in data.items():
                                    res = find_aweme_detail(v)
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
                            create_time = datetime.fromtimestamp(aweme_detail.get('create_time', 0))
                            # 只保留近一个月的视频
                            if create_time >= datetime.now() - timedelta(days=30):
                                is_product = aweme_detail.get('with_goods', False)
                                video_info = {
                                    '视频ID': aweme_detail.get('aweme_id', ''),
                                    '视频标题': aweme_detail.get('desc', ''),
                                    '发布时间': create_time.strftime('%Y-%m-%d %H:%M:%S'),
                                    '点赞数': aweme_detail.get('statistics', {}).get('digg_count', 0),
                                    '评论数': aweme_detail.get('statistics', {}).get('comment_count', 0),
                                    '分享数': aweme_detail.get('statistics', {}).get('share_count', 0),
                                    '是否带货': '是' if is_product else '否',
                                    '商品链接': 'https://www.douyin.com/video/' + video_id if is_product else '',
                                    '视频链接': f'https://www.douyin.com/video/{video_id}'
                                }
                                videos.append(video_info)
                                print(f'✅ 成功获取：{video_info["视频标题"][:20]}... | 带货：{video_info["是否带货"]}')
                            break
                    except Exception as e:
                        print(f'解析视频详情失败：{e}')
                        continue
            
            time.sleep(1)  # 避免请求太快
            
        except Exception as e:
            print(f'获取视频详情失败：{e}')
            continue

except Exception as e:
    print(f'请求账号页面失败：{e}')

# 去重
unique_videos = []
seen_ids = set()
for v in videos:
    if v['视频ID'] not in seen_ids:
        seen_ids.add(v['视频ID'])
        unique_videos.append(v)

# 保存到Excel
if unique_videos:
    df = pd.DataFrame(unique_videos)
    filename = f'抖音账号近一个月视频_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    df.to_excel(filename, index=False)
    print(f'\n✅ 提取完成！共找到{len(unique_videos)}个近一个月的视频')
    print(f'📊 其中带货视频：{len([v for v in unique_videos if v["是否带货"] == "是"])}个')
    print(f'📁 文件已保存为：{filename}')
    
    # 打印预览
    print('\n📋 视频列表预览：')
    for i, v in enumerate(unique_videos, 1):
        print(f'{i}. 【{v["是否带货"]}】{v["视频标题"][:40]}... | {v["发布时间"]} | 点赞：{v["点赞数"]}')
else:
    print('\n❌ 未获取到视频数据，请检查Cookie是否有效')
