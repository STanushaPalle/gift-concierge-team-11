"""Optional browser rehearsal against demo.py. Requires pip install playwright and Chrome."""
from playwright.sync_api import sync_playwright, expect


def rehearse(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:3000")
    button = lambda name: page.get_by_role("button", name=name).first
    dialog = page.get_by_role("dialog")
    prefs = page.get_by_role("region", name="Gift preferences")
    picks = page.get_by_role("region", name="Top gift ideas")
    field = page.get_by_label("Message the gift concierge")

    def say(text):
        field.fill(text)
        field.press("Enter")

    button("Ask AI Gift Concierge").click()
    expect(dialog).to_contain_text("Demo mode")
    say("A Christmas gift for a friend who loves cooking. Under $50.")
    expect(prefs).to_contain_text("Cooking")
    expect(picks).to_have_count(0)
    dialog.get_by_role("button", name="Show gift ideas").click()
    expect(picks).to_be_visible()
    expect(page.locator("article").first).to_contain_text("cooking")
    button("Likes gaming").click()
    expect(prefs).to_contain_text("Gaming")
    expect(prefs).not_to_contain_text("Cooking")
    expect(prefs).to_contain_text("$50")
    expect(page.locator("article").first).to_contain_text("gaming")
    expect(picks).to_be_visible()
    say("Actually, keep it under $20.")
    expect(prefs).to_contain_text("$20")
    expect(picks).to_be_visible()
    print(page.viewport_size, picks.inner_text().encode("ascii", "replace"))
    button("View all gift ideas").click()
    expect(dialog).not_to_be_visible()
    expect(page.locator(".summary-tags")).to_contain_text("Gaming")
    assert page.evaluate("window.scrollY") == 0
    button("Gift note").click()
    page.locator("#recipient-name").fill("Alex")
    button("Draft gift note").click()
    note = page.locator("#gift-note")
    expect(note).to_be_editable()
    assert "Alex" in note.input_value()

    # Start from the form, then change the interest from deep in the results.
    page.goto("http://127.0.0.1:3000")
    page.locator(".chip").filter(has_text="Cooking").click()
    button("Show gift ideas").click()
    expect(page.locator("article").first).to_contain_text("cooking")
    page.locator("article").last.scroll_into_view_if_needed()
    button("Ask AI Gift Concierge").click()
    button("Likes gaming").click()
    expect(prefs).to_contain_text("Gaming")
    expect(page.locator("article").first).to_contain_text("gaming")
    button("View all gift ideas").click()
    expect(dialog).not_to_be_visible()
    assert page.evaluate("window.scrollY") == 0
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in [(1366, 768), (390, 844)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            rehearse(page)
            page.close()
        browser.close()
