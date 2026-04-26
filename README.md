# wxui_send

微信 4.x Windows UI 自动化发送工具。通过 Windows UI Automation + PostMessage 操控微信客户端，无需注入、无需网页版。

|  环境  | 版本 |
| :----: | :--: |
|   OS   | [![Windows](https://img.shields.io/badge/Windows-10\|11-white?logo=windows&logoColor=white)](https://www.microsoft.com/) |
|  微信  | [![Wechat](https://img.shields.io/badge/%E5%BE%AE%E4%BF%A1-4.x+-07c160?logo=wechat&logoColor=white)](https://weixin.qq.com/) |
| Python | [![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)](https://www.python.org/) |

## 安装

```bash
cd wxui_send
pip install .
```

## 快速开始

```python
from wxui_send import smart_send

# 最省心：后台优先，失败自动降级前台
smart_send("张三", "你好")

# 多条消息，自动随机间隔（0.5-2s）
smart_send("张三", "在吗", "明天有空吗", "一起吃饭")
```

## 三种用法

```python
from wxui_send import smart_send, send, WeChatBot

# 1. smart_send — 后台优先 + 自动降级 + 随机延迟
smart_send("张三", "你好")

# 2. send — 指定模式
send("张三", "你好")                    # 前台
send("张三", "你好", background=True)   # 后台

# 3. WeChatBot — 完全控制
bot = WeChatBot(background=True, typing_interval=0.1)
bot.send("张三", "你好")
```

## CLI

```bash
# 前台模式
python -m wxui_send send 文件传输助手 "你好"

# 后台模式
python -m wxui_send -b send 文件传输助手 "你好"

# 多条消息
python -m wxui_send send 张三 "第一条" "第二条"

# 自定义打字速度（秒/字）
python -m wxui_send -b -i 0.12 send 张三 "慢速打字"
```

## 两种模式

| | 前台模式（默认） | 后台模式 (`-b`) |
|---|---|---|
| 原理 | UI Automation Click + SendKeys | PostMessage WM_CHAR |
| 切换聊天 | ✅ 搜索任意联系人 | ✅ 可见列表纯后台，其余闪一下窗口搜索 |
| 微信可最小化 | ❌ | ✅ |
| 抢占鼠标键盘 | 是 | 否 |
| 打字延迟 | 默认无（剪贴板粘贴），可选逐字符模式 | 逐字符 + ±30% 随机抖动 |
| 微信在托盘 | ✅ 自动唤醒 | ✅ 自动唤醒 |

### 打字模式

前台和后台都支持 `typing_interval` 参数：

```python
# 前台 - 剪贴板粘贴（默认，瞬间发送）
bot = WeChatBot(background=False)

# 前台 - 逐字符打字（模拟真人，±30% 随机抖动）
bot = WeChatBot(background=False, typing_interval=0.08)

# 后台 - 逐字符（默认 0.08 秒/字）
bot = WeChatBot(background=True, typing_interval=0.08)
```

`typing_interval=0` 使用剪贴板粘贴（仅前台），`>0` 使用逐字符输入。

## 原理

- 微信 4.x 使用 Qt 框架，窗口类名 `mmui::MainWindow`，进程名 `Weixin.exe`
- **前台模式**：`uiautomation` 访问 Qt 控件树，模拟点击和粘贴
- **后台模式**：`PostMessage WM_CHAR` 逐字符发送 + `VK_RETURN` 回车，切换聊天用坐标点击

## 免责声明

仅用于学习 UI Automation 技术，请勿用于违法用途。
