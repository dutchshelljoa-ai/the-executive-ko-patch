import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT

MODS_DIR = os.path.join(ROOT, "mods")
FONT_BOLD = r"C:\Windows\Fonts\malgunbd.ttf"
FONT_REG = r"C:\Windows\Fonts\malgun.ttf"

CARDS = [
    {
        "dir": "TheExecutive_KO_Core",
        "badge": "MODULE 1/4 · CORE",
        "title": "한국어 개선 패치",
        "sub": "코어 메뉴 & 설정",
        "desc": "메인 메뉴 · 난이도 · 설정 · 모드 UI",
        "accent": (212, 175, 55),
        "bg_top": (20, 26, 38),
        "bg_bot": (10, 14, 22),
    },
    {
        "dir": "TheExecutive_KO_Shared",
        "badge": "MODULE 2/4 · SHARED",
        "title": "한국어 개선 패치",
        "sub": "핵심 UI & 시스템",
        "desc": "튜토리얼 · 툴팁 · 사건 · IP · 샌드박스",
        "accent": (72, 187, 120),
        "bg_top": (18, 32, 30),
        "bg_bot": (10, 16, 18),
    },
    {
        "dir": "TheExecutive_KO_Hollywood",
        "badge": "MODULE 3/4 · HOLLYWOOD",
        "title": "한국어 개선 패치",
        "sub": "할리우드 영화 & 배급사",
        "desc": "파손 영화 1,289편 복구 · 미국 배급사",
        "accent": (235, 87, 106),
        "bg_top": (38, 20, 26),
        "bg_bot": (16, 10, 14),
    },
    {
        "dir": "TheExecutive_KO_Chinawood",
        "badge": "MODULE 4/4 · CHINAWOOD",
        "title": "한국어 개선 패치",
        "sub": "차이나우드 전면 한글화",
        "desc": "중국권 영화 6,375편 · 중국 배급사",
        "accent": (245, 166, 35),
        "bg_top": (38, 26, 16),
        "bg_bot": (16, 12, 10),
    },
]


def draw_card(cfg):
    w, h = 512, 512
    img = Image.new("RGB", (w, h), cfg["bg_top"])
    draw = ImageDraw.Draw(img)

    # Smooth vertical gradient
    r1, g1, b1 = cfg["bg_top"]
    r2, g2, b2 = cfg["bg_bot"]
    for y in range(h):
        t = y / (h - 1)
        col = (int(r1 + (r2 - r1) * t), int(g1 + (g2 - g1) * t), int(b1 + (b2 - b1) * t))
        draw.line([(0, y), (w, y)], fill=col)

    acc = cfg["accent"]
    # Filmstrip border top & bottom
    draw.rectangle([0, 0, w, 34], fill=(12, 14, 18))
    draw.rectangle([0, h - 34, w, h], fill=(12, 14, 18))
    for x in range(14, w - 14, 38):
        draw.rounded_rectangle([x, 8, x + 22, 26], radius=3, fill=(38, 42, 52))
        draw.rounded_rectangle([x, h - 26, x + 22, h - 8], radius=3, fill=(38, 42, 52))

    # Accent frame
    draw.rounded_rectangle([24, 52, w - 24, h - 52], radius=16, outline=acc, width=3)

    f_badge = ImageFont.truetype(FONT_BOLD, 20)
    f_game = ImageFont.truetype(FONT_BOLD, 24)
    f_title = ImageFont.truetype(FONT_BOLD, 42)
    f_sub = ImageFont.truetype(FONT_BOLD, 34)
    f_desc = ImageFont.truetype(FONT_REG, 21)
    f_foot = ImageFont.truetype(FONT_REG, 17)

    # Badge pill
    badge_txt = cfg["badge"]
    bw = draw.textlength(badge_txt, font=f_badge) + 32
    bx0 = (w - bw) / 2
    draw.rounded_rectangle([bx0, 82, bx0 + bw, 118], radius=18, fill=acc)
    draw.text((w / 2, 100), badge_txt, font=f_badge, fill=(14, 16, 20), anchor="mm")

    draw.text((w / 2, 162), "THE EXECUTIVE", font=f_game, fill=(215, 222, 234), anchor="mm")
    draw.text((w / 2, 216), cfg["title"], font=f_title, fill=(255, 255, 255), anchor="mm")

    draw.line([(96, 258), (w - 96, 258)], fill=acc, width=2)

    draw.text((w / 2, 304), cfg["sub"], font=f_sub, fill=acc, anchor="mm")
    draw.text((w / 2, 356), cfg["desc"], font=f_desc, fill=(210, 218, 228), anchor="mm")
    draw.text((w / 2, 422), "1,986자 정적 폰트 무결점 검증 완료", font=f_foot, fill=(150, 164, 182), anchor="mm")

    out_dir = os.path.join(MODS_DIR, cfg["dir"])
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "SteamPreview.png")
    img.save(out_path, "PNG", optimize=True)
    sz = os.path.getsize(out_path)
    print(f"Created {out_path} ({sz:,} bytes)")


def main():
    for c in CARDS:
        draw_card(c)


if __name__ == "__main__":
    main()
