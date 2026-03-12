@echo off
echo 正在打包抖音监控工具为Windows可执行文件...
pyinstaller --onefile --windowed --name "抖音带货监控工具" --icon=app.ico --add-data "config.json;." douyin_gui.py
echo 打包完成！可执行文件在dist目录下
pause
