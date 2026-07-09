"""
从 Minecraft Wiki 方块ID页面 解析 命名空间ID → 中文名 映射

用法:
  /tmp/litemavenv/bin/python3 build_block_map.py < 页面数据.txt
"""

import json
import re
import sys

OUTPUT = "block_id_to_cn.json"


def is_cjk(ch):
    return '\u4e00' <= ch <= '\u9fff'


def main():
    text = sys.stdin.read()
    text = re.sub(r'\[新增：JE.*?\]', '', text)

    mapping = {}
    i = 0
    while i < len(text):
        if not is_cjk(text[i]):
            i += 1
            continue

        # Read Chinese name
        cn_start = i
        while i < len(text) and (is_cjk(text[i]) or text[i] in '（）、—· '):
            i += 1
        cn_name = text[cn_start:i].strip()

        # Skip non-alphanumeric to find namespace ID
        while i < len(text) and not (text[i].islower() or text[i].isdigit()):
            i += 1
            if i >= len(text):
                break

        # Read namespace ID
        id_start = i
        while i < len(text) and (text[i].islower() or text[i] == '_' or text[i].isdigit()):
            i += 1
        ns_id = text[id_start:i].strip()

        # Filter: must be a valid pair
        if ns_id and cn_name and len(ns_id) > 1 and len(cn_name) >= 1 and len(cn_name) <= 25:
            if ns_id[0].islower() and not cn_name.startswith('物品的'):
                if cn_name not in ('相同', '不同', '物品形式', '没有物品形式',
                                   '等同于空物品槽', 'ID相同', 'ID不同',
                                   '叠加型方块', '放置方式变种', '生长阶段变种'):
                    if ns_id not in mapping:  # keep first occurrence
                        mapping[ns_id] = cn_name

        # Skip to next entry by looking for "double newline + CJK" pattern
        found_next = False
        for j in range(i, len(text) - 2):
            if text[j] == '\n' and text[j+1] == '\n' and is_cjk(text[j+2]):
                i = j + 2
                found_next = True
                break
        if not found_next:
            break

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)

    print(f"共 {len(mapping)} 条映射，写入 {OUTPUT}")


if __name__ == "__main__":
    main()
