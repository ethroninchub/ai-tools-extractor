# AI Tools Extractor — Project History

## Project Goal
Daily automated extraction of newly added AI tools from https://www.aixploria.com/en/ultimate-list-ai/
and storage into Google Sheets. Runs on a daily schedule.

---

## Decisions Made (in order)

### 1. Storage: Google Sheets
- Initially considered Airtable, then switched to Google Sheets on user request.
- Uses a Google Service Account for authentication (credentials.json).
- Free tier is sufficient — only ~5 API calls/day vs 300/min quota.

### 2. Language: Python

### 3. Extraction Method: Pure Web Scraping (BeautifulSoup)
- Initially planned to use Anthropic Claude API for intelligent extraction.
- Switched to pure BeautifulSoup scraping to avoid needing any LLM API key.
- Page structure confirmed via live fetch:
  - Tools are in `<li>` elements inside a "Latest AI" section
  - Tool name: `<span class="tool-name">`
  - Description: `<p class="tool-description">`
  - URL: `<a href="...">`
  - Pricing/category badge: `<img src="...links-ai-Freemium/Payant/Gratuit.webp">`

### 4. Scheduling: Claude Code CronJob (remote agent)
- Chosen over Windows Task Scheduler.
- Requires the project to be on GitHub (remote agent can't access local files).
- GitHub setup and cron creation pending Python installation.

---

## Project File Structure

```
ai-tools-extractor/
├── main.py              # Entry point — orchestrates scrape → push
├── scraper.py           # BeautifulSoup scraper for aixploria.com
├── sheets_client.py     # Google Sheets integration (gspread)
├── requirements.txt     # Python dependencies
├── .env.example         # Template for environment variables
├── .env                 # Your credentials (not committed to git)
├── credentials.json     # Google Service Account key (not committed to git)
├── .gitignore           # Excludes .env and credentials.json
└── PROJECT_HISTORY.md   # This file
```

---

## Dependencies (requirements.txt)

| Package         | Purpose                        |
|-----------------|--------------------------------|
| requests        | HTTP page fetching             |
| beautifulsoup4  | HTML parsing                   |
| lxml            | Fast HTML parser backend       |
| python-dotenv   | Load .env config               |
| gspread         | Google Sheets API client       |
| google-auth     | Google Service Account auth    |

---

## Environment Variables (.env)

| Variable                 | Description                                      |
|--------------------------|--------------------------------------------------|
| GOOGLE_CREDENTIALS_FILE  | Path to service account JSON (default: credentials.json) |
| SPREADSHEET_ID           | ID from Google Sheets URL (appXXXXX...)          |
| SHEET_NAME               | Tab name in the spreadsheet (default: AI Tools)  |

---

## Google Sheets Setup Steps (completed by user)
- [x] Google Cloud project created: `ai-tools-extractor`
- [x] Google Sheets API enabled
- [x] Google Drive API enabled
- [x] Service account created: `ai-tools-extractor@ai-tools-extractor.iam.gserviceaccount.com`
- [x] credentials.json downloaded and placed in project folder
- [ ] Spreadsheet created and shared with service account email
- [ ] .env file created with SPREADSHEET_ID

---

## Remaining Steps

1. **Install Python** — download from python.org, check "Add to PATH" during install
2. **Install dependencies** — `python -m pip install -r requirements.txt`
3. **Complete .env** — add SPREADSHEET_ID
4. **Share Google Sheet** with `ai-tools-extractor@ai-tools-extractor.iam.gserviceaccount.com` (Editor)
5. **Test** — `python main.py`
6. **Push to GitHub** — required for Claude Code CronJob scheduling
7. **Create daily CronJob** — runs every morning automatically

---

## Data Fields Extracted Per Tool

| Field       | Source                                  |
|-------------|-----------------------------------------|
| name        | `<span class="tool-name">`              |
| description | `<p class="tool-description">`          |
| use_case    | (empty — not available without LLM)     |
| category    | Pricing badge image (Free/Paid/Freemium)|
| source_url  | `<a href="...">`                        |
| date_added  | Hardcoded "New" (from Latest AI section)|
