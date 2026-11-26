"""Run a frozen plan through Firebase AI Logic in an offline Chrome extension."""
import argparse
import base64
import json
import mimetypes
from pathlib import Path
import time

from playwright.sync_api import sync_playwright

from freeze import PROTOCOL, ROOT, digest


def broker_rows(context, component):
    page = context.new_page()
    try:
        page.goto("chrome://chrome-urls")
        toggle = page.get_by_role("button", name="Enable internal debugging pages")
        if toggle.count():
            toggle.click()
        page.goto("chrome://on-device-internals")
        page.get_by_role("tab", name="Broker State").click()
        page.get_by_role("row").filter(has_text=component.split()[0]).filter(
            has_text="Ready"
        ).first.wait_for(timeout=20000)
        return [" ".join(row.split()) for row in page.get_by_role("row").all_text_contents()]
    finally:
        page.close()


def parse(reply):
    try:
        parsed = json.loads(reply)
    except (TypeError, ValueError):
        return {}
    if not isinstance(parsed, dict):
        return {}
    answers = {}
    for name, question in PROTOCOL["questions"].items():
        entry = parsed.get(question["field"])
        if not isinstance(entry, dict):
            continue
        description = entry.get("description")
        for option, label in zip(question["descriptions"], ("no", "yes", "cannot assess")):
            if description == option:
                answers[name] = label
    return answers


def payload(call, plan):
    for part in call["parts"]:
        if "text" in part:
            yield part
            continue
        item = plan["images"][part["image"]]
        path = ROOT.parent / item["file"]
        image = path.read_bytes()
        if digest(image) != item["sha256"]:
            raise ValueError(f"Photo hash mismatch: {path.name}")
        yield {**part, "base64": base64.b64encode(image).decode(), "mimeType": mimetypes.guess_type(path)[0]}


def resume_at(output, header, calls):
    original, *previous = map(json.loads, output.read_text().splitlines())
    identity = ("component", "chrome", "sdk", "mode", "offline", "bundleSha256", "planSha256", "arms")
    if any(original[field] != header[field] for field in identity):
        raise ValueError("Cannot resume with a different run setup")
    if any(row.get("finished") for row in previous):
        raise ValueError("Output already contains a completed run")
    if len(previous) > len(calls) or any(
        (row["arm"], row["imageId"]) != (call["arm"], call["imageId"])
        for row, call in zip(previous, calls)
    ):
        raise ValueError("Previous replies do not match the frozen call prefix")
    return len(previous)


def run(args, browser, plan):
    context = browser.contexts[0]
    client = browser.new_browser_cdp_session()
    extension = client.send("Extensions.loadUnpacked", {"path": str(args.extension)})["id"]
    page = context.new_page()
    external_requests = []
    page.on("request", lambda request: external_requests.append(request.url)
            if request.url.startswith(("http:", "https:")) else None)
    page.route("http*://**/*", lambda route: route.abort())
    context.set_offline(True)
    page.goto(f"chrome-extension://{extension}/index.html")
    assert page.evaluate("!navigator.onLine")
    assert page.evaluate("options => LanguageModel.availability(options)", plan["options"]) == "available"
    rows = broker_rows(context, args.component)
    if not any(args.component in row and "Ready 100%" in row for row in rows):
        raise RuntimeError(f"Requested component is unavailable: {rows}")
    page.bring_to_front()
    header = {"component": args.component, "brokerRows": rows, "chrome": browser.version,
              "sdk": "firebase@13.3.0", "mode": "ONLY_ON_DEVICE", "offline": True,
              "bundleSha256": digest((args.extension / "bundle.js").read_bytes()),
              "planSha256": digest(args.plan.read_bytes()), "arms": args.arms}
    calls = [call for call in plan["calls"] if call["arm"] in args.arms]
    start = resume_at(args.output, header, calls) if args.resume else 0
    with args.output.open("a" if args.resume else "x") as stream:
        def record(row):
            stream.write(json.dumps(row) + "\n")
            stream.flush()

        if not args.resume:
            record(header)
        for index, call in enumerate(calls[start:], start + 1):
            job = {**call, "parts": list(payload(call, plan)), "options": plan["options"]}
            page.evaluate("job => { window.benchmarkJob = job; window.result = null; document.body.dataset.finished = 'no'; }", job)
            page.locator("#run").click()
            page.locator('body[data-finished="yes"]').wait_for(timeout=75000)
            result = page.evaluate("window.result")
            if external_requests or not page.evaluate("!navigator.onLine"):
                raise RuntimeError("Inference page attempted external communication")
            actual = result["nativeInput"]
            expected = call["parts"]
            if not actual and result.get("error", {}).get("message") != "The user aborted a request.":
                raise RuntimeError(f"No native prompt captured for call {index}: {result}")
            if "error" not in result:
                assert actual == result["expectedInput"], f"Native parts differ for call {index}"
                assert len(actual) == len(expected)
                assert result["nativeConstraints"] == [call["constraint"]]
                assert result["sampling"] == [{"temperature": None, "topK": None}]
            record({"arm": call["arm"], "imageId": call["imageId"], **result,
                    "answers": parse(result.get("reply"))})
            print(f"{index}/{len(calls)} arm {call['arm']}: {result.get('error', 'reply received')}", flush=True)
        record({"finished": True, "externalRequests": external_requests})
    page.close()
    client.send("Extensions.uninstall", {"id": extension})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--extension", type=Path, required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--component", required=True)
    parser.add_argument("--arms", type=int, nargs="+", default=[1, 2, 3, 4])
    parser.add_argument("--resume", action="store_true", help="Continue after the last recorded reply")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    with sync_playwright() as playwright:
        for _ in range(20):
            try:
                browser = playwright.chromium.connect_over_cdp(args.endpoint, timeout=1000)
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise RuntimeError("Chrome debugging endpoint unavailable")
        run(args, browser, plan)


if __name__ == "__main__":
    main()
