"""Render and verify the committed demo with headless Chromium; used in release CI."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent
with sync_playwright() as playwright:
    browser=playwright.chromium.launch(headless=True)
    page=browser.new_page(viewport={"width":1360,"height":1000},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto((root/"index.html").as_uri(),wait_until="load")
    assert page.title(), "Missing page title"
    assert "FAIL" in page.locator(".badge").inner_text()
    assert page.locator("tbody tr").count() == 5
    assert not errors, errors
    assert page.locator("body").evaluate("(el)=>el.scrollWidth <= innerWidth"), "Horizontal overflow"
    page.screenshot(path=str(root/"screenshot.png"),full_page=True)
    browser.close()
