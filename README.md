# Lisa：个人 agent

跑在家里 Mac mini 上的私人助理“大脑”。第一阶段做的是**每天早上的语音播报**：拉取天气、日程、佳明健康数据和支付宝账单，由 MiniMax-M3 写成口播稿，再用 MiniMax 合成语音（两者共用一个 MiniMax 国际版 key；以后可在配置里切换到 Claude），在 Mac mini 上播放，同时推送文字到 iPhone。

整体方案见项目里的规划文档。所有原始数据只存在本机 `data/` 目录（已在 `.gitignore` 中排除），发给模型的只有整理好的少量事实。

## 目录

| 路径 | 作用 |
| --- | --- |
| `config/profile.md` | 个人画像，每次都会带给模型，自己编辑 |
| `config/briefing.yaml` | 播报内容、顺序、城市、日历、语音设置 |
| `agent/sources/` | 各数据源：天气、日历、佳明、支付宝 |
| `agent/facts.py` | 把数据算成播报用的事实（数字由代码算，不让模型算） |
| `agent/briefing.py` | 生成播报稿、合成语音、播放、推送 |
| `deploy/` | Mac mini 上的定时任务（launchd） |
| `data/` | 本地数据库、账单收件箱、历史播报（不进 Git） |

## 在 Mac mini 上安装

```bash
git clone https://github.com/Simon-ZSM/lisa-agent.git ~/lisa-agent
cd ~/lisa-agent
python3 -m venv .venv && source .venv/bin/activate   # 需要 Python 3.11+；系统版本太旧时可用 `uv venv --python 3.12 .venv`
pip install -e '.[dev]'
cp .env.example .env        # 填写各个 key
agent init
```

需要准备的账号和 key：

1. **MiniMax 国际版 API key**：直接从 Z Brand Studio 项目的 `.env.local` 复制 `MINIMAX_API_KEY` 和 `MINIMAX_GROUP_ID` 两行到本项目的 `.env`。写稿和语音合成都用它。音色可以在 MiniMax 控制台试听后，把 `voice_id` 写进 `config/briefing.yaml`。
2. （可选）**Claude API key**：以后想换成 Claude 写稿，`pip install -e '.[claude]'`，填 `ANTHROPIC_API_KEY`，并把 `config/briefing.yaml` 的 `provider` 改成 `claude`。
3. **Bark**：iPhone 上从 App Store 装 Bark，把 App 里的 key 填入 `BARK_KEY`。
4. **佳明**：填 `GARMIN_EMAIL` 和 `GARMIN_PASSWORD`。第一次运行 `agent sync-garmin` 会登录并把 token 缓存在 `data/garmin_tokens/`；如果开了两步验证，按提示输入验证码。

然后编辑 `config/profile.md` 和 `config/briefing.yaml`（城市经纬度、时区、日历链接）。

## 日常使用

```bash
agent brief --dry-run          # 只看收集到的事实，不花钱
agent brief --no-tts --no-push # 生成文字稿看看效果
agent brief                    # 完整跑一遍：文字 + 语音 + 播放 + 推送
agent sync-garmin              # 手动同步佳明
agent import                   # 导入 data/inbox/ 里的支付宝账单
```

### 支付宝账单

支付宝没有个人账单 API，需要定期手动导出：支付宝 App → 我的 → 账单 → 右上角“…” → 开具交易流水证明 → 用于个人对账 → 选时间范围 → 发到邮箱。解压邮件附件（解压密码在支付宝消息里），把 CSV 放进 `data/inbox/`。早上的定时任务会自动导入，导入后移到 `data/inbox/done/`，重复导入不会重复记账。账单没更新时，播报会提醒你。

### 日历

iCloud 日历：在 iPhone 或 Mac 的日历里把要播报的日历设为“公开日历”，复制链接，把开头的 `webcal://` 改成 `https://`，写进 `config/briefing.yaml` 的 `calendars`。注意：知道这个链接的人都能看到该日历，链接不要外传。

### 佳明失效时的备选

`garminconnect` 是非官方库，佳明改版时可能暂时失效。失效时播报会跳过健康部分，不影响其他内容。长期备选是让佳明同步到 Apple 健康，再用 iPhone 导出，后续阶段再接入。

## 每天早上自动播报

```bash
sed "s#/Users/YOU#$HOME#g" deploy/com.lisa-agent.morning.plist > ~/Library/LaunchAgents/com.lisa-agent.morning.plist
launchctl load ~/Library/LaunchAgents/com.lisa-agent.morning.plist
launchctl start com.lisa-agent.morning   # 立刻试跑一次
```

默认每天 6:45 执行 `agent morning`：同步佳明 → 导入账单 → 生成并播报。改时间就改 plist 里的 `Hour` / `Minute`，然后 `launchctl unload` 再 `load`。Mac mini 需要保持开机，并在“系统设置 → 能源”里关闭自动睡眠。

## 测试

```bash
pytest
```

## 后续阶段

- 阶段二：随时问答（数据工具 MCP 化、iPhone 快捷指令提问、长期记忆）
- 阶段三：Home Assistant Voice 语音盒子、周报月报
- 阶段四：管理网页、审计日志
