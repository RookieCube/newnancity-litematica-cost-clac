"""
解析 .litematic 文件，统计材料 → 查 buy.json 算牛币，标记买不到的方块

用法:
  /tmp/litemavenv/bin/python3 litematic_cost.py 建筑.litematic
"""

import json
import os
import sys
from collections import defaultdict
from nbtlib import load

BUY_FILE = "buy.json"
BLOCK_CN_FILE = "block_id_to_cn.json"

COLORS = [
    "White ", "Light Gray ", "Gray ", "Black ", "Brown ", "Red ",
    "Orange ", "Yellow ", "Lime ", "Green ", "Cyan ", "Light Blue ",
    "Blue ", "Purple ", "Magenta ", "Pink ",
]


def load_buy():
    with open(BUY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_cn_map():
    path = os.path.join(os.path.dirname(__file__), BLOCK_CN_FILE)
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    cn = {}
    for ns_id, chn in raw.items():
        cn["minecraft:" + ns_id] = chn
    return cn


def strip_color(name):
    """去除英文名中的颜色前缀用于查询"""
    for c in COLORS:
        if name.startswith(c):
            return name[len(c):]
    return name


def build_name_to_price(buy_items):
    """建价格索引，返回 {name: {price, box_price}}"""
    mapping = {}
    for item in buy_items:
        name = item["name"]
        key = strip_color(name)
        entry = {"price": item["price"]}
        if "box_price" in item:
            entry["box_price"] = item["box_price"]
        mapping[key] = entry
    return mapping


def build_id_to_en(buy_items):
    """minecraft:id → 英文显示名"""
    mapping = {}
    for item in buy_items:
        name = item["name"]
        bid = name.lower().replace(" ", "_").replace("'", "").replace("-", "_")
        mapping[bid] = name
    return mapping


def block_id_to_en(bid, id_map):
    """minecraft:oak_planks → Oak Planks"""
    if ":" in bid:
        bid = bid.split(":", 1)[1]
    bid = bid.lower().replace(" ", "_")
    if bid in id_map:
        return id_map[bid]
    name = bid.replace("_", " ").title()
    name = name.replace("Tnt", "TNT").replace("Of", "of").replace("And", "and")
    return name


def parse_litematic(filepath):
    """解析 .litematic，返回 {minecraft:stone: 数量, ...}"""
    nbt = load(filepath)
    counts = defaultdict(int)

    regions = nbt.get("Regions", {})
    for region_name, region in regions.items():
        palette_raw = region.get("BlockStatePalette", [])
        palette = []
        for entry in palette_raw:
            palette.append(str(entry.get("Name", "minecraft:air")))

        size = region.get("Size", {})
        wx = int(size.get("x", 0))
        wy = int(size.get("y", 0))
        wz = int(size.get("z", 0))

        bs_raw = region.get("BlockStates", [])
        block_states = [int(v) for v in bs_raw]
        if not block_states:
            continue

        nbits = max(1, (len(palette) - 1).bit_length())
        total = wx * wy * wz

        for idx in range(total):
            start_bit = idx * nbits
            start_i = start_bit // 64
            end_i = ((idx + 1) * nbits - 1) // 64
            bit_off = start_bit % 64
            mask = (1 << nbits) - 1

            if start_i >= len(block_states):
                continue

            if start_i == end_i:
                val = (block_states[start_i] >> bit_off) & mask
            else:
                low = block_states[start_i] >> bit_off
                remain = 64 - bit_off
                shift = nbits - remain
                high = block_states[end_i] & ((1 << shift) - 1) if end_i < len(block_states) else 0
                val = low | (high << remain)

            if val > 0 and val < len(palette):
                name = palette[val]
                if name != "minecraft:air":
                    counts[name] += 1

    return dict(counts)


def main():
    if len(sys.argv) < 2:
        print("用法: /tmp/litemavenv/bin/python3 litematic_cost.py <文件.litematic>")
        sys.exit(1)

    filepath = sys.argv[1]
    if not os.path.exists(filepath):
        print(f"文件不存在: {filepath}")
        sys.exit(1)

    print(f"正在解析 {os.path.basename(filepath)} ...")
    materials = parse_litematic(filepath)

    if not materials:
        print("未找到任何方块数据")
        return

    total_blocks = sum(materials.values())
    print(f"共 {total_blocks} 个方块，{len(materials)} 种材料\n")

    buy = load_buy()
    name_to_price = build_name_to_price(buy)
    id_map = build_id_to_en(buy)
    cn_map = load_cn_map()

    BOX_QTY = 1728
    can_buy = {}
    cannot_buy = {}
    total_cost = 0.0

    for block_id, count in sorted(materials.items(), key=lambda x: -x[1]):
        en_name = block_id_to_en(block_id, id_map)
        cn_name = cn_map.get(block_id, en_name)
        if cn_name == en_name and ":" in block_id:
            cn_name = cn_map.get(block_id.split(":")[1], en_name)

        info = name_to_price.get(en_name)
        if info is None:
            key = strip_color(en_name)
            info = name_to_price.get(key)
        if info is not None:
            unit = info["price"]
            box = info.get("box_price")
            boxes = (count // BOX_QTY) if box else 0
            remaining = count % BOX_QTY if box else count
            cost = round(boxes * (box or 0) + remaining * unit, 2)
            total_cost += cost
            generic = strip_color(en_name)
            if generic not in can_buy:
                can_buy[generic] = {"cn": cn_name, "count": 0, "price": unit,
                                    "cost": 0.0, "box": box, "boxes": 0, "loose": 0}
            can_buy[generic]["count"] += count
            can_buy[generic]["boxes"] += boxes
            can_buy[generic]["loose"] += remaining
            can_buy[generic]["cost"] = round(can_buy[generic]["cost"] + cost, 2)
        else:
            cannot_buy[block_id] = {"cn": cn_name, "en": en_name, "count": count}

    print("=" * 72)
    print("可购买材料")
    print("=" * 72)
    has_box_any = any(v["boxes"] > 0 for v in can_buy.values())
    if has_box_any:
        print(f"{'材料':<20} {'总数':>6} {'盒数':>6} {'散装':>6} {'单价':>7} {'小计':>10}")
        print("-" * 72)
        for generic, info in sorted(can_buy.items(), key=lambda x: -x[1]["cost"]):
            b = f"{info['boxes']}盒" if info["boxes"] else ""
            print(f"{info['cn']:<20} {info['count']:>6} {info['boxes']:>6} {info['loose']:>6} {info['price']:>7.2f} {info['cost']:>10.2f}")
    else:
        has_box_data = any(v.get("box") for v in can_buy.values())
        if has_box_data:
            print(f"{'材料':<22} {'数量':>6} {'单价':>7} {'盒价':>9} {'小计':>10}")
            print("-" * 72)
            for generic, info in sorted(can_buy.items(), key=lambda x: -x[1]["cost"]):
                bp = f"{info['box']:.2f}" if info.get("box") else ""
                print(f"{info['cn']:<22} {info['count']:>6} {info['price']:>7.2f} {bp:>9} {info['cost']:>10.2f}")
        else:
            print(f"{'材料':<24} {'数量':>6} {'单价':>8} {'小计':>10}")
            print("-" * 72)
            for generic, info in sorted(can_buy.items(), key=lambda x: -x[1]["cost"]):
                print(f"{info['cn']:<24} {info['count']:>6} {info['price']:>8.2f} {info['cost']:>10.2f}")
    print("-" * 72)
    print(f"{'合计':<24} {'':<20} {'':>6} {'':>8} {total_cost:>10.2f}")

    if cannot_buy:
        print(f"\n{'=' * 72}")
        print("无法购买的材料（需手动采集）")
        print("=" * 72)
        print(f"{'中文名称':<24} {'方块ID':<36} {'数量':>6}")
        print("-" * 72)
        for block_id, info in sorted(cannot_buy.items(), key=lambda x: -x[1]["count"]):
            bid = block_id.split(":", 1)[1] if ":" in block_id else block_id
            print(f"{info['cn']:<24} {bid:<36} {info['count']:>6}")

    total_unbuyable = sum(info["count"] for info in cannot_buy.values())
    if total_unbuyable:
        print(f"\n⚠ 共 {len(cannot_buy)} 种材料 ({total_unbuyable} 个方块) 无法从商店购买")


if __name__ == "__main__":
    main()
