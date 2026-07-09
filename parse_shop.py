"""
解析 MC 服务器 shop CSV → 导入 buy.json（含单价+盒价）
"""

import sys
import json
import re
import os
import csv

BUY_FILE = "buy.json"


def load_buy():
    if not os.path.exists(BUY_FILE):
        return []
    with open(BUY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_buy(items):
    with open(BUY_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def parse_price(s):
    s = s.strip().replace(",", "").replace("，", "")
    if not s:
        return None
    m = re.match(r'^(\d+(?:\.\d{1,2})?)$', s)
    if m:
        return round(float(m.group(1)), 2)
    return None


def is_header_row(cells):
    return any(c.strip() in ("物品", "单价", "盒价") for c in cells)


def main():
    raw = sys.stdin.read()

    if "\t" in raw[:2000]:
        rows = [re.split(r'\t+', l.rstrip("\n")) for l in raw.splitlines()]
    else:
        rows = list(csv.reader(raw.splitlines()))

    items = load_buy()
    seen = {it["name"] for it in items}
    added = 0
    skipped = 0

    for cells in rows:
        if not cells or all(not c.strip() for c in cells):
            continue
        if is_header_row(cells):
            continue

        i = 0
        while i < len(cells) - 2:
            name = cells[i].strip()
            price_str = cells[i + 1].strip()
            box_str = cells[i + 2].strip() if i + 2 < len(cells) else ""
            if not name or name in ("物品", "单价", "盒价", ""):
                i += 3
                continue
            price = parse_price(price_str)
            if price is None or price <= 0:
                i += 3
                continue
            if name not in seen:
                item = {"name": name, "price": price}
                box = parse_price(box_str)
                if box is not None and box > 0:
                    item["box_price"] = box
                items.append(item)
                seen.add(name)
                added += 1
            else:
                skipped += 1
            i += 3

    save_buy(items)
    print(f"新增 {added} 项，跳过 {skipped} 重复项，共 {len(items)} 项")


if __name__ == "__main__":
    main()
