from .wxui_send import WeChatBot
import random
import time

_bot = None
_smart_bot = None


def send(who: str, msg: str, background: bool = False, typing_interval: float = 0.08):
    """快捷发送，自动管理实例"""
    global _bot
    if _bot is None or _bot.background != background:
        _bot = WeChatBot(background=background, typing_interval=typing_interval)
    _bot.send(who, msg)


def smart_send(who: str, *msgs: str, typing_interval: float = 0.08):
    """智能发送：后台优先+自动降级，多条消息间随机间隔

    用法:
        smart_send("张三", "你好")
        smart_send("张三", "第一条", "第二条", "第三条")
    """
    global _smart_bot
    if _smart_bot is None:
        _smart_bot = WeChatBot(background=True, typing_interval=typing_interval, keep_newline=True)
    for i, msg in enumerate(msgs):
        if i > 0:
            time.sleep(random.uniform(0.5, 2.0))
        try:
            _smart_bot.send(who, msg)
        except Exception:
            # 降级前台发送，发完恢复后台
            fallback = WeChatBot(background=False)
            fallback.send(who, msg)
            _smart_bot = WeChatBot(background=True, typing_interval=typing_interval)


__all__ = ["WeChatBot", "send", "smart_send"]
