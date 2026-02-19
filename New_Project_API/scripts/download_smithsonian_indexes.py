"""Download Smithsonian Open Access index.txt files listed in this script.

Saves files to `data/smithsonian/<collection>/index.txt` and prints per-collection line counts.
"""
import os
import requests

URLS = [
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/aaa/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/acah/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/acm/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/cfchfolklife/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/chndm/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/eepa/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/fbr/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/fs/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/fsa/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/fsg/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/hac/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/hmsg/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/hsfa/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/naa/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nasm/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmaahc/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmafa/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmah/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmai/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhanthro/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhbirds/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhbotany/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnheducation/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhento/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhfishes/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhherps/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhinv/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhmammals/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhminsci/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nmnhpaleo/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/npg/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/npm/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/nzp/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/saam/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/si/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/sia/index.txt",
    "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/sil/index.txt",
]


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def download_index(url: str, out_dir: str) -> int:
    try:
        resp = requests.get(url, stream=True, timeout=30)
        resp.raise_for_status()
        filename = url.rstrip('/').split('/')[-2]  # collection folder name
        collection_dir = os.path.join(out_dir, filename)
        ensure_dir(collection_dir)
        out_path = os.path.join(collection_dir, 'index.txt')

        count = 0
        with open(out_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        # Count lines
        with open(out_path, 'r', encoding='utf-8', errors='ignore') as f:
            for _ in f:
                count += 1

        return count
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return 0


def main():
    out_base = os.path.join(os.path.dirname(__file__), '..', 'data', 'smithsonian')
    out_base = os.path.abspath(out_base)
    ensure_dir(out_base)

    totals = {}
    for url in URLS:
        print(f"Downloading: {url}")
        cnt = download_index(url, out_base)
        key = url.rstrip('/').split('/')[-2]
        totals[key] = cnt
        print(f"Saved {key}: {cnt} lines")

    print('\nSummary:')
    for k, v in totals.items():
        print(f"{k}: {v}")


if __name__ == '__main__':
    main()
