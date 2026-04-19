"""Capture README screenshots from the hybrid example.

Strategy: click the Combined tab, then scroll to specific y-offsets and clip.
Avoids kicker-text matching since the three-tab system hides/shows sections.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT    = Path(__file__).parent.parent.resolve()
PROFILE = ROOT / "preview" / "examples" / "profile-hybrid.html"
QUIZ    = ROOT / "app" / "quiz.html"
OUT     = ROOT / "preview" / "screenshots" / "hybrid"
OUT.mkdir(parents=True, exist_ok=True)

WIDTH = 1400


def shot(page, path, h=820):
    page.screenshot(path=str(path), clip={"x": 0, "y": 0, "width": WIDTH, "height": h})
    print(f"  ok  {path.name}")


def scroll_and_shot(page, y, path, h=820):
    page.evaluate(f"window.scrollTo(0, {y})")
    page.wait_for_timeout(250)
    shot(page, path, h)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": 900})
        page.goto(PROFILE.as_uri())
        page.wait_for_timeout(700)

        # Combined tab — the flagship view
        combined = page.locator(".view-tab", has_text="Combined").first
        if combined.count():
            combined.click()
            page.wait_for_timeout(500)

        # 01 — hero with tab bar
        scroll_and_shot(page, 0, OUT / "01-hero.png", h=780)

        # 02 — two-frames-compared / dimensions vs axes
        scroll_and_shot(page, 1400, OUT / "02-frames-compared.png", h=900)

        # 03 — cognitive stacks side by side
        scroll_and_shot(page, 2300, OUT / "03-cognitive-stacks.png", h=900)

        # 04 — strengths / shadows ledger
        scroll_and_shot(page, 3400, OUT / "04-strengths-shadows.png", h=900)

        # 05 — divergences / cross-frame
        scroll_and_shot(page, 4800, OUT / "05-divergences.png", h=900)

        # 06 — signature moments / verbatim
        scroll_and_shot(page, 6000, OUT / "06-verbatim.png", h=900)

        # 07 — activity fingerprint (shared section, same across tabs)
        # Fingerprint sits near the end. Find it by element since offset varies.
        fp = page.locator(".section-kicker", has_text="Fingerprint")
        for i in range(fp.count()):
            k = fp.nth(i)
            if k.is_visible():
                box = k.bounding_box()
                if box:
                    page.evaluate(f"window.scrollBy(0, {box['y'] - 60})")
                    page.wait_for_timeout(300)
                    shot(page, OUT / "07-fingerprint.png", h=900)
                break

        # 08 — quiz landing
        page.goto(QUIZ.as_uri())
        page.wait_for_timeout(500)
        shot(page, OUT / "08-quiz-landing.png", h=820)

        # 09 — quiz in progress (click to start, answer a few)
        start_btn = page.locator("button", has_text="Start").first
        if start_btn.count() and start_btn.is_visible():
            start_btn.click()
            page.wait_for_timeout(400)
            for _ in range(3):  # answer 3 questions with rating 4
                btn = page.locator("button", has_text="4").first
                if btn.count() and btn.is_visible():
                    btn.click()
                    page.wait_for_timeout(200)
            shot(page, OUT / "09-quiz-inprogress.png", h=820)

        browser.close()
        print(f"\nAll shots written to {OUT}")


if __name__ == "__main__":
    main()
