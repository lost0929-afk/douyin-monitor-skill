# 抖音带货监控工具

## 功能介绍
监控指定抖音账号的最新作品，自动识别带货视频，提取商品链接，支持实时通知和数据导出。

## 快速开始

### 1. 安装依赖
```bash
pip install requests beautifulsoup4 lxml pandas openpyxl
```

### 2. 配置监控账号
编辑`config.json`文件，添加要监控的抖音账号：
```json
{
  "accounts": [
    {
      "name": "你要监控的账号名称",
      "sec_uid": "抖音账号的sec_uid",
      "enabled": true
    }
  ],
  "monitor_interval": 300,  // 监控间隔，单位秒（默认5分钟）
  "notify_enabled": true,    // 是否开启通知
  "export_excel": true       // 是否自动导出Excel
}
```

### 3. 启动监控
```bash
python douyin_monitor.py run
```

### 4. 单次查询账号视频
```bash
# 查询指定账号的最新10个视频
python douyin_monitor.py query MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn

# 查询最新20个视频
python douyin_monitor.py query MS4wLjABAAAA_Fh1g7UfiZEK9MfdSfyjyeXqHxMtfDveieKSyDDI3faQJPuDTme0pJaZDpeirhLn --count 20
```

## 获取sec_uid的方法
1. 打开抖音网页版，进入要监控的账号主页
2. 浏览器地址栏中的URL格式为：`https://www.douyin.com/user/sec_uid`
3. 复制`user/`后面的字符串就是sec_uid

## 高级配置

### 配置Cookie（可选）
配置抖音登录Cookie可以获取更完整的数据，避免风控：
1. 浏览器登录抖音网页版
2. F12打开开发者工具，复制Request Headers中的Cookie
3. 粘贴到config.json的`cookie`字段

### 配置代理（可选）
如果IP被限制，可以配置代理：
```json
"proxy": "http://127.0.0.1:7890"
```

### 通知功能
目前默认打印到控制台，可以根据需要扩展支持：
- 飞书/企业微信Webhook通知
- 邮件通知
- 短信通知

## 输出说明
监控到新的带货视频时，会自动：
1. 打印通知信息到控制台
2. 导出Excel文件，包含视频信息和商品链接
3. 记录到历史记录，避免重复通知

## 注意事项
1. 本工具仅用于学习交流，请勿用于商业用途
2. 请遵守抖音平台规则，监控间隔建议不小于5分钟
3. 建议使用小号Cookie，避免主号被风控
4. 如遇验证码或滑块，请手动验证后更新Cookie

## 常见问题

### Q: 为什么获取不到商品链接？
A: 需要配置登录后的Cookie，未登录状态下可能无法获取完整的带货信息。

### Q: 提示请求失败怎么办？
A: 可能是IP被限制，可以尝试配置代理或延长监控间隔。

### Q: 支持多账号监控吗？
A: 支持，在config.json的accounts数组中添加多个账号即可。
