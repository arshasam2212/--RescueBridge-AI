"""Checks the contact directory format and that every source_url is reachable.

Run:  python scripts/check_contacts.py
After you confirm a number on its source page, set "last_verified": "YYYY-MM-DD" in data/contacts.json.
This script cannot verify a phone number for you; it only catches broken links and malformed entries.
"""
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.contacts import load_directory  # noqa: E402

path = str(Path(__file__).resolve().parent.parent / "data" / "contacts.json")
data = load_directory(path)
bad = 0
for c in data["contacts"]:
    try:
        req = urllib.request.Request(c["source_url"], headers={"User-Agent": "rescuebridge-check"})
        code = urllib.request.urlopen(req, timeout=10).status
    except Exception as exc:  # noqa: BLE001
        code, bad = f"ERROR {type(exc).__name__}", bad + 1
    stamp = c["last_verified"] or "NOT VERIFIED"
    print(f"{c['number']:>5}  {c['name'][:42]:<42}  {code}  {stamp}")
print("\nDirectory format OK." if not bad else f"\n{bad} source URL(s) failed.")
sys.exit(1 if bad else 0)
