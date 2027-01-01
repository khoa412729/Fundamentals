"""Optional local Playwright smoke test of a trusted, generated Three portable snapshot."""
import argparse
import hashlib
import json
from pathlib import Path


def inspect_viewer(snapshot, sha256, out, browser=None, seconds=None):
    from playwright.sync_api import sync_playwright

    source = Path(snapshot).read_bytes()
    if hashlib.sha256(source).hexdigest() != sha256:
        raise ValueError("Snapshot differs from the reviewed HTML")
    target = Path(out)
    target.mkdir(parents=True)
    captures = {}
    errors = []
    report = dict(source=sha256, files=captures)

    with sync_playwright() as driver:
        engine = driver.chromium.launch(headless=True, executable_path=browser)
        page = engine.new_page(viewport={"width": 1200, "height": 760}, service_workers="block")
        page.on("pageerror", lambda err: errors.append(str(err)))
        url = "https://preview.invalid/portable.html"

        def answer(route):
            if route.request.url == url:
                route.fulfill(body=source, content_type="text/html")
            else:
                errors.append("Unexpected external resource")
                route.abort()

        def capture(name):
            image = page.screenshot(path=target / name)
            captures[name] = hashlib.sha256(image).hexdigest()

        page.route("**/*", answer)
        page.goto(url)
        page.wait_for_function("""() => document.body.dataset.ready === 'yes' ||
                                document.querySelector('#status').textContent !== 'Reading model…'""")
        if page.locator("body").get_attribute("data-ready") != "yes":
            raise RuntimeError(page.locator("#status").inner_text())
        report["scene"] = page.locator("#status").inner_text()
        if page.locator("#play").is_visible():
            page.wait_for_function("() => document.querySelector('#performance').textContent.includes('fps')")
            report["animation"] = page.locator("#performance").inner_text()
            if seconds is not None:
                control = page.locator("#scrub")
                if not 0 <= seconds <= float(control.get_attribute("max")):
                    raise ValueError("Choose a time within the current clip")
                control.evaluate("""(input, t) => {
                    input.value = t;
                    input.dispatchEvent(new Event('input'));
                }""", seconds)
                report["pose"] = page.locator("#position").inner_text()
            else:
                page.locator("#play").click()
        elif seconds is not None:
            raise ValueError("The GLB has no animation")
        capture("viewer.png")
        page.mouse.click(600, 380)
        report["pickedAtCenter"] = page.locator("#part").inner_text()
        page.select_option("#view", label="Front")
        page.select_option("#rig", label="Raking")
        rough = page.locator("#rough")
        if rough.is_enabled():
            rough.evaluate("(e) => {e.value = .2; e.dispatchEvent(new Event('input'));}")
        capture("raking.png")
        page.locator("#undo").click()
        page.locator("#wire").click()
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_function("() => document.querySelector('canvas').clientWidth === 390")
        if page.evaluate("document.body.scrollWidth > innerWidth"):
            errors.append("Controls overflow the phone viewport")
        capture("wire-phone.png")
        engine.close()
    if errors:
        raise RuntimeError(errors)
    (target / "viewer.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("snapshot", "sha256", "out"):
        parser.add_argument(field)
    parser.add_argument("--browser", help="Trusted local Chromium executable")
    parser.add_argument("--seconds", type=float)
    print(json.dumps(inspect_viewer(**vars(parser.parse_args()))))
