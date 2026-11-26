# UX audit of the private ABCDE check

Audit for #35. It asks whether a first-time user can tell what to do next, recover from a mistake, and see which parts of the summary came from the AI, the ruler and their own answers.

The audit's proposed redesigns are listed in [Proposed screens](#proposed-screens).

## What was tested

| | |
| --- | --- |
| Commit | `d4412bf3649098becc0f05d04de8423d961f8b68` (`main`, 17 November 2026) |
| Browser | Google Chrome 158.0.8127.37, headless, driven by Playwright 1.65.1 |
| System | macOS 26.1 (25B78), MacBook Pro |
| Viewports | 1440 × 900 desktop; 720 × 900, half of a laptop screen; 500 × 900, the narrowest desktop Chrome window. Device pixel ratio 1. |
| Server | `vite` dev server from this commit on `127.0.0.1:5180` |
| Photo | The fictional hand and ruler, 1448 × 1086 |
| Inputs | A agreed. B disagreed, with the correction “The drawn edge looks uneven”. C not sure. Ruler marks on 0 and 1 cm, distance 10 mm, edges on the spot. Every E answer “Not sure”. |
| On-device AI | The repository's simulated `LanguageModel`, with the same answers as the browser tests: “Sides appear similar”, “Edge appears even”, “Cannot assess from this image”. It made the loading, download, error and timeout states repeatable. |
| Cloud education | Firebase requests were intercepted. The fixture answer covered the answer state, an aborted request covered the error state, and the missing source metadata covered the failed-reference state. |

Every screenshot listed below was opened and inspected with vision. Keyboard order, focus visibility, dialog focus and live regions were checked by pressing keys in the page and reading `document.activeElement`. Contrast was computed from the computed styles, including the opacity of disabled buttons.

### Not tested, and why

