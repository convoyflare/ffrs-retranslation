"""Make the overlay for the optional "Story Only" variant of the FFRS retranslation.

Concept: what characters SAY follows our retranslation; everything the player READS in menus stays the stock official
English, and the story uses the official names so the two match.

  - Only story/dialogue tables are patched (story_category() below: story/character/side/summon events, Vision and
    Legend event text, scripted battle-event dialogue, battle cut-in quotes, town/field chatter and examine text,
    armament events, arena dialogue, camp conversations, bulletin-board articles, quest objectives, story/quest
    recaps, dialogue choices). ffrs_build_st_mod.py --variant story-only builds only these tables; every other table
    (names, descriptions, menus, tutorials, system and battle messages, chapter titles, speaker nameplates) is left
    stock and is not in the container.
  - Consistency: in each patched line, every name/term whose Japanese is in the line must use the official English
    form. Terms come from the stock name tables (characters, enemies, items, equipment, abilities, places, Visions;
    name-like entries only: katakana names, place names, item names of 3+ characters) and from CURATED (glossary
    terms that are not name-table entries). Our form is swapped for the official one where it appears (whole word,
    case-sensitive, longest first, plural -s kept, a/an fixed, curly apostrophes made straight to match our lines).
    Lines where that is not enough are hand-written in HAND_FIXES (only the name and the grammar around it change).
  - check: for every patched line, each Japanese term in the line whose official form differs from ours must have
    its official form in the line (case-insensitive, apostrophe-insensitive). Remaining cases must be listed in
    EXCEPTIONS with a reason. (Terms where ours already equals the official form need no change.)

Writes work\\ffrs\\loc\\variant_story_only\\overlay.json ({"ns|key": text}, changed story lines only) and
story_tables.json (the namespaces of the story tables; the build patches exactly these). Stats (counts only) go to
overlay_stats.json; mismatch details (game text, private) to check_private.txt.
Usage: python ffrs_story_only_overlay.py
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402

ROOT = Path(__file__).parent.parent
WORK = ROOT / "work" / "ffrs" / "loc"
OUT = WORK / "variant_story_only"
LOC = WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game"
JAPANESE = re.compile("[぀-ヿ一-鿿]")
KATA = re.compile("[ァ-ヺ]")

STORY_PREFIXES = [
    ("ST_ChrEv_", "character events"), ("ST_SubEv_", "side events"), ("ST_Summon", "summon events"),
    ("ST_LegendEV_", "Vision/Legend event text"), ("ST_EV_VisionGet", "Vision/Legend event text"),
    ("ST_BtlEv_", "scripted battle-event dialogue"), ("ST_BtlLegendCGMV", "battle cut-in quotes"),
    ("ST_FEV_", "town/field chatter"), ("ST_INN", "town/field chatter"), ("ST_Sakura_Review", "town/field chatter"),
    ("ST_GimEv_MysidiaRadar", "town/field chatter"), ("ST_GimEv_MerchantShip", "town/field chatter"),
    ("ST_GimEv_SystemMessage", "field examine text"), ("ST_GimEv_Guide", "field examine text"),
    ("ST_GimEv_BulletinBoard_", "bulletin-board articles"), ("ST_12Arms_", "armament events"),
    ("ST_Arena_", "arena dialogue"), ("ST_MainProgress", "quest objectives"), ("ST_SubProgress", "quest objectives"),
    ("ST_MainSummary", "story/quest recaps"), ("ST_SubSummary", "story/quest recaps"),
    ("ST_DialogChoice", "dialogue choices"),
    # quest-board quest titles: quest text, and the official English never translated them (all still Japanese)
    ("ST_QuestBoardTitle", "quest objectives"),
]


def story_category(ns):
    if re.match(r"ST_C\d\d_", ns):
        return "town/field chatter" if ("FEV" in ns or "Town" in ns) else "main story events"
    if re.match(r"ST_ATC\d", ns):
        return "camp conversations"
    for pre, cat in STORY_PREFIXES:
        if ns.startswith(pre):
            return cat
    return None


NAME_TABLES = ["ST_CharaName", "ST_UnitName", "ST_ConsumablesName", "ST_EquipmentName", "ST_ValuableName",
               "ST_ArtifactName", "ST_SkillName", "ST_CommandSkillName", "ST_PassiveSkillName", "ST_MasterSkillName",
               "ST_MAP_NAME", "ST_Colosseum_MapName", "ST_VisionName"]
PLACE_TABLES = {"ST_MAP_NAME", "ST_Colosseum_MapName"}
ITEM_TABLES = {"ST_ConsumablesName", "ST_EquipmentName", "ST_ValuableName", "ST_ArtifactName"}
KANJI_NAMES = {"万能薬", "やまびこ草"}
VAR_KEY = re.compile(r"_(det_pl|det_sg|pl|sg)$")


def the_forms(d):
    """{"the X": y} -> also {"The X": capitalised y}"""
    out = dict(d)
    for k, v in d.items():
        if k.startswith("the "):
            out.setdefault("The " + k[4:], v[:1].upper() + v[1:])
    return out


# glossary terms that are not name-table entries: (Japanese regex, {our form: official form}, official form to check,
# optional namespace regex the term is limited to)
VERITAS_TITLES = [  # (epithet, our epithet, official title "Veritas of the X", official name)
    ("常闇", "Eternal Darkness", "Veritas of the Dark", "Umbra"), ("水華", "the Water Blossom", "Veritas of the Waters", "Alluvion"),
    ("劫火", "the Conflagration", "Veritas of the Flame", "Ignis"), ("天風", "the Heavenly Wind", "Veritas of the Heavens", "Aether"),
    ("光輝", "Radiance", "Veritas of the Light", "Lux"), ("王土", "the Royal Earth", "Veritas of the Earth", "Tellus"),
    ("氷刃", "the Ice Blade", "Veritas of the Frost", "Gelidus"), ("迅雷", "the Swift Thunder", None, "Tonitus"),
]
CURATED = [
    *[(ja + r"のヴェリアス",
       the_forms({f"Verias of {ours}": title or name, f"Verias of {ours.replace('the ', '')}": title or name,
                  ours: name, ours.replace("the ", ""): name, "Verias": "Veritas"}),
       (title, name) if title else name, None) for ja, ours, title, name in VERITAS_TITLES],
    (r"ヴェリアス", {"Verias": "Veritas"}, "Veritas", None),
    (r"六盟傑", the_forms({"the Six Champions": "the Sworn Six", "Six Champions": "Sworn Six"}), "Sworn Six", None),
    (r"パラデイア", {"Paradeia": "Paladia"}, "Paladia", None),
    (r"バブイル", {"Babil": "Babel"}, "Babel", None),
    (r"レオンハルト", {"Leonhart": "Leon"}, "Leon", None),
    (r"アムール", {"Amour": "Amore"}, "Amore", None),
    (r"ナシャトの町", the_forms({"the Town of Nashat": "the Town of Felicitas", "Town of Nashat": "Town of Felicitas",
                             "town of Nashat": "town of Felicitas", "Nashat": "Felicitas"}), ("Town of Felicitas", "Felicitas"), None),
    (r"常闇", the_forms({"the Eternal Darkness": "Umbra", "Eternal Darkness": "Umbra"}), "Umbra", None),
    (r"水華", the_forms({"the Water Blossom": "Alluvion", "Water Blossom": "Alluvion"}), "Alluvion", None),
    (r"劫火", the_forms({"the Conflagration": "Ignis", "Conflagration": "Ignis"}), "Ignis", None),
    (r"天風", the_forms({"the Heavenly Wind": "Aether", "Heavenly Wind": "Aether"}), "Aether", None),
    (r"光輝", the_forms({"the Radiance": "Lux", "Radiance": "Lux"}), "Lux", None),
    (r"王土", the_forms({"the Royal Earth": "Tellus", "Royal Earth": "Tellus"}), "Tellus", None),
    (r"氷刃", the_forms({"the Ice Blade": "Gelidus", "Ice Blade": "Gelidus"}), "Gelidus", None),
    (r"迅雷", the_forms({"the Swift Thunder": "Tonitus", "Swift Thunder": "Tonitus"}), "Tonitus", None),
    (r"八盟傑", the_forms({"the Eight Champions": "the Sworn Eight", "Eight Champions": "Sworn Eight"}), "Sworn Eight", None),
    (r"黒衣の魔女", the_forms({"the Witch in Black": "the Black-Robed Witch", "Witch in Black": "Black-Robed Witch"}), "Black-Robed Witch", None),
    (r"大地の怒り", the_forms({"the Wrath of the Earth": "Gaia's Wrath", "Wrath of the Earth": "Gaia's Wrath"}), "Gaia's Wrath", None),
    (r"おばば|オババ", {"Granny": "Babushka"}, ("Babushka", "village elder"), None),
    (r"守り?人の岬", {"Guardians' Cape": "Warden's Cape", "Guardian's Cape": "Warden's Cape"}, "Warden's Cape", None),
    (r"守り?人", {"Guardians": "Wardens", "Guardian": "Warden", "guardians": "wardens", "guardian": "warden"}, "Warden", None),
    (r"神殿", {"Temples": "Shrines", "Temple": "Shrine", "temples": "shrines", "temple": "shrine"}, "Shrine", None),
    (r"ナシャト", the_forms({"the Town of Nashat": "Felicitas", "Town of Nashat": "Felicitas", "Nashat": "Felicitas"}), "Felicitas", None),
    (r"ディルナド", {"Dilnado": "Dirnado"}, "Dirnado", None),
    (r"ゴロノア", {"Goronoa": "Gronoa"}, "Gronoa", None),
    (r"ファルム", {"Falm": "Pharm"}, "Pharm", None),
    (r"アルケア", {"Alkea": "Alcare"}, "Alcare", None),
    (r"ダムチョ", {"Damucho": "Damundo"}, "Damundo", None),
    (r"魔道都市", the_forms({"the City of Magic": "the Magiapolis", "City of Magic": "Magiapolis"}), "Magiapolis", None),
    (r"天の国", the_forms({"the Heavenly Kingdom": "Welkinlond", "Heavenly Kingdom": "Welkinlond"}), "Welkinlond", None),
    (r"禁書庫", the_forms({"the Forbidden Archive": "the Forbidden Text Wing", "Forbidden Archive": "Forbidden Text Wing"}), "Forbidden Text Wing", None),
    (r"聖騎士", {"Holy Knights": "Paladins", "Holy Knight": "Paladin"}, "Paladin", None),
    (r"明鏡", {"A Clear Mirror": "Tranquility", "Clear Mirror": "Tranquility"}, "Tranquility", None),
    (r"プリプリ肉", {"Plump Meat": "Mushy Meat"}, "Mushy Meat", None),
    (r"鎮め石", {"Pacifying Stones": "Sealing Stones", "Pacifying Stone": "Sealing Stone",
                "pacifying stones": "sealing stones", "pacifying stone": "sealing stone"}, "sealing stone", None),
    (r"ドワーフ工房", the_forms({"the Dwarven Workshop": "the Dwarven Forge", "Dwarven Workshop": "Dwarven Forge"}), "Dwarven Forge", None),
    (r"飛空艇商会", the_forms({"the Airship Company": "the Airship Trading Company", "Airship Company": "Airship Trading Company"}), "Airship Trading Company", None),
    (r"ドルフォクシータイムズ", the_forms({"the Dolfoxie Times": "the Drofox Gazette", "Dolfoxie Times": "Drofox Gazette"}), "Drofox Gazette", None),
    (r"ゴルゴーンの魔鏡", {"Gorgon's Magic Mirrors": "Gorgon's Mirrors", "Gorgon's Magic Mirror": "Gorgon's Mirror"}, "Gorgon's Mirror", None),
    (r"コロボス大橋", the_forms({"the Kolobos Great Bridge": "the Kolobos Bridge", "Kolobos Great Bridge": "Kolobos Bridge"}), "Kolobos Bridge", None),
    (r"ヘビーストーン", {"Heavy Stones": "Gravi-stones", "Heavy Stone": "Gravi-stone"}, "Gravi-stone", None),
    (r"西の断崖", the_forms({"the Western Cliff": "the Western Precipice", "Western Cliff": "Western Precipice"}), "Western Precipice", None),
    (r"クロエ博士", {"Dr. Chloe": "Professor Chloe"}, "Professor Chloe", None),
    (r"光の玉", {"Balls of Light": "Orbs of Light", "Ball of Light": "Orb of Light",
                "balls of light": "orbs of light", "ball of light": "orb of light"}, "of Light", None),
    (r"(?:ビクトリア)?消滅パウダー", {"Victoria Vanishing Powder": "Evict-toria Powder", "Vanishing Powder": "Evict-toria Powder"}, "Evict-toria Powder", None),
    (r"養生薬", {"Restorative Medicine": "Convalescence Draught"}, "Convalescence Draught", None),
    (r"バブイルの巨人", the_forms({"the Giant of Babil": "the Giant of Babel", "Giant of Babil": "Giant of Babel"}), "Giant of Babel", None),
    (r"帰らずの沼", the_forms({"the Swamp of No Return": "the Bog of No Return", "Swamp of No Return": "Bog of No Return"}), "Bog of No Return", None),
    (r"魔石の結晶", {"Magicite Crystals": "Magicite Crysts", "Magicite Crystal": "Magicite Cryst",
                  "magicite crystals": "magicite crysts", "magicite crystal": "magicite cryst"}, "magicite cryst", None),
    (r"滋養肝", {"Nourishing Liver": "Viscus Vitae"}, "Viscus Vitae", None),
    (r"燃える石", {"Burning Stones": "Scorch Stones", "Burning Stone": "Scorch Stone"}, "Scorch Stone", None),
    (r"魔導アーマー隊", the_forms({"the Magitek Armor Unit": "the Magitek Armor Legion", "the magitek armor unit": "the Magitek Armor Legion",
                             "Magitek Armor Unit": "Magitek Armor Legion"}), "Magitek Armor Legion", None),
    (r"キマイラの爪", {"Chimera Claws": "Chimera Talons", "Chimera Claw": "Chimera Talons"}, "Chimera Talons", None),
    # arena leagues (only in arena tables)
    (r"超上級", {"Expert Class": "Champion League", "Expert": "Champion League"}, "Champion League", r"^ST_Arena_|^ST_SubEv_C01_Arena|^ST_C01_Town_01Gra_05$|^ST_SubEv_ColiseumAnnounce"),
    (r"(?<!超)上級", {"Advanced Class": "Gladiator League", "Advanced": "Gladiator League"}, "Gladiator League", r"^ST_Arena_|^ST_SubEv_C01_Arena|^ST_C01_Town_01Gra_05$|^ST_SubEv_ColiseumAnnounce"),
    (r"中級", {"Intermediate Class": "Brawler League", "Intermediate": "Brawler League"}, "Brawler League", r"^ST_Arena_|^ST_SubEv_C01_Arena|^ST_C01_Town_01Gra_05$|^ST_SubEv_ColiseumAnnounce"),
    (r"初級", {"Beginner Class": "Fledgling League", "Beginner": "Fledgling League"}, "Fledgling League", r"^ST_Arena_|^ST_SubEv_C01_Arena|^ST_C01_Town_01Gra_05$|^ST_SubEv_ColiseumAnnounce"),
    # names the main translation restores to the Japanese or renders faithfully (v1.2 / v1.2b)
    (r"クルル", {"Kururu": "Krile"}, "Krile", None),
    (r"ミニマム", {"Minimum": "Mini"}, "Mini", None),
    (r"(?<![スブ])プリン(?!ス|ター)", {"Puddings": "Flans", "Pudding": "Flan"}, "Flan", None),
]

# name-table terms not used: the Japanese name also names something else in dialogue (the airship shares its name
# with a skill), or the "name" is a spoken line (a skill named after what the monster shouts)
EXCLUDE_TERMS = {"エンタープライズ", "ソレヲ\u3000ワタセ！", "ブチ切れ", "ミシディアの民"}
# our forms swapped in every story line, also where the Japanese spells the name differently (distinctive names only)
GLOBAL_SWAPS = {"Dilmagia, the Industrial City": "Dilmagia, the Machinopolis", "The Dolfoxie Times": "The Drofox Gazette",
                "the Dolfoxie Times": "the Drofox Gazette", "Dolfoxie Times": "Drofox Gazette",
                "Mage's Fragment": "Mage's Shard", "Fina the Demon": "Archwitch Fina", "Old Heavy Armor": "Ancient Cuirass",
                "Imperial Capital Station": "Capital Station", "Zoldaad Imperial Territory": "Zoldaad Empire Territory",
                "Fina's inner world": "Fina's psyche", "Fina the Demon's inner world": "Archwitch Fina's psyche",
"the port town of Grandport": "Grandport Harbor",
                "chocobo carriage driver": "chocobo carriage coachman"}
# hand fixes, used where the automatic swap is not enough: key -> list of (old, new) replacements applied after the
# swap (only the name and the grammar around it change)
_SIGNET = [("Paradeia's sacred treasures", "the Divine Signet"), ("Paradeia's sacred treasure", "the Divine Signet")]
HAND_FIXES = {
    "ST_C03_017_01|13": _SIGNET, "ST_C03_317_01|317_01_014": _SIGNET, "ST_C03_320_01|320_01_008": _SIGNET,
    "ST_C03_320_01|320_01_010": _SIGNET, "ST_C03_328_01|328_01_008": [("This is Paradeia's sacred treasure", "This is the Divine Signet")],
    "ST_ATC62|ATC62_001": [("what is Paradeia's sacred treasure?", "what is the Divine Signet?")],
    "ST_C03_303_01|303_01_001": [("So this is the water capital, Olderion.", "So this is Olderion, the Aquapolis.")],
    "ST_C03_322_01|322_01_035": [("the town of Amour", "the Town of Amore")],
    "ST_FEV_Town_07Mys_01|FEV_Town_07Mys_01_075": [("A Victorious magic medicine", "A Victori-ous Elixir")],
    "ST_C07_719_01|719_01_050": [("Eternal Darknessssss!", "Umbraaaaa!")],
    "ST_SubEv_C01_Collection_01|SubEv_C01_Collection_01_016": [("It's more like a fragment of a stone tablet than just a stone",
                                                                "It's more like a tablet shard than just a stone")],
    "ST_Summon670_Odin_02|Summon670_Odin_02_003": [("There's a broken sword lying here", "There's a broken sword hilt lying here")],
    "ST_C05_533_01|533_01_013": [("Will you let me ask one thing?", "Will you let me ask one thing, Umbra?")],
    "ST_ChrEv_0030_005_01|ChrEv_0030_005_01_003": [("Rurukaaaa!", "Lukaaaa!")],
    "ST_ChrEv_0050_005_01|ChrEv_0050_005_01_046": [("LAKE DOLL", "LAKE DORR")],
    "ST_SubEv_C01_Chloe_Weapon_01|SubEv_C01_Chloe_Weapon_01_011": [("this old bow", "this Ancient Bow")],
    "ST_Summon680_Titan_03_NF|Summon680_Titan_03_NF_021": [("a taste of the wrath of the earth", "a taste of Gaia's Wrath")],
    "ST_Summon680_Titan_03|Summon680_Titan_03_021": [("a taste of the wrath of the earth", "a taste of Gaia's Wrath")],
    "ST_C06_610_01|610_01_009": [("That Paradeian blood", "That Paladian blood")],
    "ST_SubProgress|SubProgress_120": [("in front of the inn\nin Olderion", "at the Inn Entrance\nin Olderion")],
    "ST_SubProgress|SubProgress_153": [("on the cliffs west of Gronoa", "on the Western Precipice of Gronoa")],
    "ST_Summon670_Odin_04|Summon670_Odin_04_002": [("the western cliffs...", "the Western Precipice...")],
    "ST_C05_534_01|534_01_017": [("Not six champions, there are eight.", "Not the Sworn Six. There are eight.")],
    "ST_MainProgress|MainProgress_050": [("Gather info in Olderion", "Gather info in Olderion, the Aquapolis")],
    "ST_MainProgress|MainProgress_0320": [("Gather info in Olderion", "Gather info in Olderion, the Aquapolis")],
    "ST_MainProgress|MainProgress_134": [("(Ruined Lab)", "(Research Center Ruins)")],
    "ST_MainProgress|MainProgress_135": [("(Ruined Lab)", "(Research Center Ruins)")],
    "ST_MainProgress|MainProgress_1030": [("(Ruined Lab)", "(Research Center Ruins)")],
    "ST_MainProgress|MainProgress_099": [("to find Mysidia", "to find Mysidia, the Magiapolis")],
    "ST_MainProgress|MainProgress_0690": [("to find Mysidia", "to find Mysidia, the Magiapolis")],
    "ST_C07_705_01|705_01_025": [("go to that Wandering Lands", "go to those Wandering Lands")],
    "ST_QuestBoardTitle|QuestBoardTitle_2": [("The Wererat Parade", "The Dire Rat Parade")],
    "ST_QuestBoardTitle|QuestBoardTitle_18": [("Abtor Extermination", "Abtu Extermination")],
    "ST_QuestBoardTitle|QuestBoardTitle_24": [("Damier Demolition Work", "Damia Demolition Work")],
    # text-box width (tools\ffrs_check_overflow.py --variant story-only): the official name is longer than ours and
    # would push the line past the 3-line dialogue box
    "ST_SubEv_StoneStatue|SubEv_StoneStatue_031": [("rends the sky; light fills all.", "rends the sky; all is light.")],
    "ST_MainProgress|MainProgress_103": [("Give the special Potion to the Village of Sunioo's chief",
                                          "Give the Village of Sunioo chief the special Potion")],
}
# (key, Japanese term) pairs that the check may not count, with the reason
EXCEPTIONS = {}


def wre(s, flags=0):
    return re.compile(r"(?<![A-Za-z0-9\-])" + re.escape(s) + r"(?![A-Za-z0-9\-])", flags)


def norm(s):
    return s.replace("’", "'").replace("‘", "'")


def usable(o):
    return o is not None and o.strip() != "" and not JAPANESE.search(o) and "[TEMP]" not in o


def load():
    tl = {}
    for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
        tl.update(json.load(open(path, encoding="utf-8")))
    _, ja = L.read(LOC / "ja" / "Game.locres")
    _, en = L.read(LOC / "en" / "Game.locres")
    return tl, ja, en


def build_terms(tl, ja, en):
    """list of term dicts: rx (Japanese regex), subs {ours: official}, check (official form), ns (regex or None),
    src ('name table' / 'curated'), sorted longest Japanese first"""
    byja, ours = defaultdict(set), defaultdict(set)
    for ns in NAME_TABLES:
        for key, v in en.get(ns, {}).items():
            if VAR_KEY.search(key):
                continue
            j = (ja.get(ns, {}).get(key) or [None, None])[1]
            if not j or not JAPANESE.search(j):
                continue
            j = j.strip()
            if len(j) < 2:
                continue
            if not (ns in PLACE_TABLES or (ns in ITEM_TABLES and len(j) >= 3) or KATA.search(j) or j in KANJI_NAMES):
                continue
            if usable(v[1]):
                byja[j].add(norm(v[1].strip()))
            o = tl.get(f"{ns}|{key}")
            if o:
                ours[j].add(norm(o.strip()))
    terms = []
    curated_ja = set()
    for rx, subs, check, nsrx in CURATED:
        checks = (check,) if isinstance(check, str) else check
        terms.append(dict(rx=re.compile(rx), ja=rx, subs={norm(k): norm(v) for k, v in subs.items()},
                          check=tuple(norm(c) for c in checks), ns=re.compile(nsrx) if nsrx else None, src="curated"))
        curated_ja.add(re.sub(r"\(\?<?[!=][^)]*\)|[()?:]", "", rx))
    for j in byja:
        if len(byja[j]) != 1 or j in curated_ja or j in EXCLUDE_TERMS:
            continue
        off = next(iter(byja[j]))
        subs = {o: off for o in ours[j] if o != off and o.strip()}
        terms.append(dict(rx=re.compile(re.escape(j)), ja=j, subs=subs, check=(off,), ns=None, src="name table"))
    terms.sort(key=lambda t: -len(re.sub(r"\(\?<?[!=][^)]*\)|[()?:\\]", "", t["ja"])))
    return terms


def ja_hits(j, ns, terms):
    taken, hits = [], []
    for t in terms:
        if t["ns"] and not t["ns"].search(ns):
            continue
        for m in t["rx"].finditer(j):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue
            taken.append((m.start(), m.end()))
            hits.append(t)
    return hits


def fix_article(s, p, new_first):
    m = re.search(r"(?<![A-Za-z])([Aa]n?) $", s[:p])
    if not m:
        return s, 0
    want = "an" if new_first in "AEIOUaeiou" else "a"
    if m.group(1).lower() == want:
        return s, 0
    art = want.capitalize() if m.group(1)[0] == "A" else want
    return s[:m.start(1)] + art + s[m.end(1):], len(art) - len(m.group(1))


def swap(text, hits, stats):
    """replace our forms of the hit terms by the official forms"""
    pairs = {}
    for t in hits:
        for o, off in t["subs"].items():
            pairs.setdefault(o, off)
    if not pairs:
        return text
    new = norm(text) if "’" not in text else text
    # official forms already in the line are kept (a longer official name can contain one of our shorter forms)
    protect = {c for t in hits for c in t.get("check", ())} | set(pairs.values())
    for o in sorted(pairs, key=len, reverse=True):
        off = pairs[o]
        rx = re.compile(r"(?<![A-Za-z0-9\-])" + re.escape(o) + r"(s|es)?(?![A-Za-z0-9\-])")
        guarded = [(g.start(), g.end()) for c in protect if len(c) > len(o) and o in c
                   for g in re.finditer(re.escape(c), new)]
        out, last = "", 0
        for m in rx.finditer(new):
            if any(s0 <= m.start() and m.end() <= e0 for s0, e0 in guarded):
                continue
            out += new[last:m.start()]
            rep = off + (m.group(1) or "") if not off.endswith("s") or not m.group(1) else off
            out, d = fix_article(out, len(out), rep[0])
            if re.match(r"[A-Z][a-z]+ of ", rep) and not re.match(r"[A-Z][a-z]+ of ", o) \
                    and not re.search(r"(?i)(?:\bthe|\ban?|'s|\bof|\bmy|\bour|\byour|\bthis|\bthat|[←→↑↓]) $", out):
                # "Suniu Village" -> "the Village of Sunioo"
                out += "The " if re.search(r"(?:^|[.!?\n\"(\[]|\.\.\.) ?$", out) else "the "
                stats["articles added before 'X of Y' names"] += 1
            out += rep
            last = m.end()
            stats["auto-swaps"] += 1
        new = out + new[last:]
    return new


def check_line(k, text, hits):
    """terms whose official form is missing from the line"""
    bad = []
    t_n = norm(text).lower()
    for t in hits:
        if (k, t["ja"]) in EXCEPTIONS:
            continue
        if not any(re.search(r"(?<![a-z0-9\-])" + re.escape(c.lower()), t_n) for c in t["check"]):
            bad.append(t)
    return bad


GLOBAL_TERM = dict(subs=GLOBAL_SWAPS, check=(), ja="", src="global")


def main():
    tl, ja, en = load()
    terms = build_terms(tl, ja, en)
    stats, cats, tables = Counter(), defaultdict(set), defaultdict(int)
    overlay, private = {}, []
    before_bad = after_bad = 0
    for k, text in tl.items():
        ns, key = k.split("|", 1)
        cat = story_category(ns)
        if not cat:
            continue
        cats[cat].add(ns)
        tables[cat] += 1
        j = (ja.get(ns, {}).get(key) or [None, ""])[1]
        hits = [t for t in ja_hits(j, ns, terms) if t["subs"]]
        before = check_line(k, text, hits)
        before_bad += len(before)
        new = swap(text, hits + [GLOBAL_TERM], stats)
        if k in HAND_FIXES:
            if not any(old in new for old, _ in HAND_FIXES[k]):
                raise SystemExit(f"hand fix does not apply: {k}")
            for old, rpl in HAND_FIXES[k]:
                new = new.replace(old, rpl)
            stats["hand-fixed lines"] += 1
        after = check_line(k, new, hits)
        after_bad += len(after)
        for t in after:
            private.append(f"{k}\t{t['ja']}\t{' / '.join(t['check'])}\t{new!r}\t{(en.get(ns, {}).get(key) or [0, ''])[1]!r}")
        if new != text:
            overlay[k] = new
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(overlay, open(OUT / "overlay.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(sorted(set().union(*cats.values())), open(OUT / "story_tables.json", "w", encoding="utf-8"), indent=0)
    stats["terms (name tables)"] = sum(1 for t in terms if t["src"] == "name table")
    stats["terms (curated)"] = sum(1 for t in terms if t["src"] == "curated")
    stats["term mismatches before swap"] = before_bad
    stats["term mismatches after swap and hand fixes"] = after_bad
    stats["overlay entries (changed story lines)"] = len(overlay)
    stats["exceptions listed"] = len(EXCEPTIONS)
    for c in sorted(cats):
        stats[f"category: {c}: tables"] = len(cats[c])
        stats[f"category: {c}: translated lines"] = tables[c]
    json.dump(dict(stats), open(OUT / "overlay_stats.json", "w", encoding="utf-8"), indent=1)
    open(OUT / "check_private.txt", "w", encoding="utf-8").write("\n".join(private))
    for k2, v in stats.items():
        print(f"{k2}: {v}")


if __name__ == "__main__":
    main()
