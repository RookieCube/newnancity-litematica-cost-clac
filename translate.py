"""
从 Minecraft Wiki 译名标准化页面提取中→英映射，批量翻译 buy.json / sell.json

用法:
  python3 translate.py < 译名页面.txt
"""

import json
import re
import sys
import os

BUY_FILE = "buy.json"
SELL_FILE = "sell.json"

def is_cjk(ch):
    return '\u4e00' <= ch <= '\u9fff' or '\u3000' <= ch <= '\u303f'

def build_mapping(text):
    mapping = {}
    data = re.sub(r'图标英文名称中文名称', '', text)

    i = 0
    while i < len(data):
        if not (data[i].isascii() and data[i].isalpha()):
            i += 1
            continue
        eng_start = i
        while i < len(data) and not ('\u4e00' <= data[i] <= '\u9fff'):
            i += 1
        eng = data[eng_start:i].strip()
        if not eng or len(eng) < 2:
            continue
        chn_start = i
        while i < len(data):
            ch = data[i]
            if ch.isascii() and ch.isupper() and i > chn_start:
                if i + 1 < len(data) and data[i+1].isascii() and data[i+1].islower():
                    break
            i += 1
        chn = data[chn_start:i].strip()
        if eng and chn and '\u4e00' <= chn[0] <= '\u9fff':
            mapping[chn] = eng

    # Color variants mapping (CSV uses 浅=淡, generate alt→std mappings)
    # Wiki has std (淡灰), CSV has alt (浅灰) → generate alt entries
    color_alts = {
        "浅灰色": "淡灰色", "浅灰": "淡灰",
    }
    extra = {}
    for chn, eng in list(mapping.items()):
        for c_alt, c_std in color_alts.items():
            if chn.startswith(c_std):
                alt_chn = c_alt + chn[len(c_std):]
                if alt_chn not in mapping:
                    extra[alt_chn] = eng
    mapping.update(extra)

    # Manual overrides for items not in the wiki table
    overrides = {
        "自己的头颅": "Player Head",
        "自定义头颅": "Custom Player Head",
        "幻翼膜": "Phantom Membrane",
        "追溯指针": "Recovery Compass",
        "海洋之心": "Heart of the Sea",
        "远古残骸": "Ancient Debris",
        "书": "Book",
        "书与笔": "Book and Quill",
        "鳞甲": "Scute",
        "铁栅栏": "Iron Bars",
        "深板岩原石": "Cobbled Deepslate",
        "深板岩原石台阶": "Cobbled Deepslate Slab",
        "深板岩原石楼梯": "Cobbled Deepslate Stairs",
        "深板岩原石墙": "Cobbled Deepslate Wall",
        "去皮云山原木": "Stripped Spruce Log",
        "去皮从林木": "Stripped Jungle Wood",
        "诡异木木板": "Warped Planks",
        "绯红木木板": "Crimson Planks",
        "木制悬挂式告示牌": "Hanging Sign",
        "木制栅栏": "Fence",
        "木制楼梯": "Stairs",
        "竹制品": "Bamboo Items",
        "木制门": "Door",
        "木制栅栏门": "Fence Gate",
        "木板": "Planks",
        "树叶": "Leaves",
        "三大废石": "Misc Stone",
        "苔石": "Mossy Cobblestone",
        "黑石": "Blackstone",
        "深板岩制品": "Deepslate",
        "铜制品": "Copper",
        "光明方块": "Light",
        "附魔类": "Enchanting",
        "地毯": "Carpet",
        "潜影盒": "Shulker Box",
        "床": "Bed",
        "冰": "Ice",
        "矿产": "Ores",
        "铁制品": "Iron",
        "下界方块": "Nether",
        "末地方块": "End",
        "石英": "Quartz",
        "音乐唱片": "Music Disc",
        "药水类": "Potions",
        "染料": "Dye",
        "混凝土": "Concrete",
        "玻璃": "Glass",
        "带釉陶瓦": "Glazed Terracotta",
        "陶瓦": "Terracotta",
        "混凝土粉末": "Concrete Powder",
        "玻璃板": "Glass Pane",
        "羊毛": "Wool",
        "旗帜": "Banner",
        "蜡烛": "Candle",
        "木制台阶": "Wooden Slab",
        "木制压力板": "Wooden Pressure Plate",
        "木制活板门": "Wooden Trapdoor",
        "木制告示牌": "Wooden Sign",
        "木制悬挂式告示牌": "Hanging Sign",
        "其它自然方块": "Natural Blocks",
        "珊瑚块": "Coral Block",
        "失活的管珊瑚块": "Dead Tube Coral Block",
        "失活的脑纹珊瑚块": "Dead Brain Coral Block",
        "失活的气泡珊瑚块": "Dead Bubble Coral Block",
        "失活的火珊瑚块": "Dead Fire Coral Block",
        "失活的鹿角珊瑚块": "Dead Horn Coral Block",
        "红砖块": "Bricks",
        "红砖台阶": "Brick Slab",
        "红砖楼梯": "Brick Stairs",
        "红砖墙": "Brick Wall",
        "石制品": "Stone",
        "石头": "Stone",
        "原石": "Cobblestone",
        "平滑石头": "Smooth Stone",
        "泥砖": "Mud Bricks",
        "泥胚": "Packed Mud",
        "砂岩": "Sandstone",
        "海晶石": "Prismarine",
        "海晶石砖": "Prismarine Bricks",
        "暗海晶石": "Dark Prismarine",
        "玄武岩": "Basalt",
        "磨制玄武岩": "Polished Basalt",
        "平滑玄武岩": "Smooth Basalt",
        "海绵": "Sponge",
        "被虫蚀的石砖": "Infested Stone Bricks",
        "凝灰岩": "Tuff",
        "滴水石块": "Dripstone Block",
        "方解石": "Calcite",
        "紫水晶块": "Block of Amethyst",
        "下界岩": "Netherrack",
        "岩浆块": "Magma Block",
        "绯红菌岩": "Crimson Nylium",
        "诡异菌岩": "Warped Nylium",
        "黑曜石": "Obsidian",
        "哭泣的黑曜石": "Crying Obsidian",
        "灵魂土": "Soul Soil",
        "灵魂沙": "Soul Sand",
        "下界砖块": "Nether Bricks",
        "红色下界砖块": "Red Nether Bricks",
        "下界砖栅栏": "Nether Brick Fence",
        "末地石": "End Stone",
        "紫珀柱": "Purpur Pillar",
        "紫珀块": "Purpur Block",
        "石英块": "Block of Quartz",
        "平滑石英块": "Smooth Quartz Block",
        "石英砖": "Quartz Bricks",
        "石英柱": "Quartz Pillar",
        "雕纹石英块": "Chiseled Quartz Block",
        "末地石砖": "End Stone Bricks",
        "干海带块": "Dried Kelp Block",
        "煤矿石": "Coal Ore",
        "铁矿石": "Iron Ore",
        "金矿石": "Gold Ore",
        "铜矿石": "Copper Ore",
        "红石矿石": "Redstone Ore",
        "青金石矿石": "Lapis Lazuli Ore",
        "钻石矿石": "Diamond Ore",
        "绿宝石矿石": "Emerald Ore",
        "下界金矿石": "Nether Gold Ore",
        "下界石英矿石": "Nether Quartz Ore",
        "深层煤矿石": "Deepslate Coal Ore",
        "深层铁矿石": "Deepslate Iron Ore",
        "深层铜矿石": "Deepslate Copper Ore",
        "深层金矿石": "Deepslate Gold Ore",
        "深层红石矿石": "Deepslate Redstone Ore",
        "深层青金石矿石": "Deepslate Lapis Lazuli Ore",
        "深层钻石矿石": "Deepslate Diamond Ore",
        "深层绿宝石矿石": "Deepslate Emerald Ore",
        "镶金黑石": "Gilded Blackstone",
        "煤炭块": "Block of Coal",
        "铁块": "Block of Iron",
        "金块": "Block of Gold",
        "绿宝石块": "Block of Emerald",
        "青金石块": "Block of Lapis Lazuli",
        "红石块": "Block of Redstone",
        "钻石块": "Block of Diamond",
        "下界合金块": "Block of Netherite",
        "铁栏杆": "Iron Bars",
        "铁活板门": "Iron Trapdoor",
        "铁门": "Iron Door",
        "铁链": "Iron Chain",
        "轻质测重压力板": "Light Weighted Pressure Plate",
        "重质测重压力板": "Heavy Weighted Pressure Plate",
        "铁砧": "Anvil",
        "幸运药水": "Luck Potion",
        "白色蜡烛": "White Candle",
        "灰色蜡烛": "Gray Candle",
        "黑色蜡烛": "Black Candle",
        "棕色蜡烛": "Brown Candle",
        "红色蜡烛": "Red Candle",
        "橙色蜡烛": "Orange Candle",
        "黄色蜡烛": "Yellow Candle",
        "黄绿色蜡烛": "Lime Candle",
        "绿色蜡烛": "Green Candle",
        "青色蜡烛": "Cyan Candle",
        "淡蓝色蜡烛": "Light Blue Candle",
        "蓝色蜡烛": "Blue Candle",
        "紫色蜡烛": "Purple Candle",
        "品红色蜡烛": "Magenta Candle",
        "粉红色蜡烛": "Pink Candle",
        "浅灰色蜡烛": "Light Gray Candle",
        "烈焰粉": "Blaze Powder",
        "金胡萝卜": "Golden Carrot",
        "玻璃瓶": "Glass Bottle",
        "地狱疣": "Nether Wart",
        "荧石粉": "Glowstone Dust",
        "红石粉": "Redstone",
        "发酵蛛眼": "Fermented Spider Eye",
        "火药": "Gunpowder",
        "龙息": "Dragon's Breath",
        "岩浆膏": "Magma Cream",
        "闪烁的西瓜片": "Glistering Melon Slice",
        "兔子腿": "Rabbit's Foot",
        "糖": "Sugar",
        "蜘蛛眼": "Spider Eye",
        "恶魂之泪": "Ghast Tear",
        "河豚": "Pufferfish",
        "雪": "Snow",
        "雪块": "Snow Block",
        "蜜脾块": "Honeycomb Block",
        "蜜脾": "Honeycomb",
        "蜂箱": "Beehive",
        "蜂巢": "Bee Nest",
        "蜂蜜块": "Honey Block",
        "干草块": "Hay Bale",
        "菌光体": "Shroomlight",
        "南瓜灯": "Jack o'Lantern",
        "海晶灯": "Sea Lantern",
        "萤石": "Glowstone",
        "末地烛": "End Rod",
        "灯笼": "Lantern",
        "灵魂灯笼": "Soul Lantern",
        "火把": "Torch",
        "灵魂火把": "Soul Torch",
        "营火": "Campfire",
        "灵魂营火": "Soul Campfire",
        "青色蛙明灯": "Verdant Froglight",
        "赭黄蛙明灯": "Ochre Froglight",
        "珠光蛙明灯": "Pearlescent Froglight",
        "青翠蛙明灯": "Verdant Froglight",
        "浮冰": "Packed Ice",
        "蓝冰": "Blue Ice",
        # 错字/自定义物品
        "橡木板": "Oak Planks",
        "深色橡木板": "Dark Oak Planks",
        "山羊角 歌颂": "Goat Horn (Sing)",
        "山羊角 沉思": "Goat Horn (Ponder)",
        "山羊角 寻觅": "Goat Horn (Seek)",
        "山羊角 感受": "Goat Horn (Feel)",
        "山羊角 仰慕": "Goat Horn (Admire)",
        "山羊角 憧憬": "Goat Horn (Yearn)",
        "山羊角 想象": "Goat Horn (Dream)",
        "迅捷之箭I（1min）": "Arrow of Swiftness I (1min)",
        "迅捷之箭II（11s）": "Arrow of Swiftness II (11s)",
        "力量之箭I（1min）": "Arrow of Strength I (1min)",
        "力量之箭II（11s）": "Arrow of Strength II (11s)",
        "跳跃之箭I（1min）": "Arrow of Leaping I (1min)",
        "水肺之箭（1min）": "Arrow of Water Breathing (1min)",
        "抗火之箭（1min）": "Arrow of Fire Resistance (1min)",
        "隐身之箭（1min）": "Arrow of Invisibility (1min)",
        "虚弱之箭（30s）": "Arrow of Weakness (30s)",
        "迟缓之箭（30s）": "Arrow of Slowness (30s)",
        "缓降之箭（30s）": "Arrow of Slow Falling (30s)",
        "音乐唱片 Stal": "Music Disc (Stal)",
        "音乐唱片 Mellohi": "Music Disc (Mellohi)",
        "音乐唱片 Mall": "Music Disc (Mall)",
        "音乐唱片 Far": "Music Disc (Far)",
        "音乐唱片 Chirp": "Music Disc (Chirp)",
        "音乐唱片 Cat": "Music Disc (Cat)",
        "音乐唱片 13": "Music Disc (13)",
        "音乐唱片 Strad": "Music Disc (Strad)",
        "音乐唱片 Wait": "Music Disc (Wait)",
        "音乐唱片 11": "Music Disc (11)",
        "音乐唱片 A.C. Relic": "Music Disc (Relic)",
        "音乐唱片 S. Å. 5": "Music Disc (5)",
        "音乐唱片 L.R. Otherside": "Music Disc (Otherside)",
        "音乐唱片 L.R. Pigstep": "Music Disc (Pigstep)",
        "凋零玫瑰": "Wither Rose",
        "TNT矿车": "TNT Minecart",
        "烟花2": "Firework Rocket",
        "粘液块": "Slime Block",
        "TNT": "TNT",
        "末影水晶": "End Crystal",
        "下届合金碎片": "Netherite Scrap",
        "下届合金头盔": "Netherite Helmet",
        "下届合金护腿": "Netherite Leggings",
        "下届合金靴子": "Netherite Boots",
        "锻造模版: 下届合金升级": "Netherite Upgrade Template",
        "金马凯": "Golden Horse Armor",
        "钻石马凯": "Diamond Horse Armor",
        "皮革马凯": "Leather Horse Armor",
        "皮革头盔": "Leather Helmet",
        "皮革护腿": "Leather Leggings",
        "僵尸头颅": "Zombie Head",
        "苦力怕头颅": "Creeper Head",
    }
    mapping.update(overrides)
    return mapping


