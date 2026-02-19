from pathlib import Path
import requests
import time
import random
import sys

OUT_DIR = Path("data/getty/activity-stream")
OUT_DIR.mkdir(parents=True, exist_ok=True)

START_PAGE = 1
END_PAGE = 1100

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; GettyActivityDownloader/1.0; +https://example.org)"
}

def fetch_page(session, page_num):
    url = f"https://data.getty.edu/museum/collection/activity-stream/page/{page_num}"
    out_file = OUT_DIR / f"page_{page_num:04d}.html"
    if out_file.exists():
        print(f"Skipping existing {out_file.name}")
        return True

    retries = 3
    backoff = 1.0
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, headers=HEADERS, timeout=30)
            if resp.status_code == 200:
                out_file.write_bytes(resp.content)
                print(f"Saved {out_file.name} ({len(resp.content)} bytes)")
                return True
            else:
                print(f"Page {page_num}: HTTP {resp.status_code}")
                # treat 404 as final
                if resp.status_code == 404:
                    return False
        except Exception as e:
            print(f"Page {page_num}: error {e} (attempt {attempt})")

        time.sleep(backoff + random.random() * 0.5)
        backoff *= 2

    print(f"Failed to fetch page {page_num} after {retries} attempts")
    return False


def main():
    session = requests.Session()

    total_saved = 0
    for p in range(START_PAGE, END_PAGE + 1):
        ok = fetch_page(session, p)
        if ok:
            total_saved += 1
        # be polite
        time.sleep(0.2 + random.random() * 0.3)

    print(f"Done. Pages processed: {END_PAGE - START_PAGE + 1}, saved or skipped: {total_saved}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted by user")
        sys.exit(1)
