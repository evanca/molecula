# Run the private ABCDE check

Use Node 24.12 or later, desktop Google Chrome and the [Firebase web app configuration](../backend/firebase/README.md).

## Hosted app

Molecula is hosted at <https://molecula.web.app>. Its on-device check works in desktop Chrome. Its cloud conversation attests with reCAPTCHA Enterprise and runs on server prompt templates; the [cloud limits](../backend/firebase/README.md#cloud-limits) list what bounds abuse and cost.

From the repository root, with the three public values in the git-ignored `website/.env.production.local`, deploy with:

```sh
npm --prefix website run build && firebase deploy --only hosting --project default
```

The full steps are in [Hosting](../backend/firebase/README.md#hosting).

## Contributor quick start

From the repository root:

```sh
npm ci
cp website/.env.example website/.env.development.local
```

Fill in the three public Firebase web app values. For the worry conversation in local development, follow the [browser App Check registration steps](../backend/firebase/README.md); no debug token belongs in a Vite environment variable.

```sh
npm --prefix website run dev   # private local server: http://127.0.0.1:5173
npm run build
npm run lint
npm test
```


Open the loopback address printed by Vite, start a private check and choose the example image shown on the page, an AI-generated frame from the Molecula launch video, saved as a PNG or JPEG. Both photo pickers accept JPEG, PNG and HEIC/HEIF files up to 10 MB. HEIC decoding supports images up to 64 megapixels. For iPhone HEIC photos the browser decodes the primary image locally and keeps a full-resolution JPEG in memory for preview and analysis by Chrome’s built-in AI. The decoder ships with the app so a loaded check can import a photo offline. [HEIC decoder](https://github.com/catdad-experiments/libheif-js) The Figtree typeface ships with the app too, so the page sends no request to Google Fonts. [Figtree](https://fontsource.org/fonts/figtree) The landing's hero video and its poster come from [`design/video/`](../design/video/) through the app as well. Screens up to 760 px wide get a 720p encode under 1 MB, made with `ffmpeg -i <1080p>.mp4 -vf scale=1280:720 -c:v libx264 -preset slow -b:v 820k -maxrate 1000k -bufsize 1600k -pass 1|2 -c:a aac -b:a 64k -movflags +faststart` (two passes).

Confirm the photo quality, run local analysis, and review each suggestion. Answer whether the spot is larger than 6 mm (0.25 in), then answer the history questions. The summary preserves the user’s review, including unsure answers and corrections. Start over clears the session.

On the summary, **Prepare for my appointment** opens the optional worry conversation. The user picks one of six worries, how worried they are and when their appointment is, then presses **Talk it through**. There is no text box. The first request carries those choices and Molecula's fixed sentences for the A–E answers; it goes in the background while a loading state says the photo is cleared from the page and only the choices and answers go, as short fixed sentences. Nothing leaves the page before **Talk it through**. Cloud AI then gives up to four replies. Each reply lists only the reference pages whose retrieval succeeded for it. The user sends each next choice from the model's suggestions, "Does it look like melanoma?" and, with an appointment, "Is it OK to wait until my appointment?" until asked, and "It has started bleeding, itching or changing". Under the reply to "What should I ask the dermatologist?", Molecula shows **Questions you could ask**: the first three of the user's own plan questions, built on the computer from their answers, and cloud AI is asked for questions about other things. **Make my plan** works at any point and is the only step after the fourth reply. The plan shows Molecula's clinic card, cloud AI's **While you wait** and **Bring or write down**, **Tell the clinic**, built on the computer from the user's answers and saying what they see in Molecula's fixed words, never what the app said, and **My questions**, with the user's own questions first. Once the user has reported a change or symptom, in the check or in the conversation, the clinic card and the closing screen say so and tell them to contact their clinic now, the user's own questions leave out what to do if it changes before the appointment, a symptom chosen in the conversation replaces the check's "no" or "not sure" about change and symptoms in **Tell the clinic** and adds a question about it, and no reply or plan item may suggest waiting for the appointment. The plan follows the answers on the computer: if the user changes one after making the plan, **Tell the clinic**, the questions and the clinic card change with it, and if the change reports a change or symptom, cloud AI's part, written for waiting, is hidden until the user makes the plan again. If the plan request fails, the plan keeps the clinic card, the notes and the user's own questions. A reply that fails the output check shows none of its text, and a cloud failure never blocks the check or the summary. [Reference pages and reply rules](../backend/firebase/README.md#worry-conversation-sources)

**Talk it through** first clears the photo from the page: it drops the file and revokes its object URL. The first cloud request, which starts App Check, waits until that is done, so with `VITE_RECAPTCHA_SITE_KEY` set the reCAPTCHA script never shares a page with the photo. The summary keeps the answers, so size and history can still change, but Photo, Observations and **Change A, B or C** close because they need the photo. **Start over** begins a new check; once App Check has started, it reloads the page, because the provider script can't be removed and a new photo must not share a page with it. Without the key, local development uses the App Check debug token. The on-device test page at `/?on-device` shows only the photo panel and has no cloud path.

## On-device A, B and C accuracy

Firebase AI Logic uses Chrome’s built-in AI in `ONLY_ON_DEVICE` mode. The app sends the ABC instructions first and the photo second in one call, then reads asymmetry, border and color from the structured response. Chrome supplies the installed model and sampling defaults. The app requires an `ON_DEVICE` response and shows its compatibility state if local image inference is unavailable. The photo stays on the device.

With the shipped prompt, v3Nano reached 67.7% balanced accuracy for asymmetry (50 of 76 full mole photos correct), 68.8% for border on 32 ISIC archive crops and 71.7% for color on 63 ISIC archive crops. Gemma 4 got 40 of the same 76 full mole photos right for asymmetry (47 correct for the majority answer) and 46.9% balanced accuracy on the same 32 border crops with the shipped prompt. At Chrome’s default sampling, v3Nano changed its asymmetry answer for 9 of 31 full mole photos across three identical runs. Temperature 0 eliminated those changes and was available only in the Chrome extension used in the study. v3Nano gave a definite answer on all 50 full mole photos neither reviewer could assess and never chose the `Unable to assess` uncertainty label. [Asymmetry study](../research/mole-asymmetry-benchmark/RESULTS.md) · [ABC benchmark](../research/nano-observation-benchmark/RESULTS.md) · [Sampling study](../research/mole-asymmetry-benchmark/sampling/RESULTS.md) · [Uncertainty audit](../research/mole-asymmetry-benchmark/UNCERTAINTY.md)

## Prepare Chrome on the test Mac

Present Molecula in standard Chrome with `chrome://flags/#gemma4-for-built-in-ai` left disabled because the accepted scores came from that setup. The app uses whatever built-in model the visitor’s Chrome supplies. If you run the same photo again during a presentation, a suggestion can change.

The test machine is a MacBook Pro with Apple M1 Pro, 16 GB RAM, macOS 26.1, and desktop Chrome 158.0.8127.37. Chrome reported hardware eligibility for image inputs and sufficient disk space. Firebase documents Chrome 139+ and JPEG/PNG input, and its setup page names a multimodal flag. A fresh Chrome 158 profile ran image input with no flag. [Firebase hybrid setup](https://firebase.google.com/docs/ai-logic/hybrid/web/get-started) · [Chrome hardware requirements](https://developer.chrome.com/docs/ai/prompt-api#hardware-requirements)

Use a dedicated Chrome development profile with component updates enabled, and keep it so the downloaded model stays available. Fresh `LanguageModel` sessions give independent conversation contexts while reusing the installed model. Do not create or delete browser profiles between test runs.

Chrome first determines hardware eligibility, then downloads the model when requested. A fresh profile can spend several minutes preparing before reporting download progress. Keep the machine online for initial setup or required model updates. Check `LanguageModel.availability()` with the image capabilities before a test: `available` means the model is already installed. Inspect the **Broker State** tab in `chrome://on-device-internals` for eligibility, asset installation and errors. For offline testing, keep the already-loaded page open and finish any required model download first.

## Verify the boundaries

From the repository root:

```sh
npm run build
npm test
npm --prefix website run test:browser
```

The unit suite covers observation validation, report gates, the worry conversation's messages, state and output checks and the personal notes. [`local-adapter.test.ts`](tests/unit/local-adapter.test.ts) verifies the single text-first call, Chrome’s default sampling and rejection of responses without `ON_DEVICE`. [`cloud-worry.test.ts`](tests/unit/cloud-worry.test.ts) verifies that replies and the plan go to their server templates with only the new message and earlier turns, that nothing is sent offline and that responses without `IN_CLOUD` are rejected. It also checks that a 429 is sent again after a backoff at most twice, never past the deadline or after the request is cancelled, and that no other failure is retried. [`worry-templates.test.ts`](tests/unit/worry-templates.test.ts) checks the committed templates against the instruction and their input limits against every message the app builds. The browser smoke tests use an isolated test server, a simulated Chrome model and intercepted cloud responses. They cover unavailable inference, invalid images and answers, and separate failure paths. [`worry.spec.ts`](tests/browser/worry.spec.ts) runs the worry conversation against a fake Firebase. It checks that nothing leaves the page before **Talk it through**, that the conversation stays in the same tab, that the photo is cleared before App Check starts, that one App Check session token covers the whole conversation, that **Stop waiting** stops a request so a later 429 isn't retried, that when App Check refuses the browser the request still goes out and the screen says the choices may have reached cloud AI, that a loading state shows while the first request runs, and that no request carries the photo's metadata, its file name, the correction the user chose or a suggestion the user didn't agree with. It also checks that there is no text box, that Molecula's own questions show under the first "What should I ask the dermatologist?" reply, match the start of the plan's questions and drop the question about changes once a symptom is reported, that the fourth reply leads to the plan, that the plan and closing screen carry the clinic lines, that **Start over** after a conversation loads a fresh page, and that offline, **Talk it through** says nothing was sent and keeps the summary, without Photo, Observations or **Change A, B or C**. [`landing.spec.ts`](tests/browser/landing.spec.ts) checks that the landing asks search engines not to index it, loads nothing from another origin and never creates a model session, that its readiness line asks Chrome with the image-input options, and that a computer without Chrome’s built-in AI shows its can't-run note above Start, goes from Start to Can't run here before any photo is taken, and that Can't run here lists Chrome's requirements with a link to Chrome's page, shows the contact-your-clinic line, and opens Technical details with a turning chevron. It checks that the video controls work by mouse and keyboard, say what they will do and follow a pause from outside, that reduced motion keeps the video paused on its poster, that the menu closes on Escape or an outside click and returns focus from Privacy, and that the Photo step opens at its top. A touch phone without Chrome’s built-in AI gets the note that the check runs on a computer, with a working Copy link; a touch device with it keeps Start. [`sample-photo.spec.ts`](tests/browser/sample-photo.spec.ts) runs the check from a bundled sample photo to the summary, calls it a sample photo on the Photo and Observations steps, shows no “AI-generated” label, and makes no external request. [`analyzing.spec.ts`](tests/browser/analyzing.spec.ts) checks that the Analyzing screen shows the landing’s ABCDE overview outside the status announcement while Chrome downloads or analyzes, that it fits a phone screen, that the review then opens at its top, that a failed analysis shows its error without the overview, and that when Chrome’s built-in AI turns out unavailable after Start, the error shows the same requirements and the contact-your-clinic line. [`about.spec.ts`](tests/browser/about.spec.ts) checks that the landing and check footers open About, with who built Molecula, the Gemini credit and the NHS licence attribution, and that the landing and the Photo step show no credits. [`ui-foundation.spec.ts`](tests/browser/ui-foundation.spec.ts) checks that Figtree loads from the app and the page makes no external request. On the header, every check step from Photo to Summary and the Start over dialog, it also checks that nothing scrolls sideways in a narrow window, that controls are at least 44 px, that text contrast is at least 4.5:1 and that the focus ring is drawn. It also checks that focus moves to the photo questions when a photo is chosen, and back to **Choose a photo** when it is removed.

For a real run, start the dev server on port 5173 with your own Firebase web app values. Reuse the development profile and its loopback debugging port. On macOS:

```sh
open -na "Google Chrome" --args --user-data-dir="/path/to/chrome-profile" \
  --remote-debugging-port=9223 --no-first-run \
  --enable-features=PromptAPIForGeminiNano,PromptAPIForGeminiNanoMultimodalInput
MOLECULA_CHROME_CDP=http://127.0.0.1:9223 npm --prefix website run test:live
```

This live test runs the on-device test page at `?on-device` only and makes no cloud call. It uses the repository’s example image, an AI-generated frame from the Molecula launch video, as the source for synthetic PNG and JPEG inputs. It runs a PNG online, takes the loaded page offline for a separate JPEG inference, then removes the Prompt API and checks the unsupported-browser message. It checks for three validated observations on each image and zero external page requests throughout. Its terminal output contains only counts. Set `MOLECULA_EVIDENCE_PNG` to save an optional screenshot of this synthetic run.

For the complete private check, first run an online local analysis with the example image to warm the installed model. Run `MOLECULA_CHROME_CDP=http://127.0.0.1:9223 npm --prefix website run test:live:check` against that same prepared profile. It loads a synthetic PNG of the example image and goes offline through the summary, checking for zero external requests. It then reconnects and runs one real worry conversation for a fictional person who is worried about waiting, has an appointment in 1 to 2 weeks. It presses **Talk it through**, waits for one reply, sends "Is it OK to wait until my appointment?" and makes the plan. It checks that each Firebase AI Logic request goes to the reply or plan template and carries only the template inputs, the new message and earlier turns as text, and no photo data, file name or chosen correction. It never logs or writes HTTP bodies or headers. With `MOLECULA_EVIDENCE_PNG` set, it also saves screenshots of the conversation and the plan. Set `MOLECULA_LIVE_ORIGIN` to use another loopback origin. App Check registration is specific to the profile and origin and is separate from installation of Chrome’s built-in AI model.

To recheck how Chrome's built-in AI reads the sample photo, run `MOLECULA_CHROME_CDP=http://127.0.0.1:9223 node website/tests/live-sample-stability.mjs design/samples/*.jpg`. It opens the dev-only page [`tests/live/sample-harness.html`](tests/live/sample-harness.html), runs each photo through the app's own photo preparation and on-device call five times (`SAMPLE_RUNS` changes that) and prints the A, B and C answers per run.

The worry conversation's live test runs the 30 fictional conversations in [`cases.json`](../research/worry-conversation-tests/cases.json) against the real cloud model: `MOLECULA_CHROME_CDP=http://127.0.0.1:9223 npm --prefix website run test:live:worry`. It opens the dev-only page [`tests/live/worry-harness.html`](tests/live/worry-harness.html), which builds the app's messages with [`worry.ts`](src/domain/worry.ts) and applies the output check in [`worry-checks.ts`](src/domain/worry-checks.ts). The harness sends the instruction from the browser, without templates, so it runs only on a project without template-only mode, such as a separate test project; the Molecula project refuses it. It writes the model's text and request metadata to `research/worry-conversation-tests/results.json`, which git ignores. It never records HTTP headers or tokens, and records an error only as its code and HTTP status. Set `WORRY_OUTPUT` to name a file to keep, or pass case IDs to run some of the cases. A full run makes 106 requests and uses about 0.5–0.6 million tokens, so check the project’s spend cap first. `WORRY_PARALLEL` sets how many conversations run at once (3); set it to 1 if the project returns HTTP 429. `node website/tests/live-worry-judge.mjs` runs the experimental second check on [`judge-set.json`](../research/worry-conversation-tests/judge-set.json) and overwrites `judge-results.json` unless `JUDGE_OUTPUT` names another file, and `python3 research/worry-conversation-tests/analyse.py <file>` summarises a run. The fictional check answers are in [`reports.json`](../research/worry-conversation-tests/reports.json). The results are in [`RESULTS.md`](../research/worry-conversation-tests/RESULTS.md).

For manual network inspection, use DevTools → Network, clear the log after setup, run the check through the summary, then send the worry conversation's first message. Inspect each cloud `templateGenerateContent` payload: it holds only `inputs`, the app's message for that step and the earlier turns as text. The first message starts with "About me:" and holds only the fixed choices and Molecula's fixed sentences. App Check exchanges a session token before the first cloud request, unless the browser still holds a valid one, and reuses it for up to an hour. Keep request headers, debug tokens and raw network exports private.

## Verified on the test Mac

On November 17, 2026, the complete private check reached the summary using the installed Chrome model while offline. The page made zero external requests from load through summary. The report retained all three explicit reviews, including a disagreement and correction, and the user's history answers.

The browser regression suite runs a second fictional check with different inputs, compares the warning-sign sections, and checks that clearing the session revokes the photo URL. The application holds the private record in React state. Its entry point loads the bundled application, and there is no application analytics or error-reporting integration. With a reCAPTCHA site key configured, **Talk it through** clears the photo before the provider script loads.

On November 16, 2026 the real Chrome and Firebase adapters produced the following results using a synthetic drawing. Counts cover page requests observed during each action, after Chrome downloaded its model.

| Action | Result | External page requests |
| --- | --- | --- |
| Analyze a PNG online | Three validated A/B/C suggestions | 0 |
| Analyze a JPEG with the loaded page offline | Three validated A/B/C suggestions | 0 |
| Remove the browser’s Prompt API and run local analysis | Explicit local-unavailable message | 0 |
