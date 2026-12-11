import html
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT

MODS_DIR = os.path.join(ROOT, "mods")
WORKSHOP_DIR = os.path.join(ROOT, "workshop")
PLATES_DIR = os.path.join(ROOT, "work", "artwork_plates")

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

FONT_SANS = Path(r"C:\Windows\Fonts\NotoSansKR-VF.ttf").as_uri()
FONT_SERIF = Path(r"C:\Windows\Fonts\NotoSerifKR-VF.ttf").as_uri()

SQUARE_CARDS = [
    {
        "out": os.path.join(MODS_DIR, "TheExecutive_KO_Core", "SteamPreview.png"),
        "plate": "core.png",
        "badge": "MODULE 1/4 · CORE",
        "eyebrow": "THE EXECUTIVE",
        "title": "한국어 개선 패치",
        "sub": "코어 메뉴 & 설정",
        "tags": "메인 메뉴 · 난이도 · 설정 · 모드 UI",
        "footer": "1,986자 정적 폰트 무결점 · 27행",
        "accent": "#E8C15A",
        "accent_rgb": "232, 193, 90",
        "pill_fg": "#12100A",
        "glow": "rgba(232, 193, 90, 0.16)",
        "is_wide_plate": False,
    },
    {
        "out": os.path.join(MODS_DIR, "TheExecutive_KO_Shared", "SteamPreview.png"),
        "plate": "shared.png",
        "badge": "MODULE 2/4 · SHARED",
        "eyebrow": "THE EXECUTIVE",
        "title": "한국어 개선 패치",
        "sub": "핵심 UI · 사건 · IP",
        "tags": "용어 통일 · 튜토리얼 · IP 1,286 · 샌드박스",
        "footer": "1,986자 정적 폰트 무결점 · 1,604행",
        "accent": "#4ADE80",
        "accent_rgb": "74, 222, 128",
        "pill_fg": "#07180E",
        "glow": "rgba(74, 222, 128, 0.15)",
        "is_wide_plate": False,
    },
    {
        "out": os.path.join(MODS_DIR, "TheExecutive_KO_Hollywood", "SteamPreview.png"),
        "plate": "hollywood.png",
        "badge": "MODULE 3/4 · HOLLYWOOD",
        "eyebrow": "THE EXECUTIVE",
        "title": "한국어 개선 패치",
        "sub": "할리우드 영화 & 배급사",
        "tags": "파손 영화 1,285편 복구 · 미국 배급사 57곳",
        "footer": "1,986자 정적 폰트 무결점 · 1,343행",
        "accent": "#FB7185",
        "accent_rgb": "251, 113, 133",
        "pill_fg": "#1C080C",
        "glow": "rgba(251, 113, 133, 0.16)",
        "is_wide_plate": False,
    },
    {
        "out": os.path.join(MODS_DIR, "TheExecutive_KO_Chinawood", "SteamPreview.png"),
        "plate": "chinawood.png",
        "badge": "MODULE 4/4 · CHINAWOOD",
        "eyebrow": "THE EXECUTIVE",
        "title": "한국어 개선 패치",
        "sub": "차이나우드 전면 한글화",
        "tags": "미번역 영화 6,361편 완역 · 중국 배급사 62곳",
        "footer": "1,986자 정적 폰트 무결점 · 6,423행",
        "accent": "#FBBF24",
        "accent_rgb": "251, 191, 36",
        "pill_fg": "#1B1204",
        "glow": "rgba(251, 191, 36, 0.16)",
        "is_wide_plate": False,
    },
    {
        "out": os.path.join(WORKSHOP_DIR, "SteamCollection_Icon.png"),
        "plate": "collection.png",
        "badge": "STEAM WORKSHOP COLLECTION · 4종 통합",
        "eyebrow": "THE EXECUTIVE",
        "title": "한국어 개선 패치",
        "sub": "완전판 통합 컬렉션",
        "tags": "총 9,397행 · 4종 원클릭 구독",
        "footer": "1,986자 정적 폰트 0깨짐 검증",
        "accent": "#F0C964",
        "accent_rgb": "240, 201, 100",
        "pill_fg": "#151107",
        "glow": "rgba(240, 201, 100, 0.18)",
        "is_wide_plate": True,
    },
]

