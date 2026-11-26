"""Execute the frozen extension-only experiment against an offline Chrome profile."""
import base64
import json
import mimetypes
from pathlib import Path
import time

from playwright.sync_api import sync_playwright
from freeze import HERE, REFERENCE, SOURCE, sha
from probe import connect

PREFIX = ("http://", "https://", "ws://", "wss://")


def main(plan_path=HERE / "plan.json", source_path=SOURCE, reference_path=REFERENCE,
         prior_path=SOURCE.with_name("original-resolution-replies.jsonl"),
         output_path=HERE / "replies.jsonl"):
    plan = json.loads(plan_path.read_text())
    assert sha(source_path) == plan["sourceSha256"]
    assert sha(reference_path) == plan["referenceSha256"]
    preflight = HERE / "preflight.json"
    assert sha(preflight) == plan["preflightSha256"]
    setup = json.loads(preflight.read_text())
    assert any(f'{plan["component"]} Ready 100%' in " ".join(row.split())
               for row in setup["brokerRows"])
    source = json.loads(source_path.read_text())
    prior = {r["imageId"]: r for r in map(json.loads, prior_path.read_text().splitlines())
             if "imageId" in r}
    calls = {call["imageId"]: call for call in source["calls"]}
    prompt = (HERE / "prompt.js").read_text()
    with sync_playwright() as playwright:
        browser = connect(playwright)
        assert browser.version == plan["chrome"]
        context = browser.contexts[0]
        context.set_offline(True)
        requests = []
        context.on("request", lambda request: requests.append(request.url)
                   if request.url.startswith(PREFIX) else None)
        context.route("http*://**/*", lambda route: route.abort())
        client = browser.new_browser_cdp_session()
        extension = client.send("Extensions.loadUnpacked", {"path": str(HERE / "extension")})["id"]
        page = context.new_page()
        try:
            page.goto(f"chrome-extension://{extension}/index.html")
            assert page.evaluate("!navigator.onLine")
            assert page.evaluate("options => LanguageModel.availability(options)", source["options"]) == "available"
            defaults = page.evaluate("""async () => {
              const params = await LanguageModel.params();
              const session = await LanguageModel.create(%s);
              try {
                return { params, defaultTopK: session.topK, defaultTemperature: session.temperature };
              } finally {
                session.destroy();
              }
            }""" % json.dumps(source["options"]))
            assert defaults["defaultTemperature"] > 0
            print(defaults, flush=True)
            cdp = context.new_cdp_session(page)
            cdp.send("Runtime.enable")
            with output_path.open("x") as output:
                def record(row):
                    output.write(json.dumps(row) + "\n")
                    output.flush()

                record({"planSha256": sha(plan_path), "defaults": defaults, "chrome": browser.version,
                        "component": plan["component"], "origin": "unpacked extension",
                        "network": ["CDP context offline", "HTTP(S) abort route and request monitor",
                                    "extension connect-src data:", "Chrome proxy at 127.0.0.1:9"]})
                for index, entry in enumerate(plan["calls"], 1):
                    call = calls[entry["photo"]]
                    parts = []
                    for part in call["parts"]:
                        if "text" in part:
                            parts.append(part)
                            continue
                        image = source["images"][part["image"]]
                        path = HERE.parents[1] / image["file"]
                        assert sha(path) == image["sha256"]
                        parts.append({"base64": base64.b64encode(path.read_bytes()).decode(),
                                      "mimeType": mimetypes.guess_type(path)[0]})
                    job = {"options": source["options"], "parts": parts,
                           "constraint": call["constraint"], "condition": entry["condition"],
                           "defaults": defaults}
                    start = time.monotonic()
                    response = cdp.send("Runtime.evaluate", {
                        "expression": f"({prompt})({json.dumps(job)})",
                        "awaitPromise": True, "returnByValue": True, "userGesture": True,
                    })
                    assert "exceptionDetails" not in response, response
                    result = response["result"]["value"]
                    assert result["offline"] and not requests
                    if prior[entry["photo"]]["nativeInput"]:
                        assert result["nativeInput"] == prior[entry["photo"]]["nativeInput"]
                    assert result["nativeConstraints"] == [call["constraint"]]
                    record({**entry, **result, "seconds": round(time.monotonic() - start, 3)})
                    print(f"{index}/{len(plan['calls'])}", flush=True)
                record({"finished": True, "externalRequests": requests})
        finally:
            page.close()
            client.send("Extensions.uninstall", {"id": extension})


if __name__ == "__main__":
    main()
