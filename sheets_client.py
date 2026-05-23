import os
import sys
import json
import gspread
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv

load_dotenv()

GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
GOOGLE_CREDENTIALS_JSON = os.getenv("GOOGLE_CREDENTIALS_JSON")  # JSON string for cloud/remote use
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
SHEET_NAME = os.getenv("SHEET_NAME", "AI Tools")

_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

HEADERS = ["name", "description", "use_case", "category", "source_url", "date_added"]


def _validate_config():
    missing = [v for v in ("SPREADSHEET_ID",) if not os.getenv(v)]
    if not GOOGLE_CREDENTIALS_JSON and not os.path.exists(GOOGLE_CREDENTIALS_FILE):
        missing.append(f"credentials (set GOOGLE_CREDENTIALS_JSON or provide '{GOOGLE_CREDENTIALS_FILE}')")
    if missing:
        print(
            f"ERROR: Missing config: {', '.join(missing)}. "
            "Check your .env file and credentials.json.",
            file=sys.stderr,
        )
        sys.exit(1)


def _get_client() -> gspread.Client:
    if GOOGLE_CREDENTIALS_JSON:
        creds = Credentials.from_service_account_info(
            json.loads(GOOGLE_CREDENTIALS_JSON), scopes=_SCOPES
        )
    else:
        creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=_SCOPES)
    return gspread.authorize(creds)


def _get_or_create_sheet(client: gspread.Client) -> gspread.Worksheet:
    spreadsheet = client.open_by_key(SPREADSHEET_ID)
    try:
        sheet = spreadsheet.worksheet(SHEET_NAME)
    except gspread.WorksheetNotFound:
        sheet = spreadsheet.add_worksheet(title=SHEET_NAME, rows=1000, cols=len(HEADERS))
        sheet.append_row(HEADERS)
    return sheet


def _get_existing_names(sheet: gspread.Worksheet) -> set[str]:
    records = sheet.get_all_records()
    return {str(r.get("name", "")).strip().lower() for r in records if r.get("name")}


def push_to_sheets(tools: list[dict]):
    _validate_config()

    if not tools:
        print("No tools to push.")
        return

    client = _get_client()
    sheet = _get_or_create_sheet(client)

    existing_names = _get_existing_names(sheet)
    new_tools = [
        t for t in tools
        if t.get("name", "").strip().lower() not in existing_names
    ]

    if not new_tools:
        print("All extracted tools are already in the sheet. Nothing to add.")
        return

    skipped = len(tools) - len(new_tools)
    print(f"Adding {len(new_tools)} new tool(s) (skipping {skipped} duplicate(s)).")

    rows = [[t.get(h, "") for h in HEADERS] for t in new_tools]
    sheet.append_rows(rows, value_input_option="RAW")
    print(f"Pushed {len(new_tools)} record(s) to Google Sheets.")
