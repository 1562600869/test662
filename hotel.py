#!/usr/bin/env python3

import argparse
import json
import os
import sys
from datetime import date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hotel_data.json")


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"rooms": {}, "bookings": [], "next_id": 1}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cmd_add_room(args):
    data = load_data()
    room_no = args.room
    if room_no in data["rooms"]:
        print(f"错误：客房 {room_no} 已存在")
        sys.exit(1)
    price_cents = args.price * 100
    data["rooms"][room_no] = {
        "type": args.type,
        "price": price_cents,
    }
    save_data(data)
    print(f"已添加客房 {room_no}（{args.type}，{args.price}元/晚）")


def cmd_book(args):
    data = load_data()
    room_no = args.room
    if room_no not in data["rooms"]:
        print(f"错误：客房 {room_no} 不存在")
        sys.exit(1)
    checkin = date.fromisoformat(args.checkin)
    checkout = date.fromisoformat(args.checkout)
    if checkin >= checkout:
        print("错误：入住日期必须早于退房日期")
        sys.exit(1)
    for b in data["bookings"]:
        if b["room"] == room_no and b["status"] == "booked":
            b_checkin = date.fromisoformat(b["checkin"])
            b_checkout = date.fromisoformat(b["checkout"])
            if checkin < b_checkout and b_checkin < checkout:
                print(f"错误：客房 {room_no} 在 {args.checkin}~{args.checkout} 期间已被预订")
                sys.exit(1)
    booking_id = data["next_id"]
    data["next_id"] += 1
    data["bookings"].append({
        "id": booking_id,
        "room": room_no,
        "guest": args.guest,
        "phone": args.phone,
        "checkin": args.checkin,
        "checkout": args.checkout,
        "status": "booked",
    })
    save_data(data)
    nights = (checkout - checkin).days
    print(f"预订成功！预订号：{booking_id}，{args.guest}，客房 {room_no}，{nights}晚")


def cmd_list_available(args):
    data = load_data()
    target = date.fromisoformat(args.date)
    available = []
    for room_no, room in data["rooms"].items():
        occupied = False
        for b in data["bookings"]:
            if b["room"] == room_no and b["status"] == "booked":
                b_checkin = date.fromisoformat(b["checkin"])
                b_checkout = date.fromisoformat(b["checkout"])
                if b_checkin <= target < b_checkout:
                    occupied = True
                    break
        if not occupied:
            available.append((room_no, room))
    if not available:
        print(f"{args.date} 没有空房")
    else:
        print(f"{args.date} 空房列表：")
        for room_no, room in sorted(available, key=lambda x: int(x[0])):
            price_yuan = room["price"] / 100
            print(f"  客房 {room_no} | {room['type']} | {price_yuan:.0f}元/晚")


def cmd_checkout(args):
    data = load_data()
    booking = None
    for b in data["bookings"]:
        if b["id"] == args.id:
            booking = b
            break
    if booking is None:
        print(f"错误：预订号 {args.id} 不存在")
        sys.exit(1)
    if booking["status"] == "checked_out":
        print(f"错误：预订号 {args.id} 已退房")
        sys.exit(1)
    checkin = date.fromisoformat(booking["checkin"])
    checkout = date.fromisoformat(booking["checkout"])
    if checkin >= checkout:
        print(f"错误：预订日期异常，入住 {booking['checkin']} 不早于退房 {booking['checkout']}")
        sys.exit(1)
    booking["status"] = "checked_out"
    save_data(data)
    nights = (checkout - checkin).days
    room = data["rooms"][booking["room"]]
    total_cents = nights * room["price"]
    total_yuan = total_cents / 100
    print("===== 费用小结 =====")
    print(f"预订号：{booking['id']}")
    print(f"客人：{booking['guest']}（{booking['phone']}）")
    print(f"客房：{booking['room']}（{room['type']}）")
    print(f"入住：{booking['checkin']}")
    print(f"退房：{booking['checkout']}")
    print(f"天数：{nights}晚")
    print(f"房价：{room['price'] / 100:.0f}元/晚")
    print(f"费用：{nights}晚 × {room['price'] / 100:.0f}元 = {total_yuan:.0f}元")


def cmd_income(args):
    data = load_data()
    year, month = args.month.split("-")
    year = int(year)
    month = int(month)
    total_cents = 0
    count = 0
    print(f"===== {args.month} 收入明细 =====")
    for b in data["bookings"]:
        if b["status"] != "checked_out":
            continue
        b_checkout = date.fromisoformat(b["checkout"])
        if b_checkout.year == year and b_checkout.month == month:
            room = data["rooms"][b["room"]]
            checkin = date.fromisoformat(b["checkin"])
            if checkin >= b_checkout:
                continue
            nights = (b_checkout - checkin).days
            amount = nights * room["price"]
            total_cents += amount
            count += 1
            print(f"  预订{b['id']} | {b['guest']} | 客房{b['room']} | {nights}晚 | {amount / 100:.0f}元")
    total_yuan = total_cents / 100
    print("--------------------")
    print(f"合计：{count}笔，共 {total_yuan:.0f}元")


def main():
    parser = argparse.ArgumentParser(description="农家乐客房预订管理")
    subparsers = parser.add_subparsers(dest="command")

    p_add = subparsers.add_parser("add-room", help="添加客房")
    p_add.add_argument("room", help="房号")
    p_add.add_argument("--type", required=True, help="房型")
    p_add.add_argument("--price", type=int, required=True, help="价格（元）")
    p_add.set_defaults(func=cmd_add_room)

    p_book = subparsers.add_parser("book", help="预订客房")
    p_book.add_argument("room", help="房号")
    p_book.add_argument("--guest", required=True, help="客人姓名")
    p_book.add_argument("--phone", required=True, help="联系电话")
    p_book.add_argument("--checkin", required=True, help="入住日期 YYYY-MM-DD")
    p_book.add_argument("--checkout", required=True, help="退房日期 YYYY-MM-DD")
    p_book.set_defaults(func=cmd_book)

    p_avail = subparsers.add_parser("list-available", help="查看空房")
    p_avail.add_argument("--date", required=True, help="日期 YYYY-MM-DD")
    p_avail.set_defaults(func=cmd_list_available)

    p_co = subparsers.add_parser("checkout", help="办理退房")
    p_co.add_argument("id", type=int, help="预订号")
    p_co.set_defaults(func=cmd_checkout)

    p_income = subparsers.add_parser("income", help="查看月收入")
    p_income.add_argument("--month", required=True, help="月份 YYYY-MM")
    p_income.set_defaults(func=cmd_income)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
