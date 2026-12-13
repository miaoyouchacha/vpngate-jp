@echo off
REM 本地合并（在你的 Windows 电脑上双击运行）
REM 1. 先把你的机场订阅链接单独存进 airport-url.txt（一行，不要发给任何人，不要提交到 GitHub）
REM 2. 把下面 JP_URL 改成你自己的 GitHub Pages 地址
REM 3. 双击本文件，生成 merged.yaml，导入 Clash Verge 当本地配置用
set JP_URL=https://miaoyouchacha.github.io/vpngate-jp/vpngate-jp.yaml
python scripts\merge_airport.py --jp-url %JP_URL% --airport-url-file airport-url.txt --out merged.yaml
pause
