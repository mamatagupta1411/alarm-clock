#!/usr/bin/env python3
"""CLI entry point for the alarm clock."""

import argparse
import sys
import time

import alarm_clock


def cmd_set(args: argparse.Namespace) -> None:
    try:
        alarm = alarm_clock.add_alarm(args.time, label=args.label or "")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    label_part = f" — {alarm['label']}" if alarm["label"] else ""
    print(f"Alarm set  [{alarm['id']}]  {alarm['time']}{label_part}")


def cmd_list(args: argparse.Namespace) -> None:
    alarms = alarm_clock.list_alarms()
    if not alarms:
        print("No alarms scheduled.")
        return
    print(f"{'ID':<10} {'Time':<8} Label")
    print("-" * 40)
    for a in alarms:
        label = a.get("label") or ""
        print(f"{a['id']:<10} {a['time']:<8} {label}")


def cmd_delete(args: argparse.Namespace) -> None:
    removed = alarm_clock.delete_alarm(args.id)
    if removed:
        print(f"Alarm {args.id} deleted.")
    else:
        print(f"No alarm with ID '{args.id}' found.", file=sys.stderr)
        sys.exit(1)


def cmd_start(args: argparse.Namespace) -> None:
    alarm_clock.restore_alarms()
    alarms = alarm_clock.list_alarms()
    if alarms:
        print(f"{len(alarms)} alarm(s) armed. Waiting… (Ctrl+C to stop)")
    else:
        print("No alarms scheduled. Waiting for new alarms… (Ctrl+C to stop)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="alarm-clock",
        description="A simple CLI alarm clock.",
    )
    sub = parser.add_subparsers(dest="command", metavar="command")
    sub.required = True

    # set
    p_set = sub.add_parser("set", help="Set a new alarm (HH:MM, 24-hour)")
    p_set.add_argument("time", help="Alarm time in HH:MM format (24-hour)")
    p_set.add_argument("--label", "-l", default="", help="Optional alarm label/message")
    p_set.set_defaults(func=cmd_set)

    # list
    p_list = sub.add_parser("list", help="List all scheduled alarms")
    p_list.set_defaults(func=cmd_list)

    # delete
    p_del = sub.add_parser("delete", help="Delete an alarm by ID")
    p_del.add_argument("id", help="Alarm ID (shown by 'list')")
    p_del.set_defaults(func=cmd_delete)

    # start
    p_start = sub.add_parser("start", help="Start the alarm daemon (blocks until Ctrl+C)")
    p_start.set_defaults(func=cmd_start)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
