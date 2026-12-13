#!/usr/bin/env python3
"""(mb2, 2026-12-13) The download counts for the manager's Mods > Browse > Featured tab (most downloaded first).

Reads this repo's releases (GITHUB_REPOSITORY, through `gh api`) and writes each mod's "downloads" into index.json: the
download_count of every release asset that is the mod's zip, any version (its "download" link, or an asset of a release
tagged "<id>-v<version>", the tag the submission bot makes). Exit 0; prints "changed" when index.json changed.
"""
import argparse, json, os, subprocess, sys


def releases(repo):
    out, page = [], 1
    while True:
        r = subprocess.run(["gh", "api", "repos/%s/releases?per_page=100&page=%d" % (repo, page)], check=True, capture_output=True, text=True)
        batch = json.loads(r.stdout)
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def counts(index, rels):
    """{mod id: downloads} for the mods in index (dict as index.json)"""
    res = {}
    for m in index.get("mods", []):
        mid = str(m.get("id", "")).lower()
        link = m.get("download", "")
        n = 0
        for rel in rels:
            tag = str(rel.get("tag_name", "")).lower()
            mine = tag.startswith(mid + "-v")
            for a in rel.get("assets", []):
                if mine and a.get("name", "").lower().endswith(".zip") or a.get("browser_download_url") == link:
                    n += int(a.get("download_count", 0))
        res[m.get("id")] = n
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="index.json")
    ap.add_argument("--releases", help="a JSON file of releases instead of asking GitHub (tests)")
    a = ap.parse_args()
    with open(a.index, encoding="utf-8-sig") as f:
        idx = json.load(f)
    rels = json.load(open(a.releases, encoding="utf-8")) if a.releases else releases(os.environ["GITHUB_REPOSITORY"])
    changed = False
    for m in idx.get("mods", []):
        n = counts({"mods": [m]}, rels).get(m.get("id"), 0)
        if n > int(m.get("downloads", 0) or 0):   # (never down: a deleted old release keeps its count)
            m["downloads"] = n
            changed = True
    if changed:
        with open(a.index, "w", encoding="utf-8", newline="\n") as f:
            json.dump(idx, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print("changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
