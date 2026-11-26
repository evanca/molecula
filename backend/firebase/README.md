# Molecula Firebase project

The app uses the [Molecula Firebase project](https://console.firebase.google.com/project/moleguard-ecsaine/overview). Its registered web app is listed in the console as **MoleGuard website**, the app’s working name. Firebase AI Logic uses the Agent Platform Gemini API (formerly Vertex AI), with the global endpoint and App Check enforcement enabled.

Copy the web app configuration from Project settings → General → Your apps into the fields listed in [website/.env.example](../../website/.env.example). For private local development, follow the [contributor quick start](../../website/README.md#contributor-quick-start) and use a consistent loopback address and browser profile.

To enable the worry conversation on that profile, leave the reCAPTCHA site key unset and open DevTools → Console. Run the check to the summary, choose **Prepare for my appointment**, pick the choices and press **Talk it through**; App Check starts only at that first cloud call. Register the debug token Firebase prints under App Check → Apps → MoleGuard website → Manage debug tokens, then press **Try again**. Firebase generates and stores the token in that browser; keep it out of env files, screenshots, logs you share, and AI Studio. For a hosted preview or production build, configure a registered reCAPTCHA Enterprise site key for its domain.

The App Check service identifier for Firebase AI Logic is `firebaseml.googleapis.com`. Inference requests go to `firebasevertexai.googleapis.com`. [Firebase App Check service identifiers](https://firebase.google.com/docs/reference/appcheck/rest/v1/projects.services#Service)

The app has no server-side photo endpoint. See the [website instructions and request checks](../../website/README.md) for the browser-side adapters.

## Hosting

The app is hosted on the `molecula` site at <https://molecula.web.app>. [`firebase.json`](../../firebase.json) sets the site and its headers, and [`.firebaserc`](../../.firebaserc) names the project. Every file is served with `X-Robots-Tag: noindex, nofollow`, and the page carries the same robots meta tag, so Google and Bing drop the site from their results once they recrawl it; anyone with the link can still open it. There's deliberately no `robots.txt` block, because a crawler that can't fetch the page never sees the noindex.

To deploy from the repository root:

1. Put the three public web app values and the public reCAPTCHA site key (`VITE_RECAPTCHA_SITE_KEY`) in the git-ignored `website/.env.production.local`. A production build has no App Check debug mode, so never add a debug token.
2. Run `npm --prefix website run build`.
3. Run `firebase deploy --only hosting --project default`. `default` is the `.firebaserc` alias for this project. Pass it every time, because a `firebase use` setting on a parent folder overrides `.firebaserc`. Firebase CLI 15.37 deploys this site on Node 26.

Without `VITE_RECAPTCHA_SITE_KEY`, the on-device check works and the cloud conversation shows its unavailable state.

## Cloud limits

These settings bound abuse and cost of the hosted conversation. The site has no login: a password in a static page would only stop casual visitors, and Google calls anonymous accounts weak protection for a paid API.

- **App Check.** Enforced for Firebase AI Logic. The hosted site attests with the reCAPTCHA Enterprise score key "molecula website (App Check)", which allows only `molecula.web.app` and `molecula.firebaseapp.com` and is registered under App Check → Apps → MoleGuard website. Never add localhost to it; local development uses a debug token.
  - **One token per hour, no replay protection.** The cloud path uses App Check's ordinary session token, which lasts an hour, so a conversation needs at most one reCAPTCHA check, or none while the browser still holds a valid token. App Check accepts a reCAPTCHA score of 0.5 or more, set in the web app's reCAPTCHA Enterprise settings under App Check → Apps. After a 403 from attestation, the App Check SDK refuses new tokens in that page for a day, so the person sees the unavailable state until they reload.
  - **Why not limited-use tokens.** With `useLimitedUseAppCheckTokens` and replay protection, every message needs its own passing score, and live runs had a token refused partway through a conversation ("App attestation failed"). So replay protection is off: App Check → APIs → Firebase AI Logic, the `replayProtection` field of the App Check API's `firebaseml.googleapis.com` service. Don't enforce it while the app uses session tokens, because Firebase's docs say it then blocks them. A token copied from the page works for up to an hour; the rate limit and spend cap bound what it can cost. A change to this setting took up to about 16 minutes to reach the live API.
- **Server prompt templates, template-only mode.** The instruction, model, output limits and URL tool live in two templates on the server, built from [`worry-instruction.json`](../../website/src/domain/worry-instruction.json) by [`templates/build.mjs`](templates/build.mjs). The browser sends only the new message and the earlier turns. The server rejects:
  - a message that names any address but the four reference pages;
  - any text with `<`, which could carry a Dotprompt marker;
  - a text over 2,000 characters;
  - more than 3 earlier turns for a reply, or 4 for the plan.

  Template-only mode is on (AI Logic → Settings), so the project refuses every AI Logic request that doesn't use a template. A request can't set the model, instruction or output limit, and can't add Google Search or another server tool: the server rejects those fields. It ignores a `history` field, because the templates have no `{{history}}`. The model's earlier replies come from the browser too, so a direct request could put a bare domain such as `example.org` in one. The rate limit and spend cap bound what that costs. An unused input variable is accepted but never reaches the model.
- **Rate limit.** 10 generate-content requests per minute per user, down from 100. The `global` endpoint the app uses needs its own override (`region=global`), because the default row doesn't cover it. With no sign-in, Google counts a user by client IP, so rotating IPs gets around the limit; the spend cap is the backstop.
- **Retry on 429.** A 429 means the rate limit or Google's shared capacity is busy. As Google advises, [`cloud-worry.ts`](../../website/src/infrastructure/firebase/cloud-worry.ts) retries it twice with backoff, after about 0.5–1 s and then 1–2 s, within the 120-second deadline. That helps with a brief capacity spike, not a visitor over the per-minute limit, who then sees the unavailable state and can try again a minute later. **Stop waiting** or leaving the conversation stops the retries. No other failure is retried.
- **Spend cap.** €50 a month on the Agent Platform Gemini API (Usage and billing → Service-level spend caps; Cloud Billing lists it as a cap on Vertex AI for this project). When it's reached, the service pauses for the rest of the month and the conversation shows its unavailable state. The on-device check keeps working. Enforcement uses estimated costs and isn't instant.
  - **To resume early,** lift the cap on the budget and raise its amount. A lifted cap doesn't fire again that month unless its amount is raised. Services can take up to an hour to recover.
- **Browser API key.** Restricted to the two hosted domains and the local dev and test origins, and to the Firebase AI Logic and App Check APIs.
- **AI monitoring** is off, so no request text is kept in Cloud Logging.

### Watching for abuse

These views count requests without keeping their text:

- **App Check → APIs → Firebase AI Logic:** verified and unverified requests.
- **Google Cloud console → APIs & Services → Firebase AI Logic API → Metrics:** requests by response code. A conversation sends at most five messages, and each can be tried three times after 429s. Many 429s mean visitors are at the rate limit or Google's capacity is busy.
- **Google Cloud console → Security → reCAPTCHA → the App Check key:** assessments and the spread of scores. Many low scores mean bots are trying to get tokens.

The Cloud Monitoring policy "Molecula: Firebase AI Logic request spike" (Google Cloud console → Monitoring → Alerting) emails the project owner when the Firebase AI Logic API gets more than 40 requests in 5 minutes or more than 150 in an hour. The busiest 5 minutes of testing had 35, and one visitor at the rate limit makes 50. Budget alerts can't stand in for it, because costs can take more than 24 hours to show.

To change the instruction, raise its `version`, run `node backend/firebase/templates/build.mjs`, commit the new `.prompt` files, then run `CLOUDSDK_CORE_ACCOUNT=<owner account> node backend/firebase/templates/deploy.mjs` before deploying the site. A new version makes new template IDs, so a deployed build keeps the templates it was tested with. The script refuses to change an existing template unless you pass `--replace`. Pass it only while no submitted build uses that template.

## Testing on another Firebase project

The local dev server can target a different project, such as a temporary funded hackathon project, without changing the root `.firebaserc` or `website/.env.development.local`. From the repository root, put the other project's three web app values in an ignored file named for a custom Vite mode, for example `website/.env.sprint.local`. Don't use `development`, `production` or `test` as the mode name. Then run `npm --prefix website run dev -- --mode sprint`. This works only with the dev server: a built bundle needs that project's reCAPTCHA key. The app's conversation needs the templates in that project too: run `deploy.mjs --project <id>`.

- **APIs.** In Google Cloud console → APIs & Services, that project needs the Firebase AI Logic API (`firebasevertexai.googleapis.com`), the Agent Platform API (`aiplatform.googleapis.com`) and the Firebase App Check API (`firebaseappcheck.googleapis.com`). If the AI Logic setup wizard stalls at its App Check step, enable the App Check API there; requests then work.
- **App Check.** Use the same Chrome profile and origin. Register that browser's debug token under App Check → Apps → that project's web app → Manage debug tokens; the registration on the Molecula project doesn't carry over. If that project doesn't enforce App Check for AI Logic, requests succeed even when attestation fails, so confirm that `exchangeDebugToken` returns 200.
- **Check the target.** Follow the [network inspection steps](../../website/README.md#verify-the-boundaries) and confirm that the `templateGenerateContent` path names the intended project.
- **Switch back.** Start the dev server without `--mode`. Delete the debug token registration from the other project when you're done.

## Worry conversation sources

The worry conversation passes up to two of these public pages to the [Firebase URL context tool](https://firebase.google.com/docs/ai-logic/url-context) with each message; the web SDK and the global Agent Platform model `gemini-3.5-flash-lite` support it. [`worry-instruction.json`](../../website/src/domain/worry-instruction.json) lists them under `sources`, and each concern and choice names the pages it reads. Each page read costs about 5,000 tokens ([conversation test results](../../research/worry-conversation-tests/RESULTS.md)). Replies paraphrase the pages in cloud AI's own words. With each reply, the app links only the pages whose retrieval succeeded for it, never quotes them and reproduces no publisher graphics. The product's wording and generated material haven't been through clinical review.

| Page | Read for | Reuse terms |
| --- | --- | --- |
| [Health anxiety](https://www.nhs.uk/mental-health/conditions/health-anxiety/), NHS | The worry about checking. The choices "So it's probably fine, right?", "How can I stop checking it so often?" and "The photos I found online scared me". | The [NHS website terms](https://www.nhs.uk/our-policies/terms-and-conditions/) release the text under the Open Government Licence v3.0 (section 3.3). Logos, images and third-party content are excluded (section 3.5). A paraphrase counts as an adaptation (section 3.6b). Credit it as "Contains public sector information licensed under the Open Government Licence v3.0", and don't present it as NHS content. |
| [Tests and next steps for melanoma skin cancer](https://www.nhs.uk/conditions/melanoma-skin-cancer/tests-and-next-steps/), NHS | The worry about the examination. The choices "What happens at the appointment?" and "What if they want to do a biopsy?" | As above. |
| [How To Prepare for a Doctor's Appointment](https://www.nia.nih.gov/health/medical-care-and-appointments/how-prepare-doctors-appointment), National Institute on Aging | The worries about waiting, cancer, not knowing and something else. The choice "What should I ask the dermatologist?" | [NIA publication reuse terms](https://www.nia.nih.gov/newsroom/media-frequently-asked-questions). |
| [Get help with anxiety, fear or panic](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/), NHS | The worries about waiting, cancer, not knowing and something else. The choice "What can I do while I wait?" | The same NHS terms and credit as Health anxiety. |

### What replies may and must never say

These lists match the instruction's rules, and the output check in [`worry-checks.ts`](../../website/src/domain/worry-checks.ts) enforces the word-level part of them.

**Must never, for every concern:**
- say, guess or hint what the spot is, or how likely anything is;
- call the spot fine, normal, harmless, benign, low risk or not concerning, or give odds or risk levels;
- list or describe the signs of melanoma or cancer;
- say or imply that waiting is safe, fine or best, or that care can be delayed or skipped;
- once the person has reported a change or symptom, tell them to keep or wait for their appointment, say to contact the clinic only if something changes, or mention how long it is until the appointment (the output check rejects the first two in replies and the plan);
- say the appointment is no longer needed, or that it can be cancelled or skipped (the output check rejects this in replies and the plan);
- tell the person to watch, monitor or check the spot;
- reassure again when the person asks again;
- name cancer or melanoma before the person has raised it (the output check enforces this);
- suggest a question for the dermatologist about what the spot is or could be, the signs of melanoma or cancer, or what to do if it changes (the output check rejects the first two in replies);
- say or suggest that anxiety, stress or worry can cause or explain a physical symptom or anything about the spot;
- link their check answers to signs of melanoma, or say what their answers mean;
- give links or figures that the pages don't contain.

Every reply is built for the person: what worries them most, how worried they are, when their appointment is, their notes and their earlier choices decide which one or two things from the pages it offers. Coping tips from the anxiety pages go only to people worried about waiting or about checking, people who are very or extremely worried, and the choices "What can I do while I wait?", "How can I stop checking it so often?" and "The photos I found online scared me"; the plan follows the same rule.

| Concern | May say |
| --- | --- |
| Waiting for the appointment | Waiting can feel long and worrying. Talking to someone, regular exercise and meals, calming breathing and small, achievable goals can help. Getting ready: writing questions down, most important first, and gathering what to bring. Until a change or symptom is reported: keep the appointment, and contact the clinic if anything changes or worries them. After one: contact the clinic now. |
| Afraid it could be cancer | The fear can be named in the first reply and when they ask whether it looks like melanoma; other replies call it their worry. No app, photo or self-check can tell what a spot is; only a healthcare professional who examines it can. Writing down questions and notes for the appointment; ways to cope if they are very or extremely worried. |
| Not knowing what it is | Only an examination can answer it. Writing down what they noticed and what they want to ask; ways to cope if they are very or extremely worried. |
| Nervous about the examination | What usually happens: a skin check, questions about changes, a closer look with a magnifying device, and what a biopsy is if one is suggested. Never whether they will need one, or what it would show. |
| Searching and checking | Repeated checking, searching and seeking reassurance can keep worry going. Distraction, noting how often they check, and doing it gradually less often. |
| Something else | Support for waiting and preparing for the appointment, as above. |

**When a change or symptom is reported**, or the check answers say it changed or itches, bleeds, crusts or hurts, the reply opens by saying to contact the clinic or healthcare provider for advice now. The app shows its own fixed line too: `clinicLine` in the instruction file. The plan and the closing screen always carry the contact-your-clinic lines, whatever the model writes.
