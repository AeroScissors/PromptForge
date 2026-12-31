"""Merge customer CSV exports and drop duplicate customers. Run: python dedupe.py a.csv b.csv > out.csv"""
import csv, sys

def load(paths):
    rows = []
    for p in paths:
        with open(p, newline="") as f:
            rows += list(csv.DictReader(f))
    return rows

def dedupe(rows):
    out = []
    for r in rows:                      # O(n^2): scans out for every row
        if not any(r["email"] == o["email"] for o in out):
            out.append(r)
    return out                          # keeps the FIRST row seen, even if a later export is newer

if __name__ == "__main__":
    rows = dedupe(load(sys.argv[1:]))
    w = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)
