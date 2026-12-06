#!/usr/bin/env python3
"""news-image 20261206: one 1024x1024 poster summing up Sunday 6 December 2026.

Pure stdlib Python. Own 5x7 bitmap font (glyphs as binary strings), own
Canvas primitives, own PNG encoder. Deterministic: two runs produce
byte-identical output. No network, no files read, no randomness.

Layout (1024x1024):
  masthead navy band with date + story count
  lead feature (Hamas military chief killed in Gaza)
  region grid 2 cols x 5 rows, 4 stories each = 40 stories
  dotted world map + 10 numbered pins + UTC timeline panel
  footer audit: date-check rejections + sources
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font 5x7
# Each glyph: 7 rows of 5 chars, '#' = ink, '.' = empty.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "*": (".....", ".#.#.", "..#..", ".###.", "..#..", ".#.#.", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
}

BLANK = (".....",) * 7


def glyph(ch):
    if "a" <= ch <= "z":
        ch = ch.upper()
    return FONT.get(ch, BLANK)


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------- canvas
PAPER = (245, 240, 225)
NAVY = (27, 42, 74)
NAVY_DOT = (51, 80, 122)
RED = (176, 42, 48)
GOLD = (201, 162, 39)
INK = (26, 26, 26)
GREY = (107, 107, 107)
WHITE = (255, 255, 255)
CREAM = (250, 246, 236)


class Canvas:
    def __init__(self, w, h, bg):
        self.width = w
        self.height = h
        self.px = bytearray(bg * w * h)

    def set(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color):
        for xx in range(x, x + w):
            self.set(xx, y, color)

    def vline(self, x, y, h, color):
        for yy in range(y, y + h):
            self.set(x, yy, color)

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - 1) ** 2 <= d2 <= r * r:
                    self.set(xx, yy, color)

    def text(self, x, y, s, scale, color):
        cursor = x
        for ch in s:
            g = glyph(ch)
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == "#":
                        for sy in range(scale):
                            for sx in range(scale):
                                self.set(cursor + col * scale + sx,
                                         y + row * scale + sy, color)
            cursor += 6 * scale

    def text_centered(self, y, s, scale, color):
        self.text((self.width - text_width(s, scale)) // 2, y, s, scale, color)


def png_bytes(canvas):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    raw = b""
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw += b"\x00" + bytes(canvas.px[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- data
# All stories first reported Sunday 6 December 2026. Titles <= 38 chars
# (scale 2 in a 476 px cell), summaries <= 78 chars (scale 1).

LEAD_TITLE = ("ISRAEL KILLS HAMAS MILITARY CHIEF",
               "IN OVERNIGHT GAZA STRIKE")
LEAD_BODY = ("Netanyahu and Katz announce Nafez Sabih killed; 5th Hamas military-wing",
             "head since Oct 2023; al-Shifa hospital: at least 4 dead in the strike.")

# (region name, pin lon, pin lat, [(title, summary) x4])
REGIONS = [
    ("MIDDLE EAST", 34.5, 31.5, [
        ("EISENKOT REJECTS NETANYAHU OFFER",
         "Yashar leader refuses rotation deal making Netanyahu defence minister."),
        ("ISRAEL OKS TRIAL ISF DEPLOYMENT",
         "Security cabinet approves pilot multinational force to disarm Hamas."),
        ("SETTLERS TORCH 30 VEHICLES",
         "Settlers set fire to 30 Palestinian vehicles and a greenhouse in Surif."),
        ("SAUDI COALITION CLAIMS 121 HIT",
         "Coalition says 'Decisive Response' killed or wounded 121 Houthi fighters."),
    ]),
    ("UKRAINE & E. EUROPE", 37.6, 55.75, [
        ("ATESH CUTS POWER TO RUSSIAN BASE",
         "Partisan sabotage blacks out Russian base in Crimea overnight, Kyiv says."),
        ("CIA: PUTIN UNLIKELY TO SEEK PEACE",
         "Ratcliffe says Putin unlikely to pursue Ukraine peace before spring."),
        ("UK MULLS BACKING POLAND PLAN",
         "London weighs backing Warsaw call for NATO to down Russian missiles."),
        ("KYIV: OPERATION KYT RECLAIMED LAND",
         "Ten-month offensive retook 800-875 sq km and 37 settlements, Kyiv says."),
    ]),
    ("WESTERN EUROPE", 2.35, 48.85, [
        ("FRANCE 2027 BUDGET PRESSER MONDAY",
         "PM Lecornu to hold press conference Monday on 2027 budget; counts on RN."),
        ("A83 BOULDER LANDS ON ROAD",
         "Boulder falls on A83 'Rest and Be Thankful' route in Scotland; road shut."),
        ("WALES TO DENY ARMS GRANTS",
         "Wales to deny grants to firms exporting arms to Israel, Syria, Myanmar."),
        ("ASTON VILLA HELD TO DRAW",
         "Villa held to a draw in Sunday Premier League fixture at home."),
    ]),
    ("AFRICA", -16.6, 13.45, [
        ("GAMBIA: BARROW LEADS 49.04%",
         "Partial count 03:00 GMT: Barrow 49.04% with 18.87% of votes reported."),
        ("SENEGAL PRESIDENT VISITS BARGNY",
         "President visits families of about 200 dead in shipwreck off Bargny."),
        ("DRC FIGHTING NEARS UVIRA",
         "Fighting nears Uvira in eastern DRC as rebels advance, officials say."),
        ("MADAGASCAR WARRANT FOR RAJOELINA",
         "Arrest warrant for ex-president over 5 Boeing 777s sent to Iran."),
    ]),
    ("SOUTH ASIA", 77.2, 28.6, [
        ("MODI AT POLICE CHIEFS' MEET",
         "Modi addresses police chiefs' conference in Tirupati."),
        ("JPC REPORT ON ONE NATION DUE",
         "Joint panel report on 'One Nation, One Election' due within a month."),
        ("CENTRE WEIGHS J&K STATEHOOD",
         "Centre weighs restoring Jammu and Kashmir statehood."),
        ("SRI LANKA: 120 HELD IN RAIDS",
         "120 arrested in online-scam raids: 39 Chinese, 79 Vietnamese."),
    ]),
    ("EAST ASIA", 125.75, 39.03, [
        ("KIM'S CHINA VISIT 'HISTORIC'",
         "Rodong Sinmun calls Kim Jong Un's China state visit historic."),
        ("CHINA WATER CANNON AT SHIP",
         "China fires water cannon at Philippine vessel in South China Sea."),
        ("HONDA TO PROMOTE SHIKAMA",
         "Honda to name Mahito Shikama president from April 2027."),
        ("JAPAN EVs PASS 5% OF SALES",
         "EVs pass 5% of new car sales in Japan for the first time."),
    ]),
    ("SE ASIA & OCEANIA", 151.2, -33.87, [
        ("AUSTRALIA SURFER KILLED BY SHARK",
         "Surfer dies after shark attack at Handkerchief beach, NSW, on Sunday."),
        ("AUSTRALIA UNDER-16 BAN HITS 1.5M",
         "Social-media under-16 ban hits 1.5 million accounts."),
        ("NZ LABOUR WINS SECOND RECOUNT",
         "Labour wins second recount in New Zealand election."),
        ("INDONESIA MARKET COLLAPSE KILLS 3",
         "Market building collapse kills 3 in East Java."),
    ]),
    ("NORTH AMERICA", -118.24, 34.05, [
        ("ROSCOE'S SUSPENDS OPERATIONS",
         "Roscoe's House of Chicken & Waffles suspends operations."),
        ("US LAUNCHES H-1B/PERM AUDIT",
         "US launches audit of H-1B and PERM programmes."),
        ("NYC SUBWAY CHEF DIES AFTER ATTACK",
         "Chef Liang Jie Cai, 42, dies after attack; boy, 12, charged."),
        ("TEXAS DEMOCRAT-ELECT RESIGNS",
         "Texas Democrat-elect announces resignation."),
    ]),
    ("LATIN AMERICA", -79.9, -2.2, [
        ("US WARNS OF MS-13 ATTACKS",
         "US warns of MS-13 gang attacks on bars in Guatemala City."),
        ("ECUADOR FLOODS: 1 DEAD, 3 MISSING",
         "Floods and landslides in Ecuador: at least 1 dead, 3 missing."),
        ("BRAZIL B3 TO LAUNCH STABLECOIN",
         "Exchange B3 to launch stablecoin in 2027."),
        ("BOMBS DISRUPT SOLAR PLANTS",
         "Bomb attacks disrupt solar plants in Colombia."),
    ]),
    ("GLOBAL", -74.0, 40.7, [
        ("NVIDIA PROBE DELAYS FILING",
         "Taiwan-deliveries probe delays Nvidia results filing."),
        ("STALLONE TO GET DEMILLE AWARD",
         "Sylvester Stallone to receive Cecil B. DeMille Award in 2027."),
        ("NATURE STUDY: GENAI ETHICS",
         "Nature study on GenAI ethics in agricultural research."),
        ("FORTNITE OUTAGE HITS MILLIONS",
         "Fortnite outage hits millions of players."),
    ]),
]

# World land mask, 32 rows x 64 cols. Each row: list of inclusive (a, b)
# column spans. Row 0 = far north (~73N), row 31 = far south (~58S).
LAND = [
    [(3, 8), (20, 23), (34, 58)],
    [(2, 14), (19, 24), (31, 60)],
    [(2, 16), (20, 24), (30, 62)],
    [(3, 17), (21, 24), (30, 63)],
    [(4, 20), (30, 63)],
    [(5, 21), (30, 63)],
    [(6, 21), (30, 62)],
    [(7, 21), (31, 61)],
    [(8, 20), (31, 60)],
    [(9, 19), (30, 41), (42, 58)],
    [(10, 17), (29, 41), (42, 52)],
    [(11, 16), (29, 41), (42, 50), (52, 58)],
    [(12, 15), (29, 41), (45, 49), (52, 57)],
    [(13, 15), (29, 40), (45, 48), (51, 56)],
    [(14, 16), (29, 40), (45, 47), (51, 55), (17, 24)],
    [(17, 24), (30, 39), (51, 54)],
    [(17, 25), (30, 39), (49, 56)],
    [(18, 25), (31, 38), (49, 55)],
    [(17, 25), (31, 38), (50, 54), (52, 60)],
    [(18, 24), (32, 38), (52, 60)],
    [(19, 24), (32, 37), (52, 60)],
    [(19, 24), (32, 37), (52, 59)],
    [(19, 23), (32, 37), (53, 59)],
    [(19, 23), (33, 36), (53, 58)],
    [(19, 22), (33, 36), (53, 59)],
    [(19, 22), (34, 35)],
    [(20, 22)],
    [(20, 21)],
    [(20, 21)],
    [(20, 21)],
    [(20, 20)],
    [],
]

TIMELINE = [
    ("03:00", "GAMBIA: BARROW 49.04%"),
    ("05:15", "KIM VISIT HAILED HISTORIC"),
    ("05:25", "ATESH CUTS CRIMEA POWER"),
    ("06:00", "SABIH KILLED IN GAZA"),
]

AUDIT = [
    "DATE-CHECK: 25 STORIES REJECTED AS NOT 6 DEC - FUJIAN FIRE (5 DEC), REKO DIQ (5 DEC),",
    "HORMUZ TANKERS (5 DEC), HASAN EXECUTION (5 DEC), F-16 (5 DEC), FRANCE VISAS (5 DEC),",
    "MACHADO (5 DEC), HOUTHI THREAT (5 DEC), KANIV 12 DEAD (5 DEC), HEZBOLLAH (5 DEC),",
    "CHELSEA 3-0 (5 DEC), HOLIDAY PARDON (4 DEC), LAVROV/ARAGHCHI DOHA (5 DEC), TUG STRIKE (2 DEC).",
    "SOURCES: AL JAZEERA, AP, REUTERS, GUARDIAN, XINHUA, TASS, KCNA, AFP, NATURE.",
]

CELL_W = 476  # max text width inside a region cell (scale 2 title / scale 1 body)


# ---------------------------------------------------------------- render
def render():
    total = 1 + sum(len(r[3]) for r in REGIONS)
    assert total == 41, total
    assert len(REGIONS) == 10
    for name, lon, lat, stories in REGIONS:
        assert len(stories) == 4, name
        for title, body in stories:
            assert text_width(title, 2) <= CELL_W, title
            assert text_width(body, 1) <= CELL_W, body
    for line in LEAD_TITLE:
        assert text_width(line, 3) <= 992, line
    for line in LEAD_BODY:
        assert text_width(line, 1) <= 992, line
    for line in AUDIT:
        assert text_width(line, 1) <= 992, line
    assert len(LAND) == 32
    for row in LAND:
        for a, b in row:
            assert 0 <= a <= b <= 63

    c = Canvas(W, H, PAPER)

    # ---- masthead
    c.rect(0, 0, W, 56, NAVY)
    c.text_centered(8, "SUNDAY 6 DECEMBER 2026", 3, WHITE)
    c.text_centered(36, "THE WORLD IN ONE DAY  -  41 STORIES FROM 10 REGIONS", 1, GOLD)
    c.rect(0, 56, W, 3, GOLD)

    # ---- lead feature
    c.rect(16, 64, 992, 104, CREAM)
    c.rect(16, 64, 992, 2, RED)
    c.rect(16, 64, 62, 16, RED)
    c.text(20, 66, "LEAD", 1, WHITE)
    c.text(16, 84, LEAD_TITLE[0], 3, RED)
    c.text(16, 106, LEAD_TITLE[1], 3, RED)
    c.text(16, 130, LEAD_BODY[0], 1, INK)
    c.text(16, 143, LEAD_BODY[1], 1, INK)
    c.rect(16, 168, 992, 2, NAVY)

    # ---- region grid: 2 cols x 5 rows
    gx, gy = 16, 178
    cw, ch, gap = 492, 122, 6
    for idx, (name, lon, lat, stories) in enumerate(REGIONS):
        col, row = idx % 2, idx // 2
        x = gx + col * (cw + gap)
        y = gy + row * (ch + gap)
        c.rect(x, y, cw, ch, WHITE)
        c.rect(x, y, cw, 20, NAVY)
        c.text(x + 8, y + 3, "%d  %s" % (idx + 1, name), 2, WHITE)
        for i, (title, body) in enumerate(stories):
            ty = y + 22 + i * 24
            c.text(x + 8, ty, title, 2, NAVY)
            c.text(x + 8, ty + 15, body, 1, INK)

    # ---- map + timeline strip
    my = 820
    c.rect(16, my, 992, 124, WHITE)
    c.rect(16, my, 992, 2, NAVY)
    c.text(24, my + 8, "WORLD MAP - 10 REGIONS", 1, NAVY)
    map_x, map_y = 24, my + 24
    # dots only on even LAND rows -> 16 dot rows, 10 px col pitch, 6 px row pitch
    for d in range(16):
        for a, b in LAND[2 * d]:
            for col in range(a, b + 1):
                c.rect(map_x + col * 10, map_y + d * 6, 3, 3, NAVY_DOT)
    # numbered pins
    for idx, (name, lon, lat, stories) in enumerate(REGIONS):
        col = round((lon + 180.0) / 360.0 * 64)
        r = int((75.0 - lat) / 135.0 * 32)
        px = map_x + col * 10 + 1
        py = map_y + (r // 2) * 6 + 1
        c.disc(px, py, 7, RED)
        c.ring(px, py, 7, WHITE)
        num = str(idx + 1)
        c.text(px - 2 if len(num) == 1 else px - 5, py - 3, num, 1, WHITE)

    # timeline panel
    tx = 688
    c.vline(tx - 8, my + 8, 112, GREY)
    c.text(tx, my + 8, "TIMELINE (UTC)", 1, NAVY)
    for i, (t, label) in enumerate(TIMELINE):
        yy = my + 28 + i * 22
        c.text(tx, yy, t, 1, RED)
        c.text(tx + 42, yy, label, 1, INK)
    c.text(tx, my + 114, "ALL TIMES UTC, 6 DEC 2026", 1, GREY)

    # ---- footer audit
    fy = 950
    for i, line in enumerate(AUDIT):
        c.text(16, fy + i * 13, line, 1, GREY if i == 4 else INK)

    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(
        os.path.abspath(__file__))
    canvas = render()
    data = png_bytes(canvas)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s %d bytes" % (path, len(data)))
    print("sha256 %s" % hashlib.sha256(data).hexdigest())
    assert len(data) <= 1024 * 1024, len(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
