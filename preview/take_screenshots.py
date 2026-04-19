#!/usr/bin/env python3
"""take_screenshots.py -- capture README screenshots from the example profile and quiz."""

from pathlib import Path
from playwright.sync_api import sync_playwright

BASE    = Path(__file__).parent.resolve()
ROOT    = BASE.parent
OUT     = BASE / "screenshots"
PROFILE = BASE / "examples" / "profile-deep.html"
QUIZ    = ROOT / "app" / "quiz.html"

WIDTH = 1400

def shot(page, path: Path, clip=None, full_page=False):
    kw = {}
    if clip:      kw["clip"]      = clip
    if full_page: kw["full_page"] = True
    page.screenshot(path=str(path), **kw)
    print(f"  ok  {path.name}")

def scroll_and_shot_section(page, kicker_text: str, out_path: Path, viewport_clip: bool = False, clip_height: int = 860):
    """Screenshot a section. viewport_clip=True takes a fixed-height viewport crop instead of the full element."""
    kicker = page.locator(".section-kicker", has_text=kicker_text).first
    kicker.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    if viewport_clip:
        # Scroll so the section title is near the top of the viewport, then clip
        box = kicker.bounding_box()
        if box:
            # Scroll the section's kicker to ~60px from top (below sticky bars)
            page.evaluate(f"window.scrollBy(0, {box['y'] - 60})")
            page.wait_for_timeout(200)
        shot(page, out_path, clip={"x": 0, "y": 0, "width": WIDTH, "height": clip_height})
    else:
        sec = kicker.locator("xpath=ancestor::section[1]")
        # Scroll so the section's top edge sits at viewport y=0 before
        # element.screenshot().  The sticky .view-bar (position:sticky;top:0)
        # renders at the viewport top, so this keeps it at y=0 in the clip.
        # Without it, tall sections produce screenshots where the nav bar
        # floats ~30% down because the clip origin is at the section's page
        # offset while the sticky bar is anchored to the scroll position.
        sec_box = sec.bounding_box()
        if sec_box and round(sec_box["y"]) != 0:
            page.evaluate(f"window.scrollBy(0, {sec_box['y']})")
            page.wait_for_timeout(200)
        sec.screenshot(path=str(out_path))
        print(f"  ok  {out_path.name}")

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ------------------------------------------------------------------ #
        #  Profile screenshots
        # ------------------------------------------------------------------ #
        page = browser.new_page(viewport={"width": WIDTH, "height": 860})
        page.goto(PROFILE.as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(700)

        print("\n[ Profile ]")

        # 01 - Hero
        shot(page, OUT / "01-hero.png", clip={"x": 0, "y": 0, "width": WIDTH, "height": 860})

        # 02 - Radar / Six axes
        scroll_and_shot_section(page, "Dimensions", OUT / "02-radar.png")

        # 03 - Cognitive stack
        scroll_and_shot_section(page, "Cognition", OUT / "03-stack.png")

        # 04 - Strengths — viewport crop: section is too tall for full-element screenshot
        scroll_and_shot_section(page, "Ledger", OUT / "04-strengths.png", viewport_clip=True, clip_height=900)

        # 05 - Blind spots — same treatment
        scroll_and_shot_section(page, "Shadow", OUT / "05-blindspots.png", viewport_clip=True, clip_height=900)

        # 06 - Signature moments
        scroll_and_shot_section(page, "Verbatim", OUT / "06-moments.png")

        # 07 - Activity fingerprint
        scroll_and_shot_section(page, "Fingerprint", OUT / "07-fingerprint.png")

        # 08 - Case studies
        scroll_and_shot_section(page, "Dossier", OUT / "08-casestudies.png")

        # 00 - Full page
        page.goto(PROFILE.as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT / "00-full-page.png"), full_page=True)
        print("  ok  00-full-page.png")

        # ------------------------------------------------------------------ #
        #  Quiz screenshots
        # ------------------------------------------------------------------ #
        print("\n[ Quiz ]")

        # 10 - Landing screen — taller viewport so Begin button is fully visible
        page.set_viewport_size({"width": WIDTH, "height": 1000})
        page.goto(QUIZ.as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(700)
        shot(page, OUT / "10-quiz-landing.png", clip={"x": 0, "y": 0, "width": WIDTH, "height": 1000})

        # 11 - Quiz in-progress — zoom out to 80% so more questions are in frame
        page.set_viewport_size({"width": WIDTH, "height": 860})
        page.goto(QUIZ.as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        page.locator("#btnBegin").click()
        page.wait_for_timeout(600)
        page.evaluate("document.body.style.zoom = '0.8'")
        page.wait_for_timeout(200)
        # Answer first 4 questions with varying values so scale pips show
        pips_6 = page.locator(".pip[data-val='6']")
        pips_4 = page.locator(".pip[data-val='4']")
        pips_5 = page.locator(".pip[data-val='5']")
        try: pips_6.nth(0).click(); page.wait_for_timeout(100)
        except: pass
        try: pips_4.nth(1).click(); page.wait_for_timeout(100)
        except: pass
        try: pips_5.nth(2).click(); page.wait_for_timeout(100)
        except: pass
        try: pips_6.nth(3).click(); page.wait_for_timeout(100)
        except: pass
        page.wait_for_timeout(300)
        shot(page, OUT / "11-quiz-inprogress.png", clip={"x": 0, "y": 0, "width": WIDTH, "height": 860})
        page.evaluate("document.body.style.zoom = '1'")

        # 12 - Theme picker open (screenshot the panel area)
        page.goto(QUIZ.as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        page.locator("#tpToggle").click()
        page.wait_for_timeout(400)
        # Get the open panel bounding box and screenshot that region
        panel = page.locator("#tpPanel")
        topbar = page.locator(".topbar")
        tb_box = topbar.bounding_box()
        pl_box = panel.bounding_box()
        if pl_box and tb_box:
            margin = 10
            clip = {
                "x": max(0, pl_box["x"] - margin),
                "y": tb_box["y"],
                "width": min(WIDTH, pl_box["width"] + margin * 2 + pl_box["x"] - max(0, pl_box["x"] - margin)),
                "height": tb_box["height"] + pl_box["height"] + margin
            }
            shot(page, OUT / "12-themes.png", clip=clip)
        else:
            shot(page, OUT / "12-themes.png", clip={"x": 0, "y": 0, "width": WIDTH, "height": 200})

        # 13 - Quiz results -- fill every question then reach results screen
        print("  -> Filling all answers for results screen...")
        page.goto(QUIZ.as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        page.locator("#btnBegin").click()
        page.wait_for_timeout(600)

        for sec_idx in range(7):
            page.wait_for_timeout(300)
            # Click a mix of values (5 and 6) for variety
            val = "6" if sec_idx % 2 == 0 else "5"
            pips = page.locator(f".pip[data-val='{val}']").all()
            for pip in pips:
                try:
                    pip.click(timeout=1500)
                    page.wait_for_timeout(60)
                except Exception:
                    pass
            btn_next = page.locator("#btnNext")
            if btn_next.is_visible():
                btn_next.click()
                page.wait_for_timeout(500)

        page.wait_for_timeout(1200)
        results = page.locator("#resultsScreen")
        if results.is_visible():
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(400)
            results.screenshot(path=str(OUT / "13-quiz-results.png"))
            print("  ok  13-quiz-results.png")
        else:
            shot(page, OUT / "13-quiz-results.png", clip={"x": 0, "y": 0, "width": WIDTH, "height": 860})

        browser.close()

    print(f"\n  Done. Screenshots in {OUT}\n")

if __name__ == "__main__":
    main()
