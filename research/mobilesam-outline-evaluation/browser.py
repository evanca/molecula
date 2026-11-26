"""Probe exported MobileSAM in offline Chrome against two native masks."""
import argparse
import base64
import mimetypes
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import torch
from torch.nn.functional import interpolate
from playwright.sync_api import sync_playwright

from metrics import compare
from sheets import opened
from study import ROOT, load, save, sha

ORIGIN = "https://mobilesam.invalid"
HTML = '<script src="/ort.wasm.min.js"></script><script src="/browser.js"></script>'


def parity(records):
    native = {item["case"]: item for item in load(ROOT / "inference.json")["cases"]}
    for record in records:
        item = native[record["case"]]
        expected = np.asarray(opened(ROOT / item["mask"], item["sha256"])) == 255
        logits = np.frombuffer(base64.b64decode(record.pop("logits")), dtype="<f4").copy()
        tensor = torch.from_numpy(logits).reshape(1, 1, 256, 256)
        low_to_padded = interpolate(tensor, (1024, 1024), mode="bilinear", align_corners=False)
        result = interpolate(low_to_padded, expected.shape, mode="bilinear", align_corners=False)
        # Both fixed parity fixtures are square, so the 1024px input has no pad.
        actual = result[0, 0].numpy() > 0
        record["nativeParity"] = {"selectedEqual": record["selected"] == item["selected"],
                                 "maxScoreDelta": max(abs(a - b) for a, b in zip(record["scores"], item["scores"])),
                                 **compare(actual, expected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    parser.add_argument("runtime", type=Path)
    args = parser.parse_args()
    files = {path.name: path for path in args.assets.iterdir()}
    files["browser.js"] = ROOT / "browser.js"
    for name in ("ort.wasm.min.js", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"):
        files[name] = args.runtime / "dist" / name
    served, blocked = [], []

    def route(request):
        url = urlsplit(request.request.url)
        if f"{url.scheme}://{url.netloc}" != ORIGIN:
            blocked.append(request.request.url)
            request.abort("blockedbyclient")
        elif url.path == "/":
            request.fulfill(body=HTML, content_type="text/html")
        elif url.path[1:] in files:
            name = url.path[1:]
            served.append(name)
            content_type = "text/javascript" if name.endswith(".mjs") else mimetypes.guess_type(name)[0]
            request.fulfill(path=files[name], content_type=content_type or "application/octet-stream")
        else:
            raise ValueError(f"Unexpected fixture URL: {url.path}")

    torch.set_num_threads(2)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-background-networking"])
        context = browser.new_context(offline=True, service_workers="block")
        context.route("**/*", route)
        page = context.new_page()
        page.on("console", lambda message: print(message.text, flush=True))
        page.on("requestfailed", lambda request: print(request.url, request.failure, flush=True))
        page.goto(ORIGIN)
        assert page.evaluate("!navigator.onLine")
        result = page.evaluate("window.probe()")
        result["chrome"] = browser.version
        browser.close()
    if blocked or not all(item["offline"] for item in result["records"]):
        raise ValueError("Browser boundary check failed")
    parity(result["records"])
    graph = files["mobilesam.onnx"]
    save("browser-evidence.json", {
        "runtime": "ONNX Runtime Web WASM, 1 thread", "packageVersion": load(args.runtime / "package.json")["version"],
        "servedFromLocalFixtures": served, "externalRequestAttempts": blocked, "browserOffline": True,
        "graph": {"bytes": graph.stat().st_size, "sha256": sha(graph)},
        "wasmBytes": files["ort-wasm-simd-threaded.wasm"].stat().st_size, **result,
    })


if __name__ == "__main__":
    main()