MAX_PNG_BYTES = 950_000


def find_browser():
    for p in CHROME_CANDIDATES:
        if os.path.isfile(p):
            return p
    raise FileNotFoundError("Chrome or Edge executable not found for headless rendering.")


def font_face_css():
    return f"""
    @font-face {{
      font-family: 'NotoSansKR';
      src: url('{FONT_SANS}') format('truetype');
      font-weight: 100 900;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'NotoSerifKR';
      src: url('{FONT_SERIF}') format('truetype');
      font-weight: 100 900;
      font-style: normal;
    }}
    """


def build_square_html(cfg):
    plate_uri = Path(os.path.join(PLATES_DIR, cfg["plate"])).as_uri()
    bg_pos = "center 18%" if cfg["is_wide_plate"] else "center center"
    scrim = (
        "linear-gradient(180deg, rgba(8,11,18,0.42) 0%, rgba(8,11,18,0.72) 28%, rgba(8,11,18,0.82) 56%, rgba(8,11,18,0.84) 100%)"
        if cfg["is_wide_plate"]
        else "radial-gradient(circle at 50% 48%, rgba(7,10,16,0.76) 0%, rgba(7,10,16,0.58) 54%, rgba(7,10,16,0.34) 100%), linear-gradient(180deg, rgba(7,10,16,0.35) 0%, rgba(7,10,16,0.18) 38%, rgba(7,10,16,0.68) 100%)"
    )
    badge_size = "11.5px" if len(cfg["badge"]) > 26 else "12.5px"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<style>
  {font_face_css()}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 512px;
    height: 512px;
    overflow: hidden;
    background: #090c12;
    font-family: 'NotoSansKR', 'Malgun Gothic', sans-serif;
  }}
  .canvas {{
    position: relative;
    width: 512px;
    height: 512px;
  }}
  .plate {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: {bg_pos};
    filter: contrast(1.06) saturate(1.05);
  }}
  .scrim {{
    position: absolute;
    inset: 0;
    background: {scrim};
  }}
  .glow {{
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 50% 45%, {cfg['glow']} 0%, transparent 64%);
  }}
  .frame-outer {{
    position: absolute;
    inset: 14px;
    border: 1.5px solid rgba({cfg['accent_rgb']}, 0.52);
    border-radius: 14px;
    box-shadow: inset 0 0 28px rgba(0, 0, 0, 0.55);
  }}
  .frame-inner {{
    position: absolute;
    inset: 20px;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 10px;
  }}
  .content {{
    position: relative;
    z-index: 2;
    width: 512px;
    height: 512px;
    padding: 38px 34px 32px;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
  }}
  .badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 7px 18px;
    border-radius: 999px;
    background: {cfg['accent']};
    color: {cfg['pill_fg']};
    font-size: {badge_size};
    font-weight: 800;
    letter-spacing: 0.08em;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.55), 0 0 18px rgba({cfg['accent_rgb']}, 0.35);
    margin-top: 10px;
  }}
  .eyebrow {{
    margin-top: 26px;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.28em;
    color: #D9E2F0;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.9);
  }}
  .title {{
    margin-top: 8px;
    font-size: 42px;
    line-height: 1.15;
    font-weight: 900;
    letter-spacing: -0.02em;
    color: #FFFFFF;
    text-shadow: 0 4px 18px rgba(0, 0, 0, 0.95), 0 1px 3px rgba(0, 0, 0, 0.9);
  }}
  .divider {{
    width: 248px;
    height: 2px;
    margin: 20px 0 18px;
    background: linear-gradient(90deg, transparent 0%, rgba({cfg['accent_rgb']}, 0.95) 25%, {cfg['accent']} 50%, rgba({cfg['accent_rgb']}, 0.95) 75%, transparent 100%);
  }}
  .sub {{
    font-size: 28px;
    line-height: 1.2;
    font-weight: 800;
    letter-spacing: -0.015em;
    color: {cfg['accent']};
    text-shadow: 0 3px 16px rgba(0, 0, 0, 0.95);
  }}
  .tags {{
    margin-top: 18px;
    padding: 8px 18px;
    border-radius: 10px;
    background: rgba(9, 13, 20, 0.78);
    border: 1px solid rgba({cfg['accent_rgb']}, 0.32);
    color: #EFF4FB;
    font-size: 14.5px;
    font-weight: 600;
    letter-spacing: -0.01em;
    white-space: nowrap;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.45);
  }}
  .footer {{
    margin-top: auto;
    padding: 6px 16px;
    border-radius: 999px;
    background: rgba(8, 11, 17, 0.84);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #C7D3E3;
    font-size: 12.5px;
    font-weight: 600;
    letter-spacing: 0.01em;
  }}
