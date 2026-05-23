import sys
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv
from scraper import fetch_html, extract_latest_tools, TARGET_URL
from sheets_client import push_to_sheets

load_dotenv()


def main():
    print(f"[ai-tools-extractor] Fetching {TARGET_URL} ...")
    try:
        html = fetch_html()
    except Exception as e:
        print(f"ERROR fetching page: {e}", file=sys.stderr)
        sys.exit(1)

    print("Extracting latest tools...")
    tools = extract_latest_tools(html, max_tools=20)

    if not tools:
        print("No tools found — the page structure may have changed.")
        sys.exit(0)

    print(f"Extracted {len(tools)} tool(s).")

    print("Pushing to Google Sheets...")
    push_to_sheets(tools)

    print("Done.")


if __name__ == "__main__":
    main()
