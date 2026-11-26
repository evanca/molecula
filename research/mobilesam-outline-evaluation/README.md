# Reproduce issue #54

[Benchmark results](RESULTS.md) · Issue #54

The native study uses the official MobileSAM TinyViT checkpoint from revision `f706ad9c4eb7f219c00d9050e46328518ffb65d2`. The runner validates its SHA-256 and each input JPEG before inference. The source, weights, and dependencies are setup inputs. All photos are read locally after setup. ISIC photo attribution and licensing are in the tracked archive sample manifest. [MobileSAM source and weights](https://github.com/ChaoningZhang/MobileSAM/tree/f706ad9c4eb7f219c00d9050e46328518ffb65d2) · [ISIC sample manifest](../nano-isic-5000-evaluation/data/sample.json)

Use Python 3.9 with PyTorch 2.8.0, torchvision 0.23.0, timm 1.0.22, NumPy 1.26.4, Pillow 11.3.0, and ONNX 1.18.0. Use Playwright Chromium and ONNX Runtime Web 1.23.2 for the browser probe. [ONNX Runtime Web documentation](https://onnxruntime.ai/docs/get-started/with-javascript/web.html)

```sh
cd research/mobilesam-outline-evaluation
python -B freeze.py "$mobile_sam_source/weights/mobile_sam.pt" f706ad9c4eb7f219c00d9050e46328518ffb65d2
python -B run.py "$mobile_sam_source"
python -B sheets.py
python -B analyze.py
python -B export_browser.py "$mobile_sam_source" "$browser_assets"
python -B browser.py "$browser_assets" "$onnxruntime_web_package"
python -B report.py > RESULTS.md
```

Use a scratch copy of the study and its relative dependencies to preserve the recorded timings and review evidence. The retained tap and visual decisions describe the original run. Reuse them when checking mask parity. The browser probe uses PyTorch-preprocessed input fixtures for two cases and compares Chrome’s selected mask and predicted IoU values against the native run. The input processing and the re-projection used for parity are external to the browser. The probe measures browser inference with the same weights and makes no claim about browser image preprocessing or mobile latency.