</style>
</head>
<body>
  <div class="canvas">
    <img class="plate" src="{html.escape(plate_uri)}" alt="">
    <div class="scrim"></div>
    <div class="glow"></div>
    <div class="frame-outer"></div>
    <div class="frame-inner"></div>
    <div class="content">
      <div class="badge">{html.escape(cfg['badge'])}</div>
      <div class="eyebrow">{html.escape(cfg['eyebrow'])}</div>
      <h1 class="title">{html.escape(cfg['title'])}</h1>
      <div class="divider"></div>
      <div class="sub">{html.escape(cfg['sub'])}</div>
      <div class="tags">{html.escape(cfg['tags'])}</div>
      <div class="footer">{html.escape(cfg['footer'])}</div>
    </div>
  </div>
</body>
</html>"""


def build_banner_html():
    plate_uri = Path(os.path.join(PLATES_DIR, "collection.png")).as_uri()
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<style>
  {font_face_css()}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: #080b11;
    font-family: 'NotoSansKR', 'Malgun Gothic', sans-serif;
  }}
  .canvas {{
    position: relative;
    width: 1280px;
    height: 720px;
  }}
  .plate {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center top;
    filter: contrast(1.06) saturate(1.06);
  }}
  .scrim {{
    position: absolute;
    inset: 0;
    background: linear-gradient(
      180deg,
      rgba(7, 10, 16, 0.14) 0%,
      rgba(7, 10, 16, 0.28) 32%,
      rgba(7, 10, 16, 0.78) 48%,
      rgba(7, 10, 16, 0.88) 78%,
      rgba(7, 10, 16, 0.92) 100%
    );
  }}
  .frame {{
    position: absolute;
    inset: 16px;
    border: 1.5px solid rgba(232, 193, 90, 0.35);
    border-radius: 12px;
    pointer-events: none;
  }}
  .hero {{
    position: absolute;
    left: 140px;
    right: 140px;
    top: 268px;
    bottom: 34px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-end;
    text-align: center;
  }}
  .badge {{
    display: inline-flex;
    align-items: center;
    padding: 8px 22px;
    border-radius: 999px;
    background: linear-gradient(135deg, #F3CE68 0%, #D9A938 100%);
    color: #141005;
    font-size: 14px;
    font-weight: 800;
    letter-spacing: 0.12em;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.65), 0 0 24px rgba(232, 193, 90, 0.35);
  }}
  .title {{
    margin-top: 16px;
    font-size: 64px;
    line-height: 1.12;
    font-weight: 900;
    letter-spacing: -0.025em;
    color: #FFFFFF;
    text-shadow: 0 6px 24px rgba(0, 0, 0, 0.95), 0 2px 4px rgba(0, 0, 0, 0.9);
  }}
  .title .accent {{
    color: #F4CE6A;
  }}
  .subtitle {{
    margin-top: 12px;
    font-size: 22px;
    font-weight: 600;
    color: #E2E9F4;
    letter-spacing: -0.01em;
    text-shadow: 0 3px 14px rgba(0, 0, 0, 0.95);
  }}
  .chips {{
    margin-top: 24px;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    width: 100%;
    max-width: 920px;
  }}
  .chip {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 12px 10px;
    border-radius: 10px;
    background: rgba(11, 15, 24, 0.86);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-top: 3px solid var(--c);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.55);
  }}
  .chip .num {{
    font-size: 12px;
    font-weight: 800;
    color: var(--c);
    letter-spacing: 0.06em;
  }}
  .chip .name {{
    margin-top: 3px;
    font-size: 16.5px;
    font-weight: 700;
    color: #F8FAFC;
  }}
  .trust {{
    margin-top: 18px;
    padding: 7px 22px;
    border-radius: 999px;
    background: rgba(8, 11, 17, 0.88);
    border: 1px solid rgba(232, 193, 90, 0.28);
    font-size: 14px;
    font-weight: 600;
    color: #CBD5E1;
    letter-spacing: 0.01em;
  }}
</style>
</head>
<body>
  <div class="canvas">
    <img class="plate" src="{html.escape(plate_uri)}" alt="">
    <div class="scrim"></div>
    <div class="frame"></div>
    <div class="hero">
      <div class="badge">THE EXECUTIVE: MOVIE INDUSTRY TYCOON · STEAM WORKSHOP 4종 통합</div>
      <h1 class="title">한국어 개선 패치 <span class="accent">완전판</span></h1>
      <div class="subtitle">메뉴 · 핵심 UI · 사건 · IP · 할리우드 · 차이나우드 — 총 9,397행 전면 교정</div>
      <div class="chips">
        <div class="chip" style="--c:#E8C15A;"><span class="num">MODULE 1/4</span><span class="name">1/4 코어 (27)</span></div>
        <div class="chip" style="--c:#4ADE80;"><span class="num">MODULE 2/4</span><span class="name">2/4 핵심 UI/IP (1,604)</span></div>
        <div class="chip" style="--c:#FB7185;"><span class="num">MODULE 3/4</span><span class="name">3/4 할리우드 (1,343)</span></div>
        <div class="chip" style="--c:#FBBF24;"><span class="num">MODULE 4/4</span><span class="name">4/4 차이나우드 (6,423)</span></div>
      </div>
      <div class="trust">게임 기본 1,986자 정적 폰트 무결점 검증 · 원본 Data/ 무수정 · 선택형 BepInEx 동적 폰트 지원</div>
    </div>
  </div>
</body>
</html>"""


