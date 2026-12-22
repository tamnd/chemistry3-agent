"""Fetch the source of the data set diacid-melting and compare the numbers with it.

usage: python3 -I fetch.py DIR     download the article to DIR, check it, and find each melting point in its Table 4

The comparison needs pdftotext of poppler. Date of the first download: 2026-12-22.
"""

import csv
import hashlib
import os
import re
import subprocess
import sys
import urllib.request

URL = "https://acp.copernicus.org/articles/10/4879/2010/acp-10-4879-2010.pdf"
HERE = os.path.dirname(os.path.abspath(__file__))


def main(args):
    if len(args) != 1:
        print(__doc__)
        return 2
    with open(os.path.join(HERE, "SHA256SUMS"), encoding="utf-8") as f:
        want, name = f.read().split()
    os.makedirs(args[0], exist_ok=True)
    path = os.path.join(args[0], name)
    if not os.path.exists(path):
        request = urllib.request.Request(URL, headers={"User-Agent": "chemistry3-handbook-fetch"})
        with urllib.request.urlopen(request, timeout=60) as r, open(path, "wb") as f:
            f.write(r.read())
    with open(path, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != want:
            print("fault: the article is not the file that was read for this data set")
            return 1
    page = subprocess.run(["pdftotext", "-layout", "-f", "10", "-l", "10", path, "-"], capture_output=True, text=True,
                          check=True).stdout
    faults = 0
    with open(os.path.join(HERE, "extract", "melting-points.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            acid = row["acid"].split()[0].capitalize()
            m = re.search(rf"^\s*{acid}\s+\S+×10\S+\s+(\d+)\s", page, re.M)
            if not m or m.group(1) != row["T_K"]:
                faults += 1
                print(f"fault: {acid}: {row['T_K']} K here, {m.group(1) if m else 'no row'} in Table 4")
    print(f"{faults} faults")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
