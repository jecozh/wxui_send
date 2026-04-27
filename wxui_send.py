"""微信 4.x Windows UI 自动化发送模块

前台模式: UI Automation Click + 剪贴板粘贴，支持搜索任意联系人
后台模式: PostMessage WM_CHAR + Enter，微信可最小化，可见列表纯后台切换，其余闪一下窗口搜索
"""
import time
import ctypes
import random
import uiautomation as auto
import pyperclip

user32 = ctypes.windll.user32

WM_CHAR = 0x0102
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
VK_RETURN = 0x0D


def _find_wnd():
    wnd = auto.WindowControl(ClassName="mmui::MainWindow", searchDepth=1)
    if not wnd.Exists(0, 0):
        # 尝试从托盘唤醒微信
        import subprocess
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Weixin.exe", "/NH"],
            capture_output=True, text=True
        )
        if "Weixin.exe" not in r.stdout:
            raise RuntimeError("微信进程未运行，请先启动微信")

        # 点击系统托盘中的微信图标唤醒
        tray = auto.PaneControl(ClassName="Shell_TrayWnd")
        for btn in tray.GetChildren():
            # 递归找托盘图标
            for item in _walk(btn, 6):
                name = item.Name or ""
                if "微信" in name and "NotifyItemIcon" in (item.AutomationId or ""):
                    item.DoubleClick()
                    time.sleep(1)
                    wnd = auto.WindowControl(
                        ClassName="mmui::MainWindow", searchDepth=1
                    )
                    if wnd.Exists(2, 0.3):
                        return wnd

        raise RuntimeError("无法从托盘唤醒微信，请手动打开")
    return wnd


def _walk(ctrl, max_depth, depth=0):
    if depth > max_depth:
        return
    yield ctrl
    for c in ctrl.GetChildren():
        yield from _walk(c, max_depth, depth + 1)


class _BaseSender:
    def __init__(self):
        self._wnd = _find_wnd()

    def current_chat(self) -> str:
        label = self._wnd.TextControl(
            AutomationId=(
                "content_view.top_content_view.title_h_view."
                "left_v_view.left_content_v_view.left_ui_."
                "big_title_line_h_view.current_chat_name_label"
            )
        )
        return label.Name if label.Exists(1, 0.3) else ""


class ForegroundSender(_BaseSender):
    """前台模式：支持切换聊天 + 发消息，需要微信窗口可见"""

    def __init__(self, typing_interval: float = 0):
        super().__init__()
        # 确保微信窗口在最前面
        import ctypes
        hwnd = self._wnd.NativeWindowHandle
        if hwnd:
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        self._wnd.SetActive()
        self._interval = typing_interval
        time.sleep(0.3)

    def send(self, who: str, msg: str):
        if self.current_chat() != who:
            self._chat_with(who)
            time.sleep(0.5)
        self._type_and_send(msg)

    def _chat_with(self, who: str):
        self._wnd.SetActive()
        time.sleep(0.2)
        session = self._wnd.ListItemControl(AutomationId=f"session_item_{who}")
        if session.Exists(1, 0.3):
            session.Click()
            time.sleep(0.3)
            return
        self._search_and_click(who)

    def _search_and_click(self, who: str):
        search_box = self._wnd.EditControl(ClassName="mmui::XValidatorTextEdit")
        if not search_box.Exists(2, 0.3):
            raise RuntimeError("搜索框未找到")
        search_box.Click()
        time.sleep(0.3)
        auto.SendKeys("{Ctrl}a")
        time.sleep(0.05)
        old = pyperclip.paste()
        pyperclip.copy(who)
        auto.SendKeys("{Ctrl}v")
        time.sleep(0.8)
        result = self._wnd.ListItemControl(
            Name=who, ClassName="mmui::SearchContentCellView", searchDepth=10
        )
        if result.Exists(2, 0.3):
            result.Click()
            time.sleep(0.3)
            pyperclip.copy(old)
        else:
            pyperclip.copy(old)
            auto.SendKeys("{Escape}")
            raise RuntimeError(f"搜索不到联系人: {who}")

    def _type_and_send(self, msg: str):
        input_field = self._wnd.EditControl(AutomationId="chat_input_field")
        if not input_field.Exists(3, 0.3):
            raise RuntimeError("输入框未找到")
        input_field.Click()
        time.sleep(0.15)
        if self._interval > 0:
            # 逐字符模式：模拟真人打字
            for ch in msg:
                if ch == '\n':
                    auto.SendKeys("{Shift}{Enter}", interval=0)
                else:
                    auto.SendKeys(ch, interval=0)
                jitter = self._interval * random.uniform(0.7, 1.3)
                time.sleep(jitter)
        else:
            # 剪贴板模式：瞬间粘贴
            old = pyperclip.paste()
            pyperclip.copy(msg)
            auto.SendKeys("{Ctrl}v")
            time.sleep(0.15)
            pyperclip.copy(old)
        send_btn = self._wnd.ButtonControl(Name="发送", ClassName="mmui::XOutlineButton")
        if not send_btn.Exists(2, 0.3):
            raise RuntimeError("发送按钮未找到")
        send_btn.Click()
        time.sleep(0.2)


WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202


