---
name: douyin-monitor
description: 抖音账号监控技能，监控指定抖音账号的最新作品，自动识别带货视频，提取商品链接，支持实时通知和数据导出。使用场景：监控抖音账号带货动态、跟踪商品链接、获取最新带货视频信息。
---

# 抖音带货监控技能

## 功能描述
监控指定抖音账号的最新作品，自动识别带货视频，提取商品橱窗链接、小黄车链接，支持实时通知和数据导出。

## 核心功能
- ✅ 账号作品监控：定时抓取指定抖音账号的最新作品
- ✅ 带货视频识别：自动判断视频是否为带货视频
- ✅ 商品链接提取：自动提取视频中的商品链接、小黄车链接
- ✅ 实时通知：新带货视频发布时实时推送通知
- ✅ 数据记录：自动保存视频信息、商品信息到Excel
- ✅ 多账号支持：可同时监控多个抖音账号
- ✅ 历史查询：支持查询历史监控数据

## 使用方法

### 1. 配置监控账号
在`config.json`中添加要监控的抖音账号：
```json
{
  "accounts": [
    {
      "name": "账号名称",
      "sec_uid": "MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn",
      "enabled": true
    }
  ],
  "monitor_interval": 300,  // 监控间隔，单位秒（默认5分钟）
  "notify_enabled": true,    // 是否开启通知
  "export_excel": true       // 是否自动导出Excel
}
```

### 2. 启动监控
```bash
python douyin_monitor.py run
```

### 3. 单次查询账号最新视频
```bash
python douyin_monitor.py query <sec_uid>
```

## API接口说明

### 获取账号作品列表
```python
from douyin_monitor import DouyinMonitor

monitor = DouyinMonitor()
videos = monitor.get_user_videos(sec_uid="MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn", count=10)
```

返回字段说明：
- `aweme_id`: 视频ID
- `title`: 视频标题
- `create_time`: 发布时间
- `duration`: 视频时长
- `like_count`: 点赞数
- `comment_count`: 评论数
- `share_count`: 分享数
- `is_product`: 是否为带货视频
- `product_links`: 商品链接列表
- `video_url`: 视频链接

### 提取视频商品链接
```python
product_links = monitor.get_product_links(aweme_id="视频ID")
```

## 输出数据格式
Excel导出包含以下字段：
| 字段 | 说明 |
|------|------|
| 账号名称 | 被监控的抖音账号名称 |
| 视频标题 | 视频标题 |
| 发布时间 | 视频发布时间 |
| 点赞数 | 视频点赞数 |
| 评论数 | 视频评论数 |
| 是否带货 | 是/否 |
| 商品链接 | 提取到的商品链接，多个用换行分隔 |
| 视频链接 | 抖音视频链接 |

## 配置说明
- `monitor_interval`: 监控间隔，建议不小于5分钟，避免被风控
- `cookie`: 可选，配置抖音登录Cookie，可获取更完整的数据
- `notify_webhook`: 可选，配置通知Webhook地址，新视频时自动推送
- `proxy`: 可选，配置代理IP，避免IP被封

## 注意事项
1. 本工具仅用于学习交流，请勿用于商业用途
2. 请遵守抖音平台规则，不要频繁抓取数据
3. 建议使用小号Cookie，避免主号被风控
4. 如遇验证码或滑块，请手动验证后更新Cookie