def translate_file(filepath, mapping, label):
    if not os.path.exists(filepath):
        print(f"  跳过 {filepath}，文件不存在")
        return
    with open(filepath, "r", encoding="utf-8") as f:
        items = json.load(f)
    translated = 0
    skipped = {"Player Head", "Custom Player Head", "Phantom Membrane",
               "Recovery Compass", "Heart of the Sea", "Ancient Debris"}
    for item in items:
        name = item["name"]
        if name in skipped:
            continue
        if name in mapping:
            item["name"] = mapping[name]
            translated += 1
            continue
        found = False
        suffixes = [
            ("台阶", " Slab"), ("楼梯", " Stairs"), ("墙", " Wall"),
            ("按钮", " Button"), ("门", " Door"), ("栅栏", " Fence Gate"),
            ("栅栏", " Fence"), ("活板门", " Trapdoor"), ("压力板", " Pressure Plate"),
            ("告示牌", " Sign"), ("木板", " Planks"), ("原木", " Log"),
            ("树叶", " Leaves"), ("树苗", " Sapling"), ("展示架", " Shelf"),
            ("混凝土粉末", " Concrete Powder"), ("混凝土", " Concrete"),
            ("染色玻璃板", " Stained Glass Pane"), ("染色玻璃", " Stained Glass"),
            ("带釉陶瓦", " Glazed Terracotta"), ("陶瓦", " Terracotta"),
            ("潜影盒", " Shulker Box"), ("床", " Bed"),
            ("地毯", " Carpet"), ("蜡烛", " Candle"),
            ("旗帜", " Banner"), ("羊毛", " Wool"),
            ("玻璃板", " Glass Pane"),
        ]
        for suffix, suffix_en in sorted(suffixes, key=lambda x: -len(x[0])):
            if name.endswith(suffix) and len(name) > len(suffix):
                base = name[:-len(suffix)]
                if base in mapping:
                    item["name"] = mapping[base] + suffix_en
                    found = True
                    translated += 1
                    break
                # Try with "木" removed (e.g., "橡木"→"Oak", "橡木台阶"→base="橡")
                if base.endswith("木") and len(base) > 1:
                    base2 = base[:-1]
                    if base2 in mapping:
                        item["name"] = mapping[base2] + suffix_en
                        found = True
                        translated += 1
                        break
        if not found and name.startswith("去皮"):
            rest = name[2:]
            if rest in mapping:
                item["name"] = "Stripped " + mapping[rest]
                found = True
                translated += 1
        if not found and name.startswith("悬挂式"):
            rest = name[3:]
            if rest in mapping:
                item["name"] = "Hanging " + mapping[rest]
                found = True
                translated += 1
        if not found:
            print(f"  ⚠ 未找到翻译: {name}")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"  {label}: 翻译 {translated}/{len(items)} 项")


def main():
    text = sys.stdin.read()
    print("正在解析译名映射...")
    mapping = build_mapping(text)
    print(f"共 {len(mapping)} 条映射\n")

    print("正在翻译...")
    translate_file(BUY_FILE, mapping, "buy.json")
    translate_file(SELL_FILE, mapping, "sell.json")
    print("\n完成！")


if __name__ == "__main__":
    main()
