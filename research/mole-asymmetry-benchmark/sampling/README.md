# v3Nano sampling experiment

Molecula issue #60 asks whether predictable sampling changes repeatability, accuracy against blinded appearance labels, or abstention on real mole photos.

## Procedure

1. Run `python probe.py` from this directory with Playwright installed and the dedicated cached profile closed. The probe launches Chrome with background networking and component updates disabled and a loopback-only proxy endpoint. It checks the Broker State and tests a local web origin in an offline browser context. Keep that instance running for the benchmark.
2. Run `python freeze.py` to create a new plan if needed. The recorded plan pins the source photos, prompt, response schema, web preflight, blinded reference and order of calls. It uses all 31 full-frame original-resolution photos from the existing replication cohort. The cached files are the original photos decoded with EXIF orientation applied and saved as PNG.
3. Run `python run.py` for the extension fallback. Each of the 31 photos gets three fresh native sessions per condition. The conditions alternate which goes first between consecutive pairs, including across replicate boundaries. Chrome reports the effective temperature and top-K from the actual Prompt API session for every call. The runner fingerprints the decoded pixels passed to Chrome and checks them against the earlier original-resolution run.
4. Run `python score_sampling.py` to verify all 186 calls and produce the scores. The runner and scorer require the pinned local inputs and complete evidence.

The website preflight used the ordinary Chrome configuration of the cached profile, without a sampling origin-trial token. The extension fallback calls Chrome’s native Prompt API directly. Both conditions pass text first and the full image second, using the same native response constraint. The run uses CDP offline mode, HTTP(S) interception, request monitoring and an extension content security policy that limits connections to data URLs. Chrome sends HTTP(S) traffic via a proxy endpoint on loopback with no listening server. There is no cloud client in the extension.

## Scoring

The asymmetry answer is the schema’s A description. A change means two or more of a photo’s three outcomes differ within a condition, including transitions to or from cannot-assess. Balanced accuracy averages recall for “sides appear similar” and “sides appear different” on photos where both saved reviewers agreed on one of those answers. An abstention is a miss on that subset. On photos both reviewers marked cannot-assess, count any similar or different answer separately.

Compare both conditions with the 70% balanced accuracy bar and the constant majority-class baseline. The three-run vote uses any outcome with at least two votes, including cannot-assess. Three different outcomes yield an abstention. Pooled counts include three correlated observations per photo. The photos come from a previously studied cohort, so the comparison is exploratory.
