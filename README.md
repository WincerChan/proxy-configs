# Proxy Configs

个人代理配置项目，维护 Clash / Mihomo、Quantumult X 和 Latch 三套配置。

## 当前稳定版本

- Clash / Mihomo: `dist/clash/clash-naixi-stable.yaml`
- Quantumult X: `dist/quanx/quantumultx-naixi-stable.conf`
- Latch: `dist/latch/latch-naixi-stable.yaml`（分流导入文件，适配说明见 [Latch 文档](docs/latch.md)）

## 设计原则

- 机场订阅只作为节点来源
- 只保留一个手动节点选择组
- 地区节点全部使用自动切换
- AI / Telegram / Crypto / Netflix 等作为终端分流组
- 🧠 Claude 独立于 AI，默认走 `land-jp`，可单独选择地区或手动节点；其余 AI 服务保留原 AI 策略
- ⌨️ CPA / ⛓️ DDDD 分别精确匹配 `cpa.itswincer.net` / `ddddpool.uk`，默认走日本自动，可独立切换出口
- Crypto 默认保留手动节点选择，避免交易场景频繁换 IP
- Premium 节点默认排除
- 流量信息节点从节点选择和自动切换组中排除

## 测试清单

- chatgpt.com → AI
- platform.claude.com / api.anthropic.com → 🧠 Claude
- cpa.itswincer.net → ⌨️ CPA
- ddddpool.uk → ⛓️ DDDD
- telegram.org → Telegram
- youtube.com → YouTube
- github.com → GitHub
- binance.com → Crypto
- baidu.com → DIRECT

## 修改流程

构建前运行 `python3 -m pip install -r requirements.txt`，再运行 `python3 scripts/build-release.py stable`，生成三份配置。Latch 独立策略选择在 `src/latch/profile.json` 中维护。

1. 修改 `src/`
2. 生成 `dist/`
3. 导入客户端测试
4. 通过后更新 CHANGELOG
5. 打 tag
