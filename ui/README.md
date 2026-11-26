# Molecula UI wireframes

This folder holds a snapshot of the Molecula wireframes. The boards load their images from `design/` (see [Images](#images)).

- `canvas.json` lists each board's position, size and title, plus the canvas notes.
- Each `*.dc.html` file is one board.
- `support.js` is the wireframe runtime the boards load. It draws each board's default state and runs its interactions.

## Preview

The boards load their images and the hero video from `design/` in this repository (see [Images](#images)). The runtime fetches the board it runs in, so serve the repository root over HTTP; opened as `file://`, the boards stay blank.

```sh
python3 -m http.server 8000   # from the repository root
```

Then open a board, such as <http://localhost:8000/ui/Start.dc.html>. To match the canvas, use the board's `w` and `h` from `canvas.json` as the viewport. Links between boards follow the check: Start, Photo, Photo check, Analyzing, Observations, Size, Questions, Summary. From the Summary, Prepare for my appointment opens the worry-guided flow: Your worry, Talk it through, Your plan and Closing. Primary buttons stay disabled until answered, as in the app, so use the progress pills to move forward. The board links only simulate the flow and send nothing.

The journey and state boards are captures of the running app, taken with a simulated model and cloud so nothing leaves the computer. They load `app.css`, the app's own stylesheet, and show the hand sample with sample replies and a sample plan.

## Boards

[`design/screenshots/`](../design/screenshots/) shows the current app.

| Board | What it shows |
| --- | --- |
| `Main` | The journey map |
| `Start`, `StartPhone`, `StartStates` | The landing with the hero video, the phone note that the check runs on a computer, and the download and can't-run readiness lines |
| `Photo`, `PhotoCheck`, `Analyzing`, `Observations`, `Size`, `Questions`, `Report` | The single-check journey |
| `Worry`, `Conversation`, `Plan`, `Closing` | The worry-guided flow |
| `PhotoProblems` | Checking photo quality, a photo Molecula can't read, a spot that's hard to see, and a blocked camera |
| `AIStates`, `Unsupported` | Model download, an AI failure, a timeout, and a browser that can't run the check |
| `ObservationsStates` | A review in progress, all three reviewed, folded records with Change, and "Cannot assess from this image" for C |
| `ConversationStates` | Sending, no response, cloud unavailable, an unusable reply, offline, the clinic line, the fourth reply, writing the plan, a plan from the person's own answers, a plan with no appointment, and Deleted |
| `StartOver`, `Privacy`, `About` | The clear-this-check dialogs, the privacy dialog and the About dialog, the only place with credits |
| `Accessibility` | Keyboard, screen-reader and contrast notes |
| `Walkthrough` | The video storyboard |
| `Logos` | The Molecula logo and favicon |

## Images

The boards load their logos, images and video from [`design/`](../design/). The landing boards use the 720p cut of the video. The Report board inlines [`marked-ring.svg`](../design/icons/marked-ring.svg) as a data URI, so change both together.

## Logo

The logo is original hand-drawn artwork, redrawn as clean vector strokes. [`design/logo/molecula-logo-original.png`](../design/logo/molecula-logo-original.png) is the original, in its first rust colour. The M and dot are blue `#2F68B5`, and the wordmark stays ink `#2B1C15`. [`design/logo/molecula-vector/`](../design/logo/molecula-vector/) holds the fitted stroke parameters and the scripts that rebuild the three SVGs: run `python3 build_svg.py` there. `fit.py` refits the parameters to the original.

## Example and sample photos

The example image is an AI-generated frame from the Molecula launch video: a forearm with one heart-shaped spot. The boards use the same image as the check flow and crop it to a rounded square with the app's `.photo-example-crop` CSS. The Photo board and the app offer one AI-generated sample photo, a hand, from [`design/samples/`](../design/samples/), so Molecula never shows real skin. It is a 960 × 720 px crop of the original 2576 × 1438 image, centred on the spot: in the full image the spot was too small for Chrome's built-in AI to read its shape or edge.
