# 日本家宽订阅（VPN Gate / Mihomo，机场前置版）

链路：电脑 → 机场节点（前置）→ 日本家宽节点 → 网站。
OpenVPN 握手从机场的境外落点发起，在大陆直连会被干扰的问题由前置解决；
网站看到的出口是日本家宽 IP，不是机场 IP。

上游：[erick-hj010/vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub) v0.5.0，
`scripts/build_clash.py` 未改动，`scripts/merge_airport.py` 是我新写的本地合并脚本。
原贴里的 `tgai521/vpngate-auto-sub` 已 404，账号也搜不到，改用这个上游版。

## 两个地址，别弄混

- 日本池订阅（公开、安全，每小时自动刷新）：
  `https://miaoyouchacha.github.io/vpngate-jp/vpngate-jp.yaml`
  里面只有公开的 VPN Gate 节点，没有你的机场信息。
- 最终合并配置 `merged.yaml`：**只在你本地电脑上生成、本地导入，不要上传到 GitHub。**
  它里面含你的机场订阅链接，公开出去等于把机场账号送人。

## 部署步骤

### A. GitHub 部分（做一次）

1. 在 GitHub 新建一个**公开**仓库，例如 `vpngate-jp`。
2. 把本目录所有文件推到 `main` 分支。**不要**放 `airport-url.txt`、`merged.yaml` 进去，
   它们已在 `.gitignore` 里。
3. Settings → Pages：Source 选 **Deploy from a branch**，Branch 选 `main`，文件夹选 `/docs`，Save。
4. Actions → `Update VPN Gate JP subscription` → Run workflow，手动跑一次。
   跑完后 `docs/vpngate-jp.yaml` 出现，上面的日本池订阅链接就能打开了。
   之后每小时 17 分自动跑一次，有变化才提交。

### B. Windows 本地合并（每次刷新池子后做一次，约每周一次也行）

1. 在你电脑上新建一个文件 `airport-url.txt`，里面只写一行：你的机场订阅链接。
   **这个链接不要发在聊天里、不要提交到 GitHub、不要发给任何人。**
2. 打开 `merge-local.bat`，把里面的 `JP_URL` 改成你自己的日本池订阅链接，保存。
3. 双击 `merge-local.bat`，生成 `merged.yaml`。
   也可以直接跑：`python scripts\merge_airport.py --jp-url <日本池链接> --airport-url-file airport-url.txt --out merged.yaml`
4. 在 Clash Verge 里导入 `merged.yaml` 当本地配置（不是订阅链接），
   选「节点选择」→「总出口」。默认走家宽，家宽全灭时自动落回机场直连。

## 重要提醒

- 客户端内核 Mihomo ≥ 1.19.34，低版本不认 OpenVPN 出站，节点会全红。
- 日本池只取 TCP 节点（`--tcp-only`），因为多数机场节点不转发 UDP。
- 节点是志愿者家里的宽带，说关就关，池子每小时刷新、客户端每 180 秒测速切换，
  仍可能短暂断线。速度受家宽上行限制，别指望跑满本地带宽。
- 节点密码是 VPN Gate 公开的 `vpn` / `vpn`，流量会经过志愿者节点，
  节点运营者能看到目标 IP（和任何 VPN 一样），正常流量已有 TLS。
  别用它登录特别敏感的账号，也别拿它干违法的事。
- 如果 Actions 跑失败，先看 Actions 日志：最常见是 VPN Gate 清单暂时拉不到，
  脚本会非零退出、不覆盖旧订阅，等下一小时再跑就行。

## 本地测试（可选）

```bash
python3 scripts/build_clash.py --country JP --tcp-only --out vpngate-jp.yaml
```

需要 Python 3.10+，无第三方依赖。
