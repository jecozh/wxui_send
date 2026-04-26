"""CLI 入口: python -m wxbot419 send <目标> <消息>..."""
import argparse
import sys
from .wxui_send import WeChatBot


def main():
    parser = argparse.ArgumentParser(prog="wxbot419", description="微信 4.x 自动化工具")
    parser.add_argument("-b", "--background", action="store_true",
                        help="后台模式（微信可最小化，但只能发到当前聊天）")
    parser.add_argument("-i", "--interval", type=float, default=0.08,
                        help="后台模式打字间隔秒数（默认0.08，模拟正常打字速度）")
    sub = parser.add_subparsers(dest="cmd")

    sp = sub.add_parser("send", help="发送消息")
    sp.add_argument("who", help="目标联系人/群名称")
    sp.add_argument("messages", nargs="+", help="要发送的消息（多条逐条发送）")

    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        sys.exit(1)

    mode = "后台" if args.background else "前台"
    bot = WeChatBot(background=args.background, typing_interval=args.interval)

    if args.cmd == "send":
        for msg in args.messages:
            bot.send(args.who, msg)
            print(f"✅ [{mode}] -> {args.who}: {msg}")


if __name__ == "__main__":
    main()