def optimize_png_under_limit(raw_path, out_path, target_size, max_bytes=MAX_PNG_BYTES):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with Image.open(raw_path) as im:
        im = im.convert("RGB")
        if im.size != target_size:
            im = im.resize(target_size, Image.Resampling.LANCZOS)
        im.save(out_path, "PNG", optimize=True)
        sz = os.path.getsize(out_path)
        if sz > max_bytes:
            quant = im.quantize(
                colors=256,
                method=Image.Quantize.FASTOCTREE,
                dither=Image.Dither.FLOYDSTEINBERG,
            )
            quant.save(out_path, "PNG", optimize=True)
            sz = os.path.getsize(out_path)
        if sz > max_bytes:
            raise ValueError(f"Rendered PNG still exceeds {max_bytes:,} bytes: {out_path} ({sz:,} bytes)")
        return im.size, sz


def render_html_to_png(browser, html_text, out_path, width, height):
    with tempfile.TemporaryDirectory(prefix="teko_render_") as tmp:
        html_path = os.path.join(tmp, "card.html")
        raw_path = os.path.join(tmp, "raw.png")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_text)
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            "--allow-file-access-from-files",
            "--virtual-time-budget=2000",
            f"--window-size={width},{height}",
            f"--screenshot={raw_path}",
            Path(html_path).as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not os.path.isfile(raw_path):
            raise RuntimeError(
                f"Headless Chrome failed ({res.returncode}) for {out_path}:\n{res.stderr}"
            )
        final_size, final_bytes = optimize_png_under_limit(raw_path, out_path, (width, height))
        print(f"Created {out_path} | {final_size[0]}x{final_size[1]} | {final_bytes:,} bytes")


def main():
    browser = find_browser()
    print(f"Using headless browser: {browser}")
    for cfg in SQUARE_CARDS:
        render_html_to_png(browser, build_square_html(cfg), cfg["out"], 512, 512)
    render_html_to_png(
        browser,
        build_banner_html(),
        os.path.join(WORKSHOP_DIR, "SteamCollection_Banner.png"),
        1280,
        720,
    )


if __name__ == "__main__":
    main()
