"""Capture the rendered profile.html at several scroll positions so it can be eyeballed."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent.parent.resolve()
PROFILE = ROOT / "profile.html"
OUT = ROOT / "preview" / "eyeball"
OUT.mkdir(parents=True, exist_ok=True)

WIDTH = 1400
HEIGHT = 900


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.goto(PROFILE.as_uri())
        page.wait_for_timeout(500)

        # Full page — most useful single view
        page.screenshot(path=str(OUT / "fullpage.png"), full_page=True)
        print(f"  ok  fullpage.png")

        # Hero
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "01-hero.png"))
        print(f"  ok  01-hero.png")

        # Switch each tab and capture top of analysis grid
        for tab_label, slug in [("Base Analysis", "base"), ("Self-Assessment", "quiz"), ("Combined", "combined")]:
            btn = page.locator(f".view-tab", has_text=tab_label).first
            if btn.count() == 0:
                print(f"  skip {tab_label} — tab not found")
                continue
            btn.click()
            page.wait_for_timeout(400)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)

            # Scroll down past the tab bar to see content
            for y, label in [(0, "top"), (900, "mid-1"), (1800, "mid-2"), (2700, "mid-3")]:
                page.evaluate(f"window.scrollTo(0, {y})")
                page.wait_for_timeout(200)
                page.screenshot(path=str(OUT / f"tab-{slug}-{label}.png"))
                print(f"  ok  tab-{slug}-{label}.png")

        browser.close()


if __name__ == "__main__":
    main()
