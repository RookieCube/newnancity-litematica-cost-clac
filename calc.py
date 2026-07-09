import json
import os
import re
import sys
import numpy as np
from tqdm import tqdm

BUY_FILE = "buy.json"
SELL_FILE = "sell.json"
TARGET = 9178
SCALE = 100


def load_items(filepath):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def to_cents(price):
    return int(round(price * SCALE))


def fmt_price(p):
    if p % SCALE == 0:
        return str(p // SCALE)
    return f"{p / SCALE:.2f}"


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


def fmt_result(cnt, items, label, extra=None):
    if not cnt and not extra:
        return "", 0
    lines = [f"  {label}:", f"    {'数量':>4}  名称{'':>24}  单价    小计", "    " + "-" * 48]
    total = 0
    if cnt:
        for idx in sorted(cnt.keys()):
            q = cnt[idx]
            cp = items[idx]["_cp"]
            p_disp = fmt_price(cp)
            t = q * cp
            total += t
            name_pad = cjk_ljust(items[idx]['name'], 26)
            lines.append(f"    {q:>4}  {name_pad} {p_disp:>6}  {fmt_price(t):>6}")
    if extra:
        e_name, e_val = extra
        total += e_val
        name_pad = cjk_ljust(e_name, 26)
        lines.append(f"    {'':>4}  {name_pad} {'':>6}  {fmt_price(e_val):>6}")
    lines.append("    " + "-" * 48)
    lines.append(f"    {'':>4}  合计{'':>24}  {fmt_price(total):>6}")
    return "\n".join(lines), total


def compute_dp_unbounded(prices, limit, desc="遍历"):
    dp = [None] * (limit + 1)
    dp[0] = (0, -1)
    for i, p in enumerate(tqdm(prices, desc=desc, leave=False)):
        for s in range(p, limit + 1):
            if dp[s - p] is not None and dp[s] is None:
                dp[s] = (i, s - p)
    return dp


def compute_dp_bounded(prices, max_each, limit, desc="遍历"):
    groups = []
    for orig_i, p in enumerate(prices):
        if p > limit:
            continue
        k = max_each
        m = 1
        while k > 0:
            take = min(m, k)
            groups.append((orig_i, take, take * p))
            k -= take
            m <<= 1

    n = limit + 1
    ok = np.zeros(n, dtype=bool)
    ok[0] = True
    prev = np.full(n, -1, dtype=np.int32)
    which = np.full(n, -1, dtype=np.int32)

    for g_idx, (_, _, gp) in enumerate(tqdm(groups, desc=desc, leave=False)):
        if gp > limit:
            continue
        old = ok.copy()
        src = old[:n - gp]
        dst = ok[gp:n]
        new = src & ~dst
        if not new.any():
            continue
        dst[:] = dst | src
        idxs = np.where(new)[0] + gp
        prev[idxs] = idxs - gp
        which[idxs] = g_idx

    return ok, prev, which, groups


def find_best(dp, target):
    for s in range(min(target, len(dp) - 1), -1, -1):
        if dp[s] is not None:
            return s
    return None


def find_best_bounded(ok, target):
    for s in range(min(target, len(ok) - 1), -1, -1):
        if ok[s]:
            return s
    return None


def reconstruct_unbounded(dp, target):
    if target < 0 or target >= len(dp) or dp[target] is None:
        return None
    cnt = {}
    s = target
    while s > 0:
        idx, prev_s = dp[s]
        cnt[idx] = cnt.get(idx, 0) + 1
        s = prev_s
    return cnt


def reconstruct_bounded(ok, prev, which, target, groups):
    if target < 0 or target >= len(ok) or not ok[target]:
        return None
    raw = {}
    s = target
    while s > 0:
        g_idx = which[s]
        if g_idx < 0:
            break
        raw[g_idx] = raw.get(g_idx, 0) + 1
        s = prev[s]
    cnt = {}
    for g_idx, times in raw.items():
        orig_i, take, _ = groups[g_idx]
        cnt[orig_i] = cnt.get(orig_i, 0) + times * take
    return cnt


def parse_number(s):
    s = s.strip()
    if not re.match(r'^\d+(\.\d{1,2})?$', s):
        return None
    return round(float(s), 2)


def main():
    target = TARGET
    max_each = 0
    seed = 0
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a.startswith("--limit="):
            try:
                max_each = int(a.split("=", 1)[1])
            except ValueError:
                pass
        elif a == "--limit" or a == "-l":
            if i + 1 < len(args):
                try:
                    max_each = int(args[i + 1])
                    i += 1
                except ValueError:
                    pass
        elif a.startswith("-l") and len(a) > 2:
            try:
                max_each = int(a[2:])
            except ValueError:
                pass
        elif a.startswith("--seed="):
            try:
                seed = int(a.split("=", 1)[1])
            except ValueError:
                pass
        elif a == "--seed" or a == "-s":
            if i + 1 < len(args):
                try:
                    seed = int(args[i + 1])
                    i += 1
                except ValueError:
                    pass
        elif a.isdigit() or re.match(r'^\d+$', a):
            target = int(a)
        elif re.match(r'^\d+\.\d{1,2}$', a):
            target = parse_number(a)
        i += 1

    buy_items = load_items(BUY_FILE)
    sell_items = load_items(SELL_FILE)

    print(f"目标: {target} N")
    print(f"买入物品: {len(buy_items)} 种")
    print(f"卖出物品: {len(sell_items)} 种")
    if max_each > 0:
        print(f"单品上限: {max_each} 个/次")
    if seed:
        print(f"随机种子: {seed}")
    print()

    bal_str = input("输入你当前的牛币余额: ").strip()
    balance = parse_number(bal_str)
    if balance is None:
        print("请输入有效数字（最多两位小数）！")
        return

    target_cents = to_cents(target)
    bal_cents = to_cents(balance)
    diff_cents = target_cents - bal_cents
    diff = round(target - balance, 2)

    print(f"\n当前: {fmt_price(bal_cents)} N → 目标: {target} N, 差值: {diff:+} N\n")

    if diff_cents == 0:
        print(f"余额已经是 {target} N，无需操作。")
        return

    for it in buy_items:
        it["_cp"] = to_cents(it["price"])
    for it in sell_items:
        it["_cp"] = to_cents(it["price"])

    # 同价物品去重，加速无限制DP（仅买入列表，573→46种价格）
    def dedupe(items):
        seen = {}
        for it in items:
            cp = it["_cp"]
            if cp not in seen:
                seen[cp] = it
        return list(seen.values())

    buy_items_deduped = dedupe(buy_items)
    buy_prices_deduped = [it["_cp"] for it in buy_items_deduped]
    buy_prices_full = [it["_cp"] for it in buy_items]
    sell_prices = [it["_cp"] for it in sell_items]

    if seed:
        import random
        rng = random.Random(seed)
        rng.shuffle(buy_items_deduped)
        buy_prices_deduped = [it["_cp"] for it in buy_items_deduped]
        rng.shuffle(buy_items)
        buy_prices_full = [it["_cp"] for it in buy_items]

    # 卖出按优先级分组，同优先级内随机打乱
    if seed:
        sell_by_pri = {}
        for it in sell_items:
            pri = it.get("priority", 0)
            sell_by_pri.setdefault(pri, []).append(it)
        sell_items = []
        for pri in sorted(sell_by_pri.keys()):
            group = sell_by_pri[pri]
            rng.shuffle(group)
            sell_items.extend(group)
        sell_prices = [it["_cp"] for it in sell_items]

    # ── 需要赚钱：卖 > 买 ──
    if diff_cents > 0 and sell_prices:
        if not seed:
            sell_items.sort(key=lambda x: (x.get("priority", 0), x["_cp"]))
        sell_prices = [it["_cp"] for it in sell_items]

        need = diff_cents
        print("正在计算最佳方案...")
        if max_each > 0:
            ok, prev, which, groups = compute_dp_bounded(sell_prices, max_each, need + max(sell_prices))
            found = find_best_bounded(ok, need)
            cnt = reconstruct_bounded(ok, prev, which, found, groups)
            sell_use = sell_items
        else:
            dp = compute_dp_unbounded(sell_prices, need + max(sell_prices))
            found = find_best(dp, need)
            cnt = reconstruct_unbounded(dp, found)
            sell_use = sell_items

        if found < need:
            print("尝试组合方案（卖多买少）...")
            limit_c = need + max(buy_prices_full) * 2
            limit_c = min(limit_c, need + 2000000)

            if max_each > 0:
                ok_s, pr_s, wh_s, gr_s = ok, prev, which, groups  # sell already computed
                ok_b, pr_b, wh_b, gr_b = compute_dp_bounded(buy_prices_full, max_each, limit_c, "买入列表")
                sell_ok, buy_ok = ok_s, ok_b
            else:
                dp_s = compute_dp_unbounded(sell_prices, limit_c, "卖出列表")
                dp_b = compute_dp_unbounded(buy_prices_deduped, limit_c, "买入列表")

            found_c = False
            limit_l = limit_c + 1
            for s in range(need, limit_l):
                ok_sell = (max_each > 0 and s < len(sell_ok) and sell_ok[s]) or (max_each == 0 and s < len(dp_s) and dp_s[s] is not None)
                if not ok_sell:
                    continue
                b = s - need
                ok_buy = (max_each > 0 and b < len(buy_ok) and buy_ok[b]) or (max_each == 0 and b < len(dp_b) and dp_b[b] is not None)
                if not ok_buy:
                    continue
                if max_each > 0:
                    sc = reconstruct_bounded(ok_s, pr_s, wh_s, s, gr_s)
                    bc = reconstruct_bounded(buy_ok, pr_b, wh_b, b, gr_b)
                else:
                    sc = reconstruct_unbounded(dp_s, s)
                    bc = reconstruct_unbounded(dp_b, b)
                parts = []
                if sc:
                    p, _ = fmt_result(sc, sell_items, "卖出以下物品")
                    parts.append(p)
                if bc:
                    p, _ = fmt_result(bc, buy_items_deduped if max_each == 0 else buy_items, "买入以下物品")
                    parts.append(p)
                print(f"需净赚 {fmt_price(need)} N，组合方案：\n\n" + "\n\n".join(parts))
                found_c = True
                break

            if found_c:
                return

        extra = ("自己的屁股", need - found) if need - found > 0 else None
        part, _ = fmt_result(cnt, sell_use, "卖出以下物品", extra)
        print(f"需净赚 {fmt_price(need)} N，方案：\n\n{part}")
        return

    # ── 需要花钱：买 > 卖 ──
    if diff_cents < 0 and buy_prices_full:
        need = -diff_cents
        print("正在计算最佳方案...")
        if max_each > 0:
            ok_b, prev, which, groups = compute_dp_bounded(buy_prices_full, max_each, need + max(buy_prices_full))
            found = find_best_bounded(ok_b, need)
            cnt = reconstruct_bounded(ok_b, prev, which, found, groups)
            buy_use = buy_items
        else:
            dp = compute_dp_unbounded(buy_prices_deduped, need + max(buy_prices_deduped))
            found = find_best(dp, need)
            cnt = reconstruct_unbounded(dp, found)
            buy_use = buy_items_deduped

        if found < need:
            print("尝试组合方案（买多卖少）...")
            limit_c = need + max(sell_prices) * 2
            limit_c = min(limit_c, need + 2000000)

            if max_each > 0:
                ok_b2, pr_b2, wh_b2, gr_b2 = ok_b if 'ok_b' in dir() else compute_dp_bounded(buy_prices_full, max_each, limit_c, "买入列表"), None, None, None
                ok_s2, pr_s2, wh_s2, gr_s2 = compute_dp_bounded(sell_prices, max_each, limit_c, "卖出列表")
                if ok_b2 is None:
                    ok_b2, pr_b2, wh_b2, gr_b2 = compute_dp_bounded(buy_prices_full, max_each, limit_c, "买入列表")
                sell_ok2, buy_ok2 = ok_s2, ok_b2
            else:
                dp_b2 = compute_dp_unbounded(buy_prices_deduped, limit_c, "买入列表")
                dp_s2 = compute_dp_unbounded(sell_prices, limit_c, "卖出列表")

            for s in range(need, limit_c + 1):
                ok_buy = (max_each > 0 and s < len(buy_ok2) and buy_ok2[s]) or (max_each == 0 and s < len(dp_b2) and dp_b2[s] is not None)
                if not ok_buy:
                    continue
                b = s - need
                ok_sell = (max_each > 0 and b < len(sell_ok2) and sell_ok2[b]) or (max_each == 0 and b < len(dp_s2) and dp_s2[b] is not None)
                if not ok_sell:
                    continue
                if max_each > 0:
                    bc2 = reconstruct_bounded(buy_ok2, pr_b2, wh_b2, s, gr_b2)
                    sc2 = reconstruct_bounded(sell_ok2, pr_s2, wh_s2, b, gr_s2)
                else:
                    bc2 = reconstruct_unbounded(dp_b2, s)
                    sc2 = reconstruct_unbounded(dp_s2, b)
                parts = []
                if bc2:
                    p, _ = fmt_result(bc2, buy_items_deduped if max_each == 0 else buy_items, "买入以下物品")
                    parts.append(p)
                if sc2:
                    p, _ = fmt_result(sc2, sell_items, "卖出以下物品")
                    parts.append(p)
                print(f"需净花 {fmt_price(need)} N，组合方案：\n\n" + "\n\n".join(parts))
                return

        extra = ("/pay NSrank", need - found) if need - found > 0 else None
        part, _ = fmt_result(cnt, buy_use, "买入以下物品", extra)
        print(f"需净花 {fmt_price(need)} N，方案：\n\n{part}")
        return

    print(f"无法凑出 {fmt_price(abs(diff_cents))} N 的差值，请用 add.py 添加更多物品。")


if __name__ == "__main__":
    main()
