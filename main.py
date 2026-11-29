#!/usr/bin/env python3
"""Draw a one-page newspaper front page summing up the world news of
Sunday 29 November 2026 as a single 1024x1024 PNG.

Pure Python standard library only: own framebuffer, own 5x7 bitmap font,
own PNG encoder (zlib + struct). No network, no time, no randomness --
two runs write byte-identical files.

Reads MAKEFUN_OUTPUT_DIR (default /output), writes entry.png there.
"""
import os
import struct
import zlib

W, H = 1024, 1024
WHITE = (255, 255, 255)
INK = (18, 18, 18)
NAVY = (14, 32, 84)
RED = (178, 24, 24)
GREY = (96, 96, 96)

# ---------------------------------------------------------------- font
# 5x7 bitmap font: each glyph is 7 rows, each row a 5-bit integer.
FONT = {
    'A': [0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    'B': [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
    'C': [0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110],
    'D': [0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110],
    'E': [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111],
    'F': [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000],
    'G': [0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111],
    'H': [0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    'I': [0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    'J': [0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100],
    'K': [0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001],
    'L': [0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111],
    'M': [0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001],
    'N': [0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001],
    'O': [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    'P': [0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000],
    'Q': [0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101],
    'R': [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
    'S': [0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110],
    'T': [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100],
    'U': [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    'V': [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
    'W': [0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001],
    'X': [0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001],
    'Y': [0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100],
    'Z': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111],
    '0': [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110],
    '1': [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    '2': [0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111],
    '3': [0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110],
    '4': [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010],
    '5': [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110],
    '6': [0b01110, 0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110],
    '7': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000],
    '8': [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110],
    '9': [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00001, 0b01110],
    ' ': [0, 0, 0, 0, 0, 0, 0],
    '.': [0, 0, 0, 0, 0, 0b01100, 0b01100],
    ',': [0, 0, 0, 0, 0b01100, 0b00100, 0b01000],
    '-': [0, 0, 0, 0b01110, 0, 0, 0],
    "'": [0b00100, 0b00100, 0b01000, 0, 0, 0, 0],
    '!': [0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100],
    '?': [0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100],
    ':': [0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0],
    ';': [0, 0b01100, 0b01100, 0, 0b01100, 0b00100, 0b01000],
    '(': [0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010],
    ')': [0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000],
    '/': [0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000],
    '&': [0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101],
    '%': [0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011],
    '$': [0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100],
    '+': [0, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0],
    '=': [0, 0, 0b11111, 0, 0b11111, 0, 0],
    '"': [0b01010, 0b01010, 0, 0, 0, 0, 0],
    '*': [0, 0b00100, 0b10101, 0b01110, 0b10101, 0b00100, 0],
    '#': [0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010],
    '_': [0, 0, 0, 0, 0, 0, 0b11111],
    '<': [0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010],
    '>': [0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000],
    '@': [0b01110, 0b10001, 0b10111, 0b10101, 0b10110, 0b10000, 0b01110],
    '\u00b7': [0, 0, 0b01100, 0b01100, 0, 0, 0],  # middle dot
    '\u2014': [0, 0, 0, 0b11111, 0, 0, 0],      # em dash
    '\u2019': [0b00100, 0b00100, 0b01000, 0, 0, 0, 0],  # right quote
    '\u201c': [0b01010, 0b01010, 0, 0, 0, 0, 0],
    '\u201d': [0b01010, 0b01010, 0, 0, 0, 0, 0],
}


def glyph(ch):
    return FONT.get(ch.upper(), FONT['?'])


# ---------------------------------------------------------------- drawing
fb = bytearray(W * H * 3)


def fill(color):
    r, g, b = color
    fb[0::3] = bytes([r]) * (W * H)
    fb[1::3] = bytes([g]) * (W * H)
    fb[2::3] = bytes([b]) * (W * H)


def px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        fb[i], fb[i + 1], fb[i + 2] = color


def rect(x, y, w, h, color):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(xx, yy, color)


def hline(x, y, w, t, color):
    rect(x, y, w, t, color)


def draw_char(x, y, ch, scale, color):
    g = glyph(ch)
    for r in range(7):
        row = g[r]
        for c in range(5):
            if row & (1 << (4 - c)):
                for dy in range(scale):
                    for dx in range(scale):
                        px(x + c * scale + dx, y + r * scale + dy, color)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, color, bold=False):
    cx = x
    for ch in s:
        draw_char(cx, y, ch, scale, color)
        if bold:
            draw_char(cx + 1, y, ch, scale, color)
        cx += 6 * scale
    return cx


def draw_centered(y, s, scale, color, bold=False, cx=W // 2):
    draw_text(cx - text_w(s, scale) // 2, y, s, scale, color, bold)


def wrap(s, scale, maxw):
    """Greedy word wrap; returns list of lines."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(x, y, s, scale, color, maxw, leading, bold=False):
    for line in wrap(s, scale, maxw):
        draw_text(x, y, line, scale, color, bold)
        y += 7 * scale + leading
    return y


def draw_block(x, y, w, kicker, headline, summary):
    """One story block: red kicker, bold headline, one-line summary.
    Returns y just below the block."""
    draw_text(x, y, kicker, 1, RED, bold=True)
    y += 12
    y = draw_wrapped(x, y, headline, 3, INK, w, 5, bold=True)
    y += 4
    y = draw_wrapped(x, y, summary, 1, INK, w, 3)
    return y


# ---------------------------------------------------------------- page
def draw_page():
    fill(WHITE)
    M = 40                      # margin
    CW = W - 2 * M              # content width

    # Masthead
    draw_centered(26, "THE WORLD", 8, NAVY, bold=True)
    hline(M, 104, CW, 4, RED)
    draw_centered(118, "SUNDAY 29 NOVEMBER 2026", 2, NAVY, bold=True)
    hline(M, 148, CW, 2, NAVY)

    # Lead story: Taiwan vote
    y = 168
    draw_text(M, y, "TAIWAN VOTES", 2, RED, bold=True)
    y += 30
    y = draw_wrapped(M, y,
                     "TAIWAN HEADS TO THE POLLS AS BEIJING SENDS "
                     "FIGHTER JETS OVER THE ISLAND",
                     4, INK, CW, 6, bold=True)
    y += 6
    y = draw_wrapped(M, y,
                     "Warm-up vote held under the shadow of jets as Beijing "
                     "flexes its muscle over the island.",
                     2, GREY, CW, 5)
    y += 4
    hline(M, y, CW, 2, INK)
    y += 18

    # Two columns of stories
    col_w = (CW - 24) // 2
    left_x = M
    right_x = M + col_w + 24

    left = [
        ("US BUILD-UP VS IRAN",
         "US SENDS ANOTHER CARRIER TO THE GULF",
         "Washington tightens the ring around Iran as Tehran blames "
         "Europe after Italians are killed in a Kuwait strike."),
        ("UKRAINE STRIKES DEEP",
         "KYIV HITS RUSSIAN MISSILE-FUEL PLANT",
         "Deep strikes grow in scale and scope as Ukraine proposes "
         "a Black Sea ceasefire."),
        ("ISRAEL UNITY BID",
         "NETANYAHU OFFERS RIVAL THE PREMIERSHIP FIRST",
         "Unity-government bid puts Eisenkot first in line for the "
         "top job in a proposed coalition."),
        ("SPAIN VOTES",
         "SPAIN GOES TO THE POLLS IN GENERAL ELECTION",
         "Voters cast ballots in the 2026 general election as live "
         "results come in through the day."),
    ]
    right = [
        ("YEMEN",
         "COALITION DESTROYS 50 HOUTHI TARGETS",
         "Saudi-led strikes hit a missile launcher as Houthis claim "
         "attacks on Riyadh airport and energy sites."),
        ("AFGHANISTAN BLAST",
         "SCHOOL BLAST KILLS UP TO 10 IN THE EAST",
         "Explosion injures more than 90 people at a school in "
         "eastern Afghanistan."),
        ("USAF CLOUD HACK",
         "HACKERS BREACH US AIR FORCE CLOUD",
         "Attackers break into the flagship Cloud One computing "
         "platform, Reuters reports."),
    ]

    ly = y
    for k, h, s in left:
        ly = draw_block(left_x, ly, col_w, k, h, s)
        ly += 20
    ry = y
    for k, h, s in right:
        ry = draw_block(right_x, ry, col_w, k, h, s)
        ry += 20
    # vertical divider, sized to the taller column
    rect(right_x - 12, y, 1, max(ly, ry) - y - 20, GREY)

    # Footer strip: sport + quakes
    fy = 872
    rect(M, fy, CW, 92, NAVY)
    draw_text(M + 16, fy + 12,
              "SPORT: ALCARAZ POWERS SPAIN INTO DAVIS CUP FINAL",
              2, WHITE, bold=True)
    draw_text(M + 16, fy + 38,
              "CHESS: GUKESH V SINDAROV DRAWN - GAME 4 ENDS 2-2",
              2, WHITE, bold=True)
    draw_text(M + 16, fy + 64,
              "QUAKES: MAGNITUDE 6.7 ROCKS KAMCHATKA - 5.0 OFF CALIFORNIA "
              "RATTLES LOS ANGELES",
              1, WHITE)

    # Credit line
    draw_centered(982, "THE WORLD - SUNDAY 29 NOVEMBER 2026 - NEWS IN ONE IMAGE",
                  1, GREY)


# ---------------------------------------------------------------- png
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += fb[yy * W * 3:(yy + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    draw_page()
    write_png(os.path.join(outdir, "entry.png"))


if __name__ == "__main__":
    main()
