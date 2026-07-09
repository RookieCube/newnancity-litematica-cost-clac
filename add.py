import json
import os
import re

BUY_FILE = "buy.json"
SELL_FILE = "sell.json"
LISTS = {"1": ("buy.json", "买入"), "2": ("sell.json", "卖出")}

def load_items(filepath):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def save_items(filepath, items):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def parse_price(s):
    s = s.strip()
    if not re.match(r'^\d+(\.\d{1,2})?$', s):
        return None
    return round(float(s), 2)

def fmt_price(p):
    if p == int(p):
        return str(int(p))
    return f"{p:.2f}"

def cjk_len(s):
    count = 0
    for ch in s:
        if '\u4e00' <= ch <= '\u9fff' or '\u3000' <= ch <= '\u303f' or '\uff00' <= ch <= '\uffef':
            count += 2
        else:
            count += 1
    return count

def cjk_ljust(s, width):
    pad = width - cjk_len(s)
    return s + ' ' * max(pad, 0)

def list_items(items, title):
    if not items:
        print(f"  {title}: (空)")
        return
    has_box = any("box_price" in it for it in items)
    has_pri = any("priority" in it for it in items)
    print(f"  {title}:")
    if has_pri:
        h = f"    {'#':>4}  名称{'':>28} 价格   盒价   优先级"
        print(h)
        print("    " + "-" * 58)
        for i, item in enumerate(items, 1):
            name_pad = cjk_ljust(item['name'], 30)
            bp = fmt_price(item.get("box_price", "")) if has_box else ""
            pri = item.get("priority", "")
            pri_s = str(pri) if pri != "" else ""
            print(f"    {i:>4}  {name_pad}  {fmt_price(item['price']):>6}  {bp:>6}  {pri_s:>4}")
    elif has_box:
        print(f"    {'#':>4}  名称{'':>28} 价格   盒价")
        print("    " + "-" * 50)
        for i, item in enumerate(items, 1):
            name_pad = cjk_ljust(item['name'], 30)
            bp = fmt_price(item["box_price"])
            print(f"    {i:>4}  {name_pad}  {fmt_price(item['price']):>6}  {bp:>6}")
    else:
        print(f"    {'#':>4}  名称{'':>28} 价格")
        print("    " + "-" * 44)
        for i, item in enumerate(items, 1):
            name_pad = cjk_ljust(item['name'], 30)
            print(f"    {i:>4}  {name_pad}  {fmt_price(item['price']):>6}")

def manage_list(filepath, label):
    items = load_items(filepath)
    while True:
        print(f"\n── {label} ──")
        list_items(items, label)
        print(f"\n  1. 新增物品")
        print(f"  2. 删除物品")
        print(f"  b. 返回上级菜单")
        choice = input("  请选择: ").strip()
        if choice == "1":
            print("  连续新增模式（名称留空回车退出）")
            while True:
                name = input("  物品名称: ").strip()
                if not name:
                    break
                price_str = input("  价格: ").strip()
                price = parse_price(price_str)
                if price is None or price <= 0:
                    print("  价格请输入正数（最多两位小数），取消此项")
                    continue
                box_str = input("  盒价(跳过=无): ").strip()
                pri_str = input("  优先级(0-99, 默认0=优先卖): ").strip()
                item = {"name": name, "price": price}
                box_p = parse_price(box_str)
                if box_p is not None and box_p > 0:
                    item["box_price"] = box_p
                if pri_str.isdigit():
                    item["priority"] = int(pri_str)
                items.append(item)
                save_items(filepath, items)
                print(f"  已添加: {name} - {fmt_price(price)} N")
        elif choice == "2":
            idx_str = input("  输入要删除的编号: ").strip()
            if not idx_str.isdigit():
                print("  请输入有效编号！")
                continue
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(items):
                print("  编号超出范围！")
                continue
            removed = items.pop(idx)
            save_items(filepath, items)
            print(f"  已删除: {removed['name']}")
        elif choice == "b":
            save_items(filepath, items)
            return
        else:
            print("  无效选择。")

def main():
    while True:
        print("\n╔══════════════════════╗")
        print("║   物品管理工具       ║")
        print("╠══════════════════════╣")
        print("║  1. 管理买入物品     ║")
        print("║  2. 管理卖出物品     ║")
        print("║  3. 查看所有物品     ║")
        print("║  q. 退出             ║")
        print("╚══════════════════════╝")
        choice = input("请选择: ").strip()
        if choice == "1":
            manage_list(BUY_FILE, "买入物品 (服务器卖给你)")
        elif choice == "2":
            manage_list(SELL_FILE, "卖出物品 (你卖给服务器)")
        elif choice == "3":
            buy = load_items(BUY_FILE)
            sell = load_items(SELL_FILE)
            print("\n── 当前所有物品 ──")
            list_items(buy, "买入")
            print()
            list_items(sell, "卖出")
        elif choice == "q":
            print("再见！")
            break
        else:
            print("无效选择。")

if __name__ == "__main__":
    main()