class BackgroundSender(_BaseSender):
    """后台模式：通过 PostMessage 发消息，微信可最小化，支持切换聊天"""

    def __init__(self, typing_interval: float = 0.08, keep_newline: bool = False):
        super().__init__()
        self._hwnd = self._wnd.NativeWindowHandle
        if not self._hwnd:
            raise RuntimeError("无法获取微信窗口句柄")
        self._interval = typing_interval
        self._keep_newline = keep_newline
        self._wnd_rect = self._wnd.BoundingRectangle

    def _tray_activate(self):
        """通过托盘图标点击唤醒/隐藏微信"""
        tray = auto.PaneControl(ClassName="Shell_TrayWnd")
        for item in _walk(tray, 8):
            name = item.Name or ""
            if "微信" in name and "NotifyItemIcon" in (item.AutomationId or ""):
                item.DoubleClick()
                time.sleep(0.5)
                return
        # 托盘找不到，fallback
        user32.ShowWindow(self._hwnd, 9)
        user32.SetForegroundWindow(self._hwnd)

    def send(self, who: str, msg: str):
        if self.current_chat() != who:
            self._chat_with(who)
            time.sleep(0.3)
            # 验证切换是否成功
            if self.current_chat() != who:
                raise RuntimeError(f"切换聊天失败: 当前是 '{self.current_chat()}'，目标是 '{who}'")
        self._type_and_send(msg)

    def _chat_with(self, who: str):
        """后台切换聊天：先尝试PostMessage点击会话项，找不到则短暂恢复窗口搜索"""
        item = self._wnd.ListItemControl(AutomationId=f"session_item_{who}")
        if item.Exists(1, 0.3):
            rect = item.BoundingRectangle
            x = int((rect.left + rect.right) / 2 - self._wnd_rect.left)
            y = int((rect.top + rect.bottom) / 2 - self._wnd_rect.top)
            lParam = y << 16 | x
            user32.PostMessageW(self._hwnd, WM_LBUTTONDOWN, 1, lParam)
            time.sleep(0.05)
            user32.PostMessageW(self._hwnd, WM_LBUTTONUP, 0, lParam)
            time.sleep(0.5)
            return

        # 会话列表没有，通过托盘唤醒微信再搜索
        self._tray_activate()
        time.sleep(0.5)
        try:
            search_box = self._wnd.EditControl(ClassName="mmui::XValidatorTextEdit")
            search_box.Click()
            time.sleep(0.3)
            auto.SendKeys("{Ctrl}a")
            time.sleep(0.05)
            old = pyperclip.paste()
            pyperclip.copy(who)
            auto.SendKeys("{Ctrl}v")
            time.sleep(0.8)
            result = self._wnd.ListItemControl(
                Name=who, ClassName="mmui::SearchContentCellView", searchDepth=10
            )
            if result.Exists(2, 0.3):
                result.Click()
                time.sleep(0.3)
                pyperclip.copy(old)
            else:
                pyperclip.copy(old)
                auto.SendKeys("{Escape}")
                raise RuntimeError(f"搜索不到联系人: {who}")
        finally:
            # 搜索完最小化回去
            self._wnd_rect = self._wnd.BoundingRectangle
            user32.ShowWindow(self._hwnd, 6)  # SW_MINIMIZE

    def _type_and_send(self, msg: str):
        if '\n' in msg and self._keep_newline:
            # 降级前台逐字模式（保留换行，需闪一下窗口）
            user32.SetForegroundWindow(self._hwnd)
            time.sleep(0.3)
            input_field = self._wnd.EditControl(AutomationId="chat_input_field")
            if input_field.Exists(2, 0.3):
                input_field.Click()
                time.sleep(0.15)
                for ch in msg:
                    if ch == '\n':
                        auto.SendKeys("{Shift}{Enter}", interval=0)
                    else:
                        auto.SendKeys(ch, interval=0)
                    jitter = self._interval * random.uniform(0.7, 1.3)
                    time.sleep(jitter)
                send_btn = self._wnd.ButtonControl(Name="发送", ClassName="mmui::XOutlineButton")
                if send_btn.Exists(2, 0.3):
                    send_btn.Click()
            time.sleep(0.2)
            return

        for ch in msg:
            user32.PostMessageW(self._hwnd, WM_CHAR, ord(ch), 0)
            jitter = self._interval * random.uniform(0.7, 1.3)
            time.sleep(jitter)
        time.sleep(0.2)
        user32.PostMessageW(self._hwnd, WM_KEYDOWN, VK_RETURN, 0)
        user32.PostMessageW(self._hwnd, WM_KEYUP, VK_RETURN, 0)
        time.sleep(0.15)


class WeChatBot:
    """统一入口，通过 background 参数选择模式"""

    def __init__(self, background: bool = False, typing_interval: float = 0.08, keep_newline: bool = False):
        if background:
            self._sender = BackgroundSender(typing_interval=typing_interval, keep_newline=keep_newline)
        else:
            self._sender = ForegroundSender(typing_interval=typing_interval)
        self.background = background

    def send(self, who: str, msg: str):
        self._sender.send(who, msg)

    def current_chat(self) -> str:
        return self._sender.current_chat()
