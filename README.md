# RescueBridge AI

**From crisis to action.** Report once (text, photo or voice, in English, Hindi or Hinglish) and get a triage card, an action plan, a script to read to the 112 operator, verified contacts and a shareable report. Every claim is labelled so nothing unverified passes as fact.

> **Life-threatening? Call 112 now.** RescueBridge AI is AI-assisted, can be wrong, and does not replace emergency services.

## What makes it different

| Feature | How it works |
|---|---|
| Honesty layer | Each claim is tagged *Observed in image*, *Stated by user* or *AI inference*, plus a "Needs verification" list. |
| Verified-contacts-only | Gemini can only **select ids** from `data/contacts.json`. Phone numbers are never model output; any model line containing an unlisted number is dropped. Local shelters/NGOs are search links only. |
| Rule layer over AI | Deterministic rules (`core/rules.py`) can only **raise** urgency. The UI shows "AI said Medium, rules raised to Critical" with the rule ids. |
| 112 dispatcher script | Three sentences (where, what, who) built from extracted fields, not generated freely. |
| Follow-up questions | At most two, only when location or head-count is missing. |
| Forwarded-message mode | Misinformation red flags and verification steps. It never says a message is true or false. |
| Hindi, English, Hinglish | Input in any of the three; reply-language toggle (English / हिंदी), including the PDF (Devanagari shaping via HarfBuzz). |
| Offline fallback | No key, timeout or bad AI output: keyword rules + built-in safety templates, clearly labelled on screen. |

## Architecture

```mermaid
flowchart LR
  U[User: text / photo / voice / GPS] --> V[Validate and sanitise<br/>EXIF strip, magic-byte sniffing, injection flags]
  V --> E{Gemini available?}
  E -- yes --> G[Gemini 2.5 Flash<br/>response schema]
  E -- no or error --> F[Offline keyword extractor]
  G --> R[Rule engine<br/>raises urgency only]
  F --> R
  R --> C[Contact matcher<br/>curated directory]
  C --> P[Plan: Gemini or templates<br/>numbers stripped]
  P --> O[Triage card, plan, 112 script, PDF, share text]
  O --> S[(SQLite history<br/>per-device, deletable)]
```

## Run it in VS Code

Requires Python 3.10+.

```bash
# 1. open the folder: File > Open Folder > rescuebridge
# 2. open the integrated terminal (Ctrl+`) and create a virtual environment
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell:  .venv\Scripts\Activate.ps1
# Windows cmd:         .venv\Scripts\activate.bat

# 3. install
pip install -r requirements-dev.txt

# 4. configure (optional: without a key the app runs in offline mode)
cp .env.example .env        # Windows: copy .env.example .env
# edit .env: add GEMINI_API_KEY (from https://aistudio.google.com/apikey) and a SECRET_KEY

# 5. run
python app.py
```

Open http://127.0.0.1:5000. In VS Code, select the interpreter with **Ctrl+Shift+P > Python: Select Interpreter > .venv**. The Run and Debug panel has "RescueBridge: run app" and "run evaluation" configurations; the Testing panel discovers the pytest suite.

Microphone and location need `localhost` or HTTPS.

## Tests and evaluation

```bash
pytest                      # 63 tests: rules, contacts, security, pipeline, API, accessibility
ruff check .                # lint
python eval/run_eval.py     # 15-case evaluation, writes eval/results.md
python eval/run_eval.py --live   # same cases through Gemini (needs GEMINI_API_KEY), writes eval/results_live.md
```

### Evaluation results

Offline engine (keyword extractor + rules, no AI). **Caveat:** these 15 cases were written alongside the keyword lists, so this is a development set, not a held-out test; treat 100% as "the pipeline behaves as designed", not as a general accuracy claim. Latency here excludes any network call.

| Metric | Result |
|---|---|
| Urgency accuracy | 15/15 |
| Incident-type accuracy | 15/15 |
| Fabricated contacts | 0 |
| Schema-valid rate | 15/15 |
| Prompt injections flagged | 1/1 |

Run `--live` and paste the Gemini numbers here before you submit. Full per-case table: `eval/results.md`.

## How it maps to the judging criteria

- **Code quality:** small modules with one job each (`core/`), Pydantic schemas, app factory, type hints, ruff in CI, 63 tests, no global state beyond the injected client.
- **Security:** API key server-side only; CSRF tokens on every POST; CSP with no inline script or style; `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`; upload size limits, Pillow decode check, re-encode to strip EXIF (GPS, device); audio type from magic bytes; prompt-injection detection plus untrusted-data delimiters; per-IP rate limiting; parameterised SQL; history scoped to a signed per-device session; Jinja autoescaping; secret key and cookie flags from the environment.
- **Efficiency:** images downscaled to 1600 px before upload; at most two Gemini calls per report (extract, plan) with a 20 s timeout; the dispatcher script, contacts, follow-ups and forwarded-message flags are deterministic (no AI call); offline fallback is instant; no external JS/CSS or CDN, works on slow networks; SQLite in WAL mode.
- **Testing:** unit, integration (Flask test client), security, accessibility and fake-Gemini failure-path tests, plus the evaluation harness and GitHub Actions CI.
- **Accessibility:** semantic landmarks, skip link, labelled fields, one `h1` per page, `aria-live` status regions, urgency shown as text and icon (not colour alone), 44 px touch targets, visible focus, AA-contrast palette with dark mode, reduced-motion and high-contrast support, `lang` attributes on Hindi content, works without JavaScript (JS only adds location, recording, copy).
- **Problem-statement alignment:** text/image/voice input, urgency triage, action plan, resources, reports, Hindi and English, with explicit uncertainty handling.

## Verifying contacts (do this before you demo)

`data/contacts.json` ships with `"last_verified": null`; the UI shows "Verification date pending". I could not confirm these numbers against their official pages for you. Check each on its `source_url`, then set the date:

```bash
python scripts/check_contacts.py   # checks format and that source links respond
```

Some numbers (102, 108, 1070, 1078) vary by state, so the app says availability cannot be guaranteed.

## Limitations (also shown in the app)

- The Gemini path was written against the `google-genai` SDK and tested with fakes, including timeouts, invalid JSON and fabricated numbers. It has not been exercised against the live API in this repo's CI; run `--live` once with your key.
- Voice notes: Chrome records WebM/Opus and Safari records MP4/AAC. If Gemini rejects a format, the app falls back to offline rules and says so; upload WAV/MP3/OGG instead.
- Offline mode cannot read images or audio, ignores negation ("no fire"), and extracts locations only from Latin-script text. Hindi users should type or share the location.
- Not tested with real emergency traffic. It is a decision aid, not a dispatch system. Nothing is ever sent automatically.
- Keep `SECRET_KEY` stable and set `SESSION_COOKIE_SECURE=true` behind HTTPS. Rate limiting is in-memory and per process; use a shared store if you scale out. Behind a proxy, configure `ProxyFix` so client IPs are correct.

## Push to GitHub

```bash
git init
git add .
git commit -m "RescueBridge AI: initial version"
git branch -M main
# create an empty repo on github.com first (no README), then:
git remote add origin https://github.com/<your-username>/rescuebridge-ai.git
git push -u origin main
```

Check that `.env` is not staged (`git status`). CI (`.github/workflows/ci.yml`) then runs lint, tests and the evaluation on every push. Add your Gemini key only as a GitHub **Secret** if you ever want CI to run `--live`; never commit it.

## Fonts

`fonts/` bundles Noto Sans and Noto Sans Devanagari (SIL Open Font License) so Hindi PDFs render correctly. See `fonts/README.txt`.
