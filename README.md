# Molecula

**AI sees. You decide.**

You notice a new spot, and your dermatology appointment is two weeks away. Molecula turns that wait from anxious searching into informed preparation: a private check of the photo on your own computer, then a conversation about what worries you that ends in a plan for the appointment.

**Live at <https://molecula.web.app>** (desktop Chrome). Built with Firebase AI Logic for [#BuildHybridAI 2026](https://firebasehybridaihackathon.devpost.com/).

![On your computer: Chrome's built-in AI suggests what it sees in the photo, and the person agrees, corrects or marks each one unsure](design/screenshots/on-device-review.png)

| In the cloud, without the photo | Your plan for the appointment |
| --- | --- |
| ![Gemini answers the worry the person chose and links the health pages it read](design/screenshots/cloud-reply.png) | ![The plan: when to contact the clinic, what to do while waiting and what to tell the clinic](design/screenshots/plan.png) |

## One sensitive task, split by privacy

Hybrid inference usually means on-device first, with the cloud as a fallback. Molecula splits a single health task so the private part never leaves the device:

- **The photo stays on your computer.** Chrome's built-in AI reads it through Firebase AI Logic in `ONLY_ON_DEVICE` mode, with no cloud fallback. A response schema limits its answers for asymmetry, border and colour to fixed phrases such as "Edge appears uneven". Once Chrome has its model, the check runs with the Wi-Fi off.
- **Only your choices reach the cloud.** Gemini (`gemini-3.5-flash-lite`) receives what worries you, how worried you are, when your appointment is and your A–E answers as Molecula's own fixed sentences. Never the photo, never free text. It reads trusted health pages with the URL context tool, links them under each reply, and ends with a plan: what to tell the clinic and what to ask.
- **The cloud side is locked down.** Server prompt templates in template-only mode keep the model and the instruction on the server, App Check with reCAPTCHA Enterprise guards every request, a rate limit and a spend cap bound abuse, and an output check hides any reply that names what the spot is, gives odds or calls waiting safe.

## What a check looks like

1. **Photo.** Take or choose one photo (JPEG, PNG or iPhone HEIC, converted in the browser). Two quick questions confirm that one spot is in frame and in focus.
2. **On-device suggestions.** Chrome's built-in AI suggests what it sees for **A** asymmetry, **B** border and **C** colour.
3. **You review every suggestion.** For each one: *Yes, I agree*, *No, I'd correct it* or *I'm not sure*. Nothing is auto-accepted, and the summary keeps the AI's line and your answer side by side, labelled AI and You.
4. **D and E from you.** Whether the spot is larger than 6 mm, and whether it's new, has changed or has symptoms, all answered locally.
5. **Summary.** Your ABCDE record with the general warning signs that mean seeing a dermatologist.
6. **Prepare for my appointment.** Pick what worries you most, how worried you are and when your appointment is, then pick each next question from a menu for up to four replies. You leave with a plan for the appointment.
7. **Delete everything.** On the closing screen, **Delete everything** and **Delete now** clear the check, the conversation and the plan. Nothing is stored between sessions.

## Where Firebase AI Logic runs

| What | Where |
| --- | --- |
| On-device photo check: `getGenerativeModel` with `InferenceMode.ONLY_ON_DEVICE` | [`local-mole-analyzer.ts`](website/src/infrastructure/firebase/local-mole-analyzer.ts#L99) |
| Cloud conversation and plan: `getTemplateGenerativeModel` with server prompt templates | [`cloud-worry.ts`](website/src/infrastructure/firebase/cloud-worry.ts#L61) |
| Firebase app, App Check with reCAPTCHA Enterprise, and `getAI` | [`config.ts`](website/src/infrastructure/firebase/config.ts#L33) |
| Server prompt templates, model and request limits | [`backend/firebase/`](backend/firebase/README.md#cloud-limits) |

```text
Desktop Chrome, one check
  |
  +-- Photo of one spot
  |     +-- Firebase AI Logic, ONLY_ON_DEVICE, Chrome's built-in AI
  |           +-- A, B, C suggestions --> the person reviews each one
  +-- Size (D) and changes (E), answered in the browser
  |     +-- Summary: AI and You kept apart
  |
  +-- "Talk it through" (opt-in, after the summary)
        +-- Fixed choices and fixed sentences only, never the photo
        +-- Firebase AI Logic, server prompt template, Gemini + URL context
              +-- Output check, up to 4 replies, then a plan for the appointment
```

## Privacy by construction

- Nothing leaves the page before you press **Talk it through**, apart from Chrome's own model download. A new Chrome 158 profile with no flags made **0 external requests from page load to summary** on the hosted site.
- **Talk it through** clears the photo and releases its URL before the first cloud request, so App Check's provider never shares a page with the photo.
- The conversation has no text box. Its inputs are menu choices and Molecula's fixed sentences, which quote an A/B/C suggestion only when you agreed with it.
- No account, no history, no tracking. Health information lives in tab memory and is gone with **Delete everything** or a reload.

## Safe by design

Molecula never says a spot is safe, benign or cancer-free, never gives a personal risk figure, and never says an appointment can be skipped. The cloud instruction went through 27 versions, tested against real Gemini on 30 scripted conversations and then on the hosted site ([results](research/worry-conversation-tests/RESULTS.md)). The output check enforces the same rules in code, and the summary, the plan, the closing screen and the can't-run screen always show Molecula's own contact-your-clinic lines.

Before choosing what the on-device model may say, Molecula's A, B and C prompts were benchmarked on public dermatology datasets (ISIC 2024 and PAD-UFES-20). Those measurements are why the model answers in fixed phrases and why the person reviews every suggestion ([accuracy summary](website/README.md#on-device-a-b-and-c-accuracy), [all studies](research/README.md)).

> [!IMPORTANT]
> Molecula is an educational self-check, not medical advice and not a substitute for a dermatologist. Seek professional advice for any new, changing, bleeding, itching or painful spot, and don't delay care because of an app.

## Try it

1. Open <https://molecula.web.app> in desktop Chrome; we tested Chrome 158 with no flags. Chrome's built-in AI needs Windows 10 or 11, macOS 13 or later, Linux or a Chromebook Plus, at least 22 GB of free storage, a GPU with more than 4 GB of memory or 16 GB of RAM and 4 CPU cores, and an unmetered connection for the one-time download.
2. Press **Start a private check**, then **Use the hand sample** (an AI-generated image).
3. On the first check, Chrome downloads its built-in AI once (about 4 GB, about 9 minutes in our test). Keep the tab open until the suggestions appear.
4. Review A, B and C, answer the size and history questions, and read your summary.
5. Press **Prepare for my appointment**, then **Talk it through**, and finish with **Make my plan**.

On a computer that can't run Chrome's built-in AI, Molecula says so and lists what Chrome needs. It never sends the photo to the cloud instead.

## Run it locally

```bash
npm ci
cp website/.env.example website/.env.development.local
npm --prefix website run dev            # http://127.0.0.1:5173
npm run lint && npm test                # TypeScript and 240 unit tests
npm --prefix website run test:browser   # 45 Playwright tests: flow, accessibility, network boundaries
```

The tests need no Firebase project: they use a simulated on-device model and a fake cloud.

**On-device check.** Runs in desktop Chrome with its built-in AI. Placeholder values in `website/.env.development.local` are enough, because this path never calls the network.

**Cloud conversation.** Needs your own Firebase project with Firebase AI Logic on the Agent Platform Gemini API:

1. Paste your web app's config (Project settings → General → Your apps) into `website/.env.development.local` as `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_APP_ID` and `VITE_FIREBASE_API_KEY`. Leave `VITE_RECAPTCHA_SITE_KEY` empty for local runs.
2. Deploy the server prompt templates: `node backend/firebase/templates/deploy.mjs --project <your-project-id>` (needs `gcloud` signed in as a project owner).
3. Run the check to **Talk it through** once, copy the App Check debug token Firebase prints in DevTools → Console, and register it under App Check → Apps → your web app → Manage debug tokens. Then press **Try again**.

More detail is in [the website README](website/README.md#contributor-quick-start) and [the Firebase setup](backend/firebase/README.md).

## Repository layout

| Path | What's there |
| --- | --- |
| [`website/`](website/) | React and TypeScript app: `domain/` for the review, conversation rules and output checks; `application/` for the use cases; `infrastructure/firebase/` for the on-device and cloud adapters; `tests/` for unit and browser tests |
| [`backend/firebase/`](backend/firebase/) | Server prompt templates, App Check and cloud limits |
| [`research/`](research/README.md) | The studies behind the on-device prompts and the cloud instruction |
| [`ui/`](ui/README.md), [`design/`](design/) | Wireframes, logos, illustrations and screenshots |

## Licence

[Apache License 2.0](LICENSE). Dataset sources and their licences are listed in [CREDITS.md](CREDITS.md).
