# GECO Content Studio — Solution 10: Content Generation

An on-brand AI content studio for SMEs. Upload a brand guide and a brief, pick an audience,
and get a LinkedIn post, sales email, social ad, SEO/A-B ideas and an image, then publish to
Telegram and email. Built for GECO Intern Build Week (27 November 2026) with free tools only.

All company data in this repo is **fictional** (Kape Isla Coffee Roasters, Iloilo).

## GECO requirements covered

| GECO requirement | Where in the app |
|---|---|
| Generative AI tailored to marketing and sales | Every tab; prompts in `prompts.py` |
| Upload brand guide, brand voice, sample materials and briefs | Sidebar uploads + "Brief" box on tab 1 |
| Audience-specific asset generation | "Target audience" on tab 1 (4 presets + custom) |
| Connect to at least two platforms | Tab 3: Telegram channel and Gmail |
| At least three capabilities | Copywriting, image, personalised outreach, format conversion, SEO and A/B ideas, social ads |
| Web and mobile access | Streamlit Community Cloud link works on a phone |
| Data export (CSV, XLSX, TSV) | Tab 4: Content log downloads |
| Synthetic seed data (30–50 records) | `seed_data.py` → 40 records in `data/content_log.csv` |

## Free stack

| Part | Tool | Key needed |
|---|---|---|
| App and hosting | Streamlit + Streamlit Community Cloud | No |
| Text AI | Google Gemini (free tier) | `GEMINI_API_KEY` |
| Backup text AI | Groq (free tier) | `GROQ_API_KEY` |
| Images | Pollinations.ai | No |
| Backup images | Hugging Face Inference Providers | `HF_TOKEN` |
| Platform 1 | Telegram Bot API | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID` |
| Platform 2 | Gmail SMTP with an app password | `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` |

## Setup (Windows, about 10 minutes)

You need Python 3.11 or newer (`python --version`).

```
cd geco-content-studio
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Open `.streamlit/secrets.toml` and paste your keys. Then:

```
python seed_data.py
streamlit run app.py
```

The app opens at http://localhost:8501. With no keys, choose **Demo mode** in the sidebar
to click through with placeholder text.

On Mac/Linux use `source .venv/bin/activate` and `cp` instead of `copy`.

## Company logo

Put your logo at `assets/logo.png` (a wide logo, transparent background works best).
Optionally add a small square `assets/logo_icon.png` for the browser tab.
If neither file exists, the app shows a plain icon instead. Restart the app after adding them.

## Deploy to Streamlit Community Cloud

1. Push this folder to a GitHub repo. `secrets.toml` is in `.gitignore`, so keys stay off GitHub.
2. Go to https://share.streamlit.io, sign in with GitHub, click **Create app**, pick the repo, main file `app.py`.
3. In **Advanced settings**, choose the newest Python version and paste the contents of your `secrets.toml` into **Secrets**.
4. Deploy. Open the link on a phone to show mobile access.

The app sleeps after a period without visitors; open it 30 minutes before the demo.

## Demo script (about 10 minutes)

1. Sidebar: show the sample brand kit (or upload `sample_data/Kape_Isla_Brand_Guide.pdf`).
2. Tab 1: pick "Sample brief: Cold brew launch", audience "Café / restaurant owner", click **Generate**.
3. Change the audience to "Gen Z consumer" and generate again to show tailoring.
4. Tab 2: convert the LinkedIn post into a Telegram post; run a brand check.
5. Tab 3: post to Telegram with the image; send the sales email.
6. Tab 4: filter the content log and download XLSX.

## Project structure

| File | What it does |
|---|---|
| `app.py` | The Streamlit screens (4 tabs + sidebar) |
| `prompts.py` | All AI prompt wording and audience presets |
| `llm.py` | Gemini → Groq fallback, plus demo mode |
| `images.py` | Pollinations → Hugging Face → saved image fallback |
| `publish.py` | Telegram and Gmail sending |
| `brand.py` | Reads PDF, Word and text uploads |
| `storage.py` | Content log and CSV/XLSX/TSV export |
| `config.py` | Reads keys from `secrets.toml` |
| `seed_data.py` | Creates 40 fictional log records |
| `sample_data/` | Fictional brand guide, voice, samples and two briefs |

## Troubleshooting

| Problem | Fix |
|---|---|
| "Gemini: ... 429" or quota error | Free limit reached; switch "Text AI" to Groq only |
| "Gemini: ... model not found" | Set `GEMINI_MODEL` in secrets.toml to a current Flash model listed in AI Studio |
| Image shows "Saved fallback image" | Pollinations was slow or down; try again or rely on the fallback |
| Telegram "chat not found" | Bot is not an admin of the channel, or the channel ID is wrong |
| Gmail "Username and Password not accepted" | Use the 16-letter app password, not your normal password; 2-Step Verification must be on |