- **Real Gemini Nano text and timing.** The simulated model made each state repeatable. The machine was also under heavy load from other processes, so timings would have meant little. The real model was verified on 17 November 2026 ([website README](../../website/README.md#verified-on-the-test-mac)).
- **A live camera preview.** Headless Chrome's fake camera produced no frames, so the open-camera state showed an empty box with a disabled “Take photo”. Only the blocked-camera state is in this audit.
- **A successful reference-assisted answer with its source link.** The intercepted response had no URL-context metadata, so only the failure state appeared.
- **Screen-reader speech.** No VoiceOver session was run. Names, roles, focus and live regions were checked in the DOM instead.
- **Reflow at 320 CSS px and 200% zoom.** The narrowest window tested was 500 px.
- **The `?education` window** used when a reCAPTCHA key is configured.
- **Real photos of skin.** Only the fictional drawing was used.

## Verdict

A first-time user can get through photo, review and questions with little help, but two areas fail the audit question.

1. **Measuring D fails.** It asks the user to calibrate: pick a mark, place two ruler pins, type the distance between them, confirm, pick another mark, place two edge pins, confirm. It has hidden modes. Clicking the spot after placing the ruler pins silently moves ruler pin 2 onto the spot. The pins cover the ticks and the spot they mark, and with a keyboard the method can't really be used. The owner's verdict that marking the ruler and typing millimetres feels odd is supported by every screenshot of this step. It needs a new interaction, not polish.
2. **The A, B and C review keeps the AI's words and the user's apart, but only just.** The AI box is labelled. The user's correction sits in a box labelled “Optional correction”, in the same blue family, with no “you” in it. When the AI could not assess C, the user is asked to agree or disagree with “Cannot assess from this image”. The photo is too small to compare against, and in a narrow window it scrolls out of view.

The cloud education dialog does disclose what is sent before the request button, which passes the issue's check. Error messages for the on-device AI and the cloud are written for developers. Several fixes are already drawn in the approved wireframes and only need building.

## Findings

Severity follows Nielsen's 0–4 scale: 4 blocks the task or produces a wrong record, 3 is a major problem, 2 is minor, 1 is cosmetic. “Heuristic” uses [Nielsen's ten heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) (H1–H10) and [WCAG 2.2](https://www.w3.org/TR/WCAG22/) success criteria.

### Severity 4

**F1 · Measurement · photo surface while “Ruler mark 2” is selected.**
*Task:* measure the spot after marking the ruler. *Observed:* after two clicks placed the ruler marks, the next click on the spot moved ruler mark 2 onto the spot, with no message (20). The photo never shows which mark the next click or arrow key will move. Ruler and edge marks are both numbered 1 and 2. *Heuristic:* H5 error prevention, H1 visibility of system status. *Impact:* a wrong or impossible scale, and the user can't see why. *Improvement:* remove the pins and read the ruler ([proposed](#proposed-screens)). As a stopgap, a click elsewhere should never move a placed mark. *Retest:* place two ruler marks, then click the spot. The marks must not move.

**F2 · Measurement · the whole calibrate-then-mark method.**
*Task:* find out how wide the spot is. *Observed:* four marks, a typed distance, two confirm buttons and a mode switch (18, 22). The instructions use “calibrate”, “ticks” and “image pixel”. With both marks placed and only the distance missing, the message says “Use distinct ticks at least 8 image pixels apart” (19), which blames the wrong thing. Nobody measures a spot this way with a real ruler. *Heuristic:* H2 match with the real world, H8 minimalist design, H6 recognition over recall. *Impact:* slow and error-prone, and the owner called it a bad experience. *Improvement:* adopt [option C](#measuring-d-three-options), reading the ruler. *Retest:* five first-time participants measure the fixture without help; success is a reading within 1 mm.

### Severity 3

**F3 · Measurement · pins at 1× and 3×.**
*Task:* check that the marks sit on the right ticks and edges. *Observed:* at 1× the 18 px pins cover the 0 and 1 cm ticks and the whole spot (22, 720 px, 500 px). The orange edge pin against the brown spot is about 1.5:1. Changing zoom resets the view to the top left, so the spot has to be found again inside a scroll box (24). *Heuristic:* H1, WCAG 1.4.11 non-text contrast. *Improvement:* the proposed screen has no pins, and a click zooms in centred on the spot. *Retest:* at 1× and 3× the whole spot and the ticks under it stay visible.

**F4 · Measurement · keyboard and screen reader.**
*Task:* measure without a mouse. *Observed:* the first arrow key places a mark at the centre of the photo, near 4 cm (k3). Reaching 0 cm takes about 38 presses of Shift + arrow. There is no live region, so neither the mark's position nor the estimate is announced. *Heuristic:* WCAG 2.1.1 keyboard (technically met, practically not), 4.1.3 status messages. *Improvement:* the proposed sizes are one radio group with arrow-key selection, and zoom and pan have buttons. *Retest:* finish D with only a keyboard, and hear the chosen size announced.

**F5 · Measurement · “Ruler missing or unreadable”.**
*Task:* say the ruler can't be read, or recover from clicking that by mistake. *Observed:* one click disables “Confirm ruler scale” for good, and the only exit is “Retake photo” (25). There is no undo and no way to go on without D. *Heuristic:* H3 user control and freedom, H9 help users recover from errors. *Improvement:* an “I can't tell from this photo” choice that can be changed, recorded as D not measured. This is a product decision for the owner ([states board](#proposed-screens), panel B). *Retest:* choose “I can't tell”, then pick a size instead, then continue.

**F6 · Observations · photo beside the suggestions.**
*Task:* compare each suggestion with the photo. *Observed:* the whole photo is shown 330 px wide, so the spot is about 8 px across, with no zoom (15). At 500 px the photo sits above all three cards and is out of view while reviewing C (500 px). *Heuristic:* H6 recognition rather than recall. *Improvement:* build the approved Observations board's zoomed crop of the spot, and keep it in view in a narrow window. *Retest:* at 1440 and 500 px, while reviewing C, the spot is at least 120 px wide without scrolling.

**F7 · Observations · a “Cannot assess” suggestion.**
*Task:* review C when the AI couldn't assess it. *Observed:* the card asks “Does this match what you see for C (Color)?” with Agree, Disagree / Correct and Not sure, about “Cannot assess from this image” (17). Agreeing with it records nothing about the spot. *Heuristic:* H2, H5. *Improvement:* ask the user to describe C, as in the approved “AI couldn't assess C” state and the proposed review board, panel B. *Retest:* with C unassessable, the card offers only the user's own descriptions.

**F8 · Observations · focus on a selected choice.**
*Task:* review A, B and C with the keyboard. *Observed:* the 3 px focus ring is #1A56B0 drawn on the #2D60A7 selected chip, a contrast of 1.11:1, and it can barely be seen (k1). *Heuristic:* WCAG 2.4.7 focus visible, 1.4.11. *Improvement:* draw the ring outside the chip in ink #1B1B1F with an offset. That is 17:1 against the card and 3.1:1 against the blue chip. *Retest:* Tab to a selected choice and see a ring of at least 3:1 against both.

**F9 · Start over dialog · initial focus.**
*Task:* open Start over and decide. *Observed:* focus lands on “Clear and start over”, the blue primary button (k4, 35). One Enter clears the whole check. Escape correctly returns focus to the Start over button. *Heuristic:* H5. *Improvement:* focus “Keep this check”, make clearing the secondary action, and say that a cleared check can't be recovered. *Retest:* open the dialog with the keyboard and press Enter. The check is kept.

**F10 · Observations · on-device AI errors.**
*Task:* recover when the local model isn't available, fails or times out. *Observed:* the messages read “Check Chrome's Prompt API and multimodal model setup” (09), “Check chrome://on-device-internals for model download status” (10) and “use a smaller JPEG or PNG image” (11b). They appear as small plain text under the unchanged “Analyze photo locally” button. Nothing lets the user finish the check without the AI. *Heuristic:* H9, H2. *Improvement:* build the approved On-device AI and Observations review states, with plain words, “Try again”, and “Describe A, B and C yourself”. *Retest:* with the model unavailable, the user still reaches the summary.

**F11 · Photo · quality questions after a “no”.**
*Task:* confirm the photo, or fix a wrong answer. *Observed:* one problem answer disables all six radio buttons. The retake hint is small grey text, and the only exit is “Remove photo” at the top (05). *Heuristic:* H3, H9. *Improvement:* keep the answers changeable and put a “Retake photo” button next to the hint, or build the approved Photo check board, where Gemini Nano checks the photo and the user confirms only that the ruler lies flat. *Retest:* answer “no”, then change it to “yes” without choosing the photo again.

**F12 · Start and Summary · wording about seeing a professional.**
*Task:* read the limits of the check. *Observed:* the start notice ends “If a spot concerns you, see a healthcare professional” (01). The summary ends “If a spot worries you, contact your healthcare professional or find a dermatologist”, with a link in default browser blue (28). The project premise is that Molecula never tells a person to see a doctor, or not to. The Privacy dialog already uses the neutral “a healthcare professional can examine it” (34). *Heuristic:* product constraint. Legal review #25 and clinical review #26 are pending. *Improvement:* use the neutral sentence in both places and colour the link #1A56B0. Send the fixed warning-sign list to #26 unchanged. *Retest:* no sentence in the check tells the reader to see or contact a professional.

### Severity 2

**F13 · Measurement and Summary · precision of D.** “About 4.6 mm across” suggests a tenth-of-a-millimetre accuracy from a method that is good to about a millimetre (22, 28). *Heuristic:* H2. *Improvement:* whole millimetres, “Read by you”. *Retest:* the summary shows a whole number and its source.

**F14 · Observations · who said what.** The issue asks whether a reader can tell who said each line. On the review cards the AI box is labelled “AI suggestion”, but the user's correction sits in a dashed blue box labelled “Optional correction · Original AI suggestion stays separate above”. Its presets look like the decision chips, and typed text sits in an input among them (16, 17). The “Corrected” badge is the only “you” cue. At 500 px the boxes stack and stay readable (500 px). The summary is clearer: “Local AI suggested …” and “Your review Disagree · …” (28). *Heuristic:* H1, H4, WCAG 1.4.1 use of colour. *Improvement:* “AI” and “You” labels with an icon and a word, and each reviewed card folding into a two-line record ([review board](#proposed-screens)). *Retest:* in the #29 study, participants name the source of each line on B (question B).

**F15 · Observations · uncertainty labels.** “Appearance only”, “Detail is limited” and “Unable to assess” sit right-aligned with no explanation (15), and the summary repeats them. *Heuristic:* H2, H10. *Improvement:* the approved “How sure the AI is” legend and certainty wording. *Retest:* participants explain the uncertainty (#29 question U).

**F16 · Observations · loading.** Preparing, a model download at “42%” and reading are shown as one 14 px line of text, with no progress bar, size, time or cancel, and a 60-second timeout (13, 14). *Heuristic:* H1. *Improvement:* the approved On-device AI board's download state: a progress bar, what is downloading and why, and Cancel. *Retest:* during a download, a progress bar and Cancel are visible.

**F17 · Photo · file control after selection.** The preview says “Your photo · on this computer” while the file control still says “No file chosen” (04). *Heuristic:* H1, H4. *Improvement:* a styled “Choose another photo” button that names the chosen file. *Retest:* after choosing, the control names the photo.

**F18 · Photo · error notices.** “The photo is too dark…” uses the same sage notice as the start disclaimer, and the preview returns to the example, so the rejected photo isn't shown (06). *Heuristic:* H9, WCAG 1.4.1. *Improvement:* the approved Photo problems pattern, with a heading, the rejected photo and a retake action. *Retest:* a dark photo shows a titled error, the photo and Retake.

**F19 · Photo · camera.** The camera panel opens below the example photo, about 450 px under “Use camera”. In a 900 px window the blocked-camera message is below the fold (02b). *Heuristic:* H1. *Improvement:* open the camera in place of the example photo and move focus to it. *Retest:* with the camera blocked, the message is visible and focused without scrolling.

**F20 · Every step · disabled buttons.** “Continue to …” buttons are disabled without a reason (02, 08, 18). “Scale confirmed” and “Endpoints confirmed” report status through disabled buttons, white on #7496C5 at 3.0:1. *Heuristic:* H1. WCAG 1.4.3 exempts disabled controls, but status shouldn't depend on one. *Improvement:* a visible reason beside a disabled Continue, linked with `aria-describedby`, and status as text. *Retest:* each disabled Continue has a reason.

**F21 · Measurement · field borders.** The distance field and the zoom menu have a #9EAFA8 border, 2.29:1 on white. *Heuristic:* WCAG 1.4.11. *Improvement:* at least #7A8BAE, 3.4:1, the colour the wireframes use for chips. *Retest:* measure 3:1 or more.

**F22 · Every step · focus after Continue.** Focus moves to the whole step container, which holds the “ABCDE self-check” title and the progress list, not to the step's heading. *Heuristic:* WCAG 2.4.3, 2.4.6. *Improvement:* focus the step heading and set the document title per step. *Retest:* a screen reader announces “Your photo, heading” after Continue.

**F23 · Header · progress list.** The current step is underlined like the header's text buttons, but no step can be clicked, so the user can't go back to step 2 from the summary in one move. *Heuristic:* H3, H4. *Improvement:* visited steps as links, as in the approved wireframes. *Retest:* from the summary, open Observations and come back with every answer kept.

**F24 · Summary · changing an answer.** The only action is “Back to your answers” (28). The approved Summary has “Change A, B or C”, “Adjust the pins” (to become “Change the size”), “Change my answers”, the photo card and the Understand more card. *Heuristic:* H3. *Improvement:* build those links. *Retest:* from the summary, change B and return.

**F25 · Understand more · error wording.** “Cloud education is unavailable. Check the connection and Firebase setup, then try again.” (32). *Heuristic:* H9. *Improvement:* “Couldn't reach the cloud. Check your internet connection and try again.” *Retest:* offline, the message names only what the user can do.

### Severity 1

**F26 · Understand more · disclosure.** This passes the issue's check. The dialog says “Firebase sends the selected general topic to cloud Gemini. Your photo, observations, corrections, ruler marks and answers stay in this tab” above the request button (29). The answer is labelled “General information from cloud Gemini” (31), and the loading and failed-reference states keep the disclosure in view (30, 33). The dialog reflows at 500 px (500 px). Two things remain: the header entry doesn't mark cloud use before it opens, and “Firebase” and “Explain generic topic in cloud” are developer words. *Improvement:* a cloud tag on the entry (“Optional · uses cloud AI”, as approved) and the button label “Get a general answer from cloud AI”. *Retest:* participants say what is sent before they press the button.

**F27 · Every step · style drift from the approved wireframes.** Figtree isn't loaded, so text falls back to the system font. A dark green #254D41 pressed state appears that isn't in the palette. The summary link uses default browser blue. Primary buttons are blue rectangles where the approved boards use black pills. *Heuristic:* H4. *Improvement:* load Figtree and use the wireframe tokens. *Retest:* compare each screen with its board.

**F28 · Every step · two titles.** “ABCDE self-check”, about 50 px, repeats above every step's own heading, which pushes the task below it (15). *Heuristic:* H8. *Improvement:* the step title as the page heading, with progress in the header, as approved. *Retest:* each step's task starts within the first 300 px.

### Checks that passed

- Body, step-list, footer, notice and warning-sign text all contrast at 5.8:1 or more.
- Tab order follows the visual order on the steps checked (start, photo, observations, measurement and Understand more), and each radio group is one Tab stop.
- The Understand more dialog keeps focus inside itself, and Escape closes the dialogs.
- E questions are short, “Not sure” is offered, and the summary labels E as user-reported (26).
- The Privacy dialog explains the local and cloud paths in plain words (34).
- Start and the summary reflow at 500 px (start, summary).

## Measuring D: three options

With a real ruler, a person holds it against the skin, lines up one edge of the spot with a mark and reads the mark at the other edge. They never work out a scale. The current screen turns that into calibration followed by four pin placements.

| | A. Simpler calibration | B. Detected scale, one bracket | C. Read the ruler (recommended) |
| --- | --- | --- | --- |
| What the user does | Drags a bracket onto 1 cm of the ruler, with no typed distance, then drags two handles to the spot's edges with a magnifier | Confirms a 1 cm bracket the app found on the ruler, then stretches one bracket across the spot | Clicks the spot to zoom in, counts the millimetre marks under it, and picks a whole-millimetre size |
| Steps | 4 placements, 2 confirmations | 1 confirmation, 2 handles | 1 click and 1 choice |
| How people really measure | No | Partly | Yes |
| Keyboard and screen reader | Poor: a pointing task | Poor: a pointing task | Good: one radio group |
| Precision shown | 0.1 mm unless rounded | 0.1 mm | Whole millimetres, honest for a ±1 mm method |
| What can go wrong | Misplaced handles | A misread tick spacing gives a silent 2× error. Tilted rulers, inch scales and printed numbers confuse detection. | The user misreads the marks, and the app can't check |
| Build effort | Small | Large, needs computer-vision code and testing | Small, and it removes code |
| Summary label | Measured by you | Measured by the app, confirmed by you | Read by you |

**Pick: C.** It matches the physical habit and removes the hidden modes and every pin. It works with a keyboard and a screen reader, and it is honest about precision. It also fits the check's model, in which each line is labelled by who produced it. The AI's suggestions stay the only machine reading, and D becomes the user's own reading. If the #29 study shows people miscounting, two optional guide lines from the spot's edges down to the ruler can be added without bringing back calibration. Option B is the only one that computes the width. It is a later enhancement, and only with a confirmation step.

C needs one decision from the owner: whether “I can't tell from this photo” may record D as not measured, so the check can continue. Today a missing ruler forces a retake.

## Proposed screens

These are on the canvas, next to the approved boards they would replace. The approved boards are unchanged.

| Board | Changes | Supersedes if approved |
| --- | --- | --- |
| Proposed · 3 · Measure (D): read the ruler (screenshot) | “How wide is the mole?” A 3× view of the spot and ruler, a how-to-read sketch, sizes from 2 mm or less to more than 10 mm, “I can't tell from this photo”, and the result as the user's reading | 3 · Measure (D) |
| Proposed · State · Measure (D) (screenshot) | Before a size is chosen, with the reason Continue is disabled. “I can't tell”. A 390 px window. The D summary tile: “About 5 mm · Read by you” and “Not measured · Your answer”. | State · Measure problems, and the D tile of 5 · Summary |
| Proposed · Observations: who said what (screenshot) | AI and You labels with icon and word. A “You see” box for the user's answer. A C card that asks the user to describe colour when the AI couldn't. Reviewed cards fold into two-line records. A 360 px window. | Builds on 2 · Observations and State · Observations review |

Once approved, the journey map, the walkthrough storyboard, the launch video's ruler-and-D screen and `website/` follow.

## Screenshot index

Each image was opened and inspected with vision. Those screenshots are not in this public copy.

| Image | Screen and task | A visible detail that helps or hinders |
| --- | --- | --- |
| desktop/01-start | Start · decide to begin | Helps: one primary button and a plain notice. Hinders: the notice ends “see a healthcare professional” (F12). |
| desktop/02-photo-empty | Photo · choose a photo | Hinders: the native “Choose file” control is smaller than “Use camera”, and the disabled Continue gives no reason. |
| desktop/02b-camera-blocked | Photo · use the camera when blocked | Hinders: the message “Camera unavailable…” appears 450 px below the button, after an empty video box. |
| desktop/03-photo-checking | Photo · wait for the quality check | Helps: “Checking photo quality…” appears next to the controls. |
| desktop/04-photo-selected | Photo · answer the three quality questions | Hinders: the file control still reads “No file chosen” under a chosen photo. |
| desktop/05-photo-ruler-no | Photo · report a missing ruler | Hinders: all six radio buttons turn grey and can't be changed, and the hint is small grey text. |
| desktop/06-photo-too-dark | Photo · recover from a dark photo | Hinders: the error looks like the start disclaimer, and the example image replaces the rejected photo. |
| desktop/08-obs-before | Observations · start the local analysis | Helps: one clear “Analyze photo locally” button. Hinders: “Review visible features” has nothing to review yet. |
| desktop/09-obs-unavailable | Observations · model unavailable | Hinders: “Check Chrome's Prompt API and multimodal model setup” in 14 px plain text. |
| desktop/10-obs-init-error | Observations · model failed to prepare | Hinders: it points to `chrome://on-device-internals`, which a user can't open from a link. |
| desktop/11b-obs-timeout | Observations · analysis timed out | Hinders: “use a smaller JPEG or PNG image”, with no way to make one. |
| desktop/13-obs-downloading | Observations · wait for the model download | Hinders: “Downloading the local model · 42%” is the only feedback, with no bar or size. |
| desktop/14-obs-reading | Observations · wait for the reading | Hinders: a single line of small text, and the faded button is the only busy cue. |
| desktop/15-obs-results | Observations · compare suggestions with the photo | Hinders: the spot is about 8 px across in the 330 px photo, and “Appearance only” isn't explained. |
| desktop/16-obs-correcting | Observations · correct B | Helps: the AI box stays above the correction. Hinders: “Optional correction” has no “you” label, and its presets look like decision chips. |
| desktop/17-obs-reviewed | Observations · finish the review | Hinders: C asks the user to agree with “Cannot assess from this image”. |
| desktop/18-measure-empty | Measurement · understand what to do | Hinders: “image pixel” in the instructions, and three disabled confirm-style buttons. |
| desktop/19-measure-ticks-no-distance | Measurement · enter the tick distance | Hinders: the message blames the ticks when only the distance is missing. |
| desktop/20-measure-click-mole-moves-tick | Measurement · click the spot | Hinders: blue mark 2 jumped from the 1 cm tick onto the spot. |
| desktop/22-measure-edges | Measurement · mark the edges | Hinders: the two orange pins cover the whole spot, and the result reads “About 4.6 mm”. |
| desktop/24-measure-zoom3 | Measurement · zoom to check | Helps: at 3× the millimetre marks and numbers are easy to read, which is what option C relies on. |
| desktop/25-measure-ruler-missing | Measurement · report an unreadable ruler | Hinders: “Confirm ruler scale” is disabled for good, and “Retake photo” is the only exit. |
| desktop/26-questions-empty | Questions · answer from memory | Helps: four short questions, each with “Not sure”. |
| desktop/28-summary | Summary · read the record | Helps: “Local AI suggested” and “Your review” on each of A–C. Hinders: “contact your healthcare professional” and a default-blue link. |
| desktop/29-education-open | Understand more · decide whether to send | Helps: the disclosure sits above the request button. Hinders: “Firebase” and “generic topic”. |
| desktop/30-education-loading | Understand more · wait | Helps: the controls lock and “Requesting general education…” appears. |
| desktop/31-education-answer | Understand more · read the answer | Helps: “General information from cloud Gemini” labels the source above the answer. |
| desktop/32-education-error | Understand more · recover from an error | Hinders: “Check the connection and Firebase setup”. |
| desktop/33-education-reference-failed | Understand more · reference couldn't be verified | Helps: it says what to do, which is retry or turn off the reference. |
| desktop/34-privacy | Privacy · learn what leaves the tab | Helps: three short paragraphs, local, then cloud, then limits. |
| desktop/35-start-over | Start over · confirm | Hinders: the destructive “Clear and start over” is the primary blue button. |
| keyboard/k1-focus-selected-agree | Observations · keyboard focus on a selected choice | Hinders: the blue ring on the blue chip is nearly invisible. |
| keyboard/k3-measure-keyboard-mark1 | Measurement · place a mark with arrow keys | Hinders: mark 1 starts at the photo's centre, near 4 cm, far from 0 cm. |
| keyboard/k4-dialog-focus | Start over · keyboard focus on open | Hinders: the focus ring is on “Clear and start over”. |
| narrow/500-01-start | Start at 500 px | Helps: the picture moves above the text and the button stays visible. |
| narrow/500-17-obs-reviewed | Observations at 500 px | Hinders: the photo is above the cards, out of view while reviewing C. |
| narrow/500-22-measure-edges | Measurement at 500 px | Hinders: the ruler is about 255 px long, so the millimetre ticks are about 2.5 px apart under the pins. |
| narrow/720-22-measure-edges | Measurement at 720 px | Hinders: two columns squeeze the photo to 355 px, and the edge pins overlap into one. |
| narrow/500-28-summary | Summary at 500 px | Helps: it reads as one column. Hinders: it is about two screens long with no way to change answers. |
| narrow/500-29-education-open | Understand more at 500 px | Helps: the dialog fits, and the disclosure stays above the button. |
| proposed/measure-read | Proposed Measure · read the ruler | The 3× view shows the 3, 4 and 5 cm marks under the spot, and “5 mm” is chosen in one click. |
| proposed/measure-read-states | Proposed Measure states | The disabled Continue says why, and the D tile reads “Read by you”. |
| proposed/review-provenance | Proposed review · who said what | The black “You” and blue “AI” labels open every line of the folded records. |
