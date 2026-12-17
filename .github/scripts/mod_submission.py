#!/usr/bin/env python3
"""The mod submission bot (mod1, 2026-12-12), run by .github/workflows/mod-submission.yml on "Submit a mod" issues.

  submit     (issue opened or edited) reads the issue (GITHUB_EVENT_PATH), downloads the zip and pictures, checks them as
             the game's manager does and, if they pass, publishes it: the zip becomes a release asset of this repo, the
             pictures go in images/<id>/, the entry goes in index.json. The workflow commits and pushes. (apt1)
  approve    (maintainer added the "approved" label) gives the listed mod the Approved tag (publishes it first if it
             was waiting for a maintainer).
  unapprove  (label taken off) takes the Approved tag away.
  check      the checks only, for testing by hand.

The issue's text is someone else's: it is only parsed here, never run or put on a command line through a shell.
Downloads are only from GitHub (github.com, *.githubusercontent.com), with size limits.
"""
import argparse, datetime, hashlib, io, json, os, re, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request, zipfile

REFUSED = {".exe", ".dll", ".bat", ".cmd", ".com", ".scr", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
           ".msi", ".msp", ".lnk", ".reg", ".hta", ".cpl", ".jar", ".sys", ".drv", ".ocx", ".pif", ".appx", ".msix"}
TAGS = ["Skins", "Maps", "Sounds", "Gameplay", "UI", "HD textures", "Other"]
MAX_ATTACHED = 25 << 20          # GitHub's attachment limit (zips)
MAX_LINKED = 2 << 30             # a zip on a release
MAX_UNPACKED = 16 << 30          # as the manager (ModCore.cs MaxUnpacked)
MAX_PICTURE = 5 << 20
# (mb2) mods submitted from these accounts are marked Approved by themselves (Kade, 12-13: "all of mine should be approved
# automatically"); the manager also approves mods whose author is KadeFett (ModCore.cs ModStore.IsApproved)
AUTO_APPROVED = {"xbenjames"}
URL_RE = re.compile(r"https://[^\s<>\"')\]]+")


def allowed_host(host):
    host = (host or "").lower()
    return host == "github.com" or host.endswith(".githubusercontent.com")


# (ups1, 2026-12-16) where github.com itself sends a download: a picture pasted into an issue
# (github.com/user-attachments/assets/...) is served from GitHub's own S3 bucket, github-production-user-asset-<id>
# .s3.amazonaws.com, so every pasted picture was refused. Only allowed as a redirect from github.com, never as a link.
GITHUB_STORAGE_RE = re.compile(r"^github-production-(user|release|repository-file)-asset-[0-9a-f]+\.s3\.amazonaws\.com$")


def allowed_redirect_host(host):
    return allowed_host(host) or bool(GITHUB_STORAGE_RE.match((host or "").lower()))


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlparse(newurl)
        if u.scheme != "https" or not allowed_redirect_host(u.hostname):
            raise urllib.error.URLError("sent somewhere that isn't GitHub: %s" % u.hostname)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SafeRedirect)


def fetch(url, limit):
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or not allowed_host(u.hostname):
        raise ValueError("only GitHub links are allowed: " + url)
    req = urllib.request.Request(url, headers={"User-Agent": "SWBF-PC-Mods-bot"})
    with OPENER.open(req, timeout=120) as r:
        n = r.headers.get("Content-Length")
        if n and int(n) > limit:
            raise ValueError("too big (%d MB, the limit is %d MB)" % (int(n) >> 20, limit >> 20))
        buf = io.BytesIO()
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            buf.write(chunk)
            if buf.tell() > limit:
                raise ValueError("too big (the limit is %d MB)" % (limit >> 20))
        return buf.getvalue()


# ---- the issue form
def parse_form(body):
    """GitHub writes an issue form as '### <label>' then the answer."""
    fields, cur = {}, None
    for line in (body or "").replace("\r", "").split("\n"):
        m = re.match(r"^###\s+(.*?)\s*$", line)
        if m:
            cur = m.group(1).strip().lower()
            fields[cur] = []
        elif cur is not None:
            fields[cur].append(line)
    out = {}
    for k, v in fields.items():
        t = "\n".join(v).strip()
        out[k] = "" if t == "_No response_" else t
    def g(*names):
        for n in names:
            if n in out:
                return out[n]
        return ""
    return {
        "name": g("mod name"), "id": g("mod id").strip().lower(), "version": g("version").strip().lstrip("vV"),
        "author": g("author"), "summary": g("one-line summary"), "description": g("description"),
        "tags": [t.strip() for t in g("type").split(",") if t.strip() in TAGS],
        "game_version": g("game version you tested on").strip().lstrip("vV"),
        "files": g("files"), "link": g("zip link (only if it's over 25 mb)").strip(), "discord": g("discord post (optional)").strip(),
    }


def find_files(form):
    urls = URL_RE.findall(form["files"])
    zips = [u for u in urls if urllib.parse.urlparse(u).path.lower().endswith(".zip")]
    pics = [u for u in urls if u not in zips and ("/user-attachments/assets/" in u or re.search(r"\.(png|jpe?g)$", urllib.parse.urlparse(u).path, re.I))]
    seen, pics2 = set(), []
    for p in pics:
        if p not in seen:
            seen.add(p); pics2.append(p)
    link = form["link"] if form["link"].startswith("https://") else ""
    return zips, pics2, link


def version_key(v):
    return [int(x) if x.isdigit() else 0 for x in re.split(r"[.\-+ ]", v.strip().lstrip("vV")) if x != ""]


def check_zip(data):
    """the manager's rules (ModCore.cs InstallZip): problems, mod.json, game file count"""
    problems, info = [], {}
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return ["the zip can't be opened (is it really a .zip?)"], {}, 0
    names = [i.filename.replace("\\", "/") for i in z.infolist()]
    files = [n for n in names if not n.endswith("/")]
    if not files:
        problems.append("the zip is empty")
    total = 0
    for i in z.infolist():
        n = i.filename.replace("\\", "/")
        if n.startswith("/") or ":" in n or ".." in n.split("/"):
            problems.append("a path that leaves the mod's folder: `%s`" % n)
        if os.path.splitext(n)[1].lower() in REFUSED:
            problems.append("a program or script, which mods can't have: `%s`" % n)
        total += i.file_size
    if total > MAX_UNPACKED:
        problems.append("it unpacks to more than %d GB" % (MAX_UNPACKED >> 30))
    root = ""
    if "mod.json" not in [f.lower() for f in files]:
        tops = {f.split("/")[0] + "/" if "/" in f else "" for f in files}
        if len(tops) == 1 and "" not in tops:
            root = tops.pop()
    mj = next((f for f in files if f.lower() == (root + "mod.json").lower()), None)
    if mj:
        try:
            info = json.loads(z.read(mj).decode("utf-8-sig"))
            if not isinstance(info, dict):
                raise ValueError("not an object")
        except Exception as e:
            problems.append("its mod.json can't be read: %s" % e)
            info = {}
    elif not any(f[len(root):].lower().startswith(("assets/", "data/", "hd/")) for f in files if f.startswith(root)):
        problems.append("no mod.json, and no `assets`, `data` or `hd` folder: the game files must be at the paths the game uses")
    game = [f for f in files if f.startswith(root) and "/" in f[len(root):]]
    return problems, info, len(game)


def picture_ext(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    return None


def load_index(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            idx = json.load(f)
    else:
        idx = {"format": 1, "mods": []}
    idx.setdefault("format", 1)
    idx.setdefault("mods", [])
    return idx


def evaluate(event, index_path):
    """problems, notes, the parsed form, zip bytes, pictures [(bytes, ext)], zip check info"""
    issue = event["issue"]
    form = parse_form(issue.get("body") or "")
    submitter = issue["user"]["login"]
    problems, notes = [], []
    if not form["name"]:
        problems.append("**Mod name** is empty")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,47}", form["id"]):
        problems.append("**Mod id** must be 2 to 48 characters: lower-case letters, digits and dashes (for example `mashup-eras`)")
    if not re.search(r"\d", form["version"]) or not re.fullmatch(r"[0-9A-Za-z.\-+]{1,20}", form["version"]):
        problems.append("**Version** should be a number like `1.0`")
    if not form["summary"]:
        problems.append("**One-line summary** is empty")
    if not form["tags"]:
        problems.append("pick at least one **Type**")
    zips, pics, link = find_files(form)
    zip_url = link or (zips[0] if zips else "")
    data, info, pictures = b"", {}, []
    if len(zips) > 1:
        notes.append("More than one zip attached: using the first.")
    if not zip_url:
        problems.append("no zip found: drag your mod's .zip into **Files** (or give a GitHub release link if it's over 25 MB)")
    else:
        try:
            data = fetch(zip_url, MAX_LINKED if link else MAX_ATTACHED)
        except Exception as e:
            problems.append("the zip couldn't be downloaded: %s" % e)
    if data:
        zp, info, n = check_zip(data)
        problems += ["the zip has " + p for p in zp]
        if not zp:
            notes.append("Zip: %d game files, %.1f MB, SHA-256 `%s`." % (n, len(data) / 1048576, hashlib.sha256(data).hexdigest()))
        mid = str(info.get("id", "")).strip().lower()
        if mid and form["id"] and mid != form["id"]:
            problems.append("the zip's mod.json says id `%s` but the form says `%s`" % (mid, form["id"]))
        mver = str(info.get("version", "")).strip().lstrip("vV")
        if mver and form["version"] and mver != form["version"]:
            notes.append("The zip's mod.json says version %s; the form's %s is used for the list." % (mver, form["version"]))
        if not zp and any(f.lower().endswith("templates.war") for f in zipfile.ZipFile(io.BytesIO(data)).namelist()):
            notes.append("It replaces `templates.war`, which the game fixes as it loads: players are warned some PC fixes may not apply.")
    if not pics:
        problems.append("no pictures: add 1 to 4 (16:9, jpg or png) to **Files**")
    for i, p in enumerate(pics[:4]):
        try:
            b = fetch(p, MAX_PICTURE)
            ext = picture_ext(b)
            if not ext:
                problems.append("picture %d isn't a jpg or png" % (i + 1))
                continue
            if len(b) > (2 << 20):
                notes.append("Picture %d is %.1f MB; under 2 MB loads faster in the manager." % (i + 1, len(b) / 1048576))
            pictures.append((b, ext))
        except Exception as e:
            problems.append("picture %d couldn't be downloaded: %s" % (i + 1, e))
    if len(pics) > 4:
        notes.append("Only the first 4 pictures are used.")
    idx = load_index(index_path)
    old = next((m for m in idx["mods"] if str(m.get("id", "")).lower() == form["id"]), None)
    if old:
        if form["version"] and version_key(form["version"]) <= version_key(str(old.get("version", ""))):
            problems.append("`%s` is already listed at version %s: raise the version for an update" % (form["id"], old.get("version")))
        else:
            notes.append("This updates **%s** (now version %s)." % (old.get("name"), old.get("version")))
        prev = old.get("submitted_by", "")
        if prev and prev.lower() != submitter.lower():
            notes.append("⚠️ The listed version was submitted by @%s, this one by @%s. Maintainer: make sure that's OK." % (prev, submitter))
    return problems, notes, form, data, pictures, info, submitter


def reply(problems, notes, ready_text):
    lines = []
    if problems:
        lines.append("**Something needs fixing** before this can be listed:\n")
        lines += ["- " + p for p in problems]
        lines.append("\nEdit this issue (… menu > Edit) to fix it; I check again automatically.")
    else:
        lines.append(ready_text)
    if notes:
        lines.append("\n" + "\n".join("- " + n for n in notes))
    lines.append("\n<sub>Mod submission bot</sub>")
    return "\n".join(lines)


def has_label(event, name):
    return any(l.get("name") == name for l in (event["issue"].get("labels") or []))


def listed_from_this_issue(event, index_path):
    """the index entry this issue already published at the version it asks for (None if not)"""
    form = parse_form(event["issue"].get("body") or "")
    old = next((m for m in load_index(index_path)["mods"] if str(m.get("id", "")).lower() == form["id"]), None)
    if old and old.get("issue") == event["issue"]["number"] and str(old.get("version", "")) == form["version"]:
        return old
    return None


def cmd_check(a, event):
    """only checks (no publishing): for testing a submission by hand"""
    problems, notes, *_ = evaluate(event, a.index)
    open(a.out, "w", encoding="utf-8").write(reply(problems, notes, "✅ **Looks good.**"))
    return 1 if problems else 0


def gh(*args):
    subprocess.run(["gh", *args], check=True)


# (apt1, 2026-12-17) Kade: "I shouldn't need to approve mods for them to be seen, me approves then should just give it a
# approved tag. People should be able to post mods regardless." So a submission that passes the checks is published at
# once (cmd_submit); the maintainer's `approved` label now only gives the mod the ✓ Approved tag (cmd_approve) and taking
# the label off takes the tag away (cmd_unapprove). One exception stays: an update to a mod someone else submitted waits
# for a maintainer, so nobody can take over another person's mod by sending a higher version.
# Exit codes for the workflow: 0 published/changed (commit + push), 1 something to fix, 2 waits for a maintainer,
# 3 nothing to do.
def cmd_submit(a, event):
    if listed_from_this_issue(event, a.index):
        return 3            # an edit to a submission that's already published at this version
    problems, notes, form, data, pictures, info, submitter = evaluate(event, a.index)
    if problems:
        open(a.out, "w", encoding="utf-8").write(reply(problems, notes, ""))
        return 1
    old = next((m for m in load_index(a.index)["mods"] if str(m.get("id", "")).lower() == form["id"]), None)
    prev = (old or {}).get("submitted_by", "")
    if prev and prev.lower() != submitter.lower() and submitter.lower() not in AUTO_APPROVED and not has_label(event, "approved"):
        open(a.out, "w", encoding="utf-8").write(reply([], notes,
            "✅ **Looks good**, but `%s` was first submitted by @%s, so a maintainer has to OK this update before it's "
            "listed. (Maintainer: add the `approved` label to publish it.)" % (form["id"], prev)))
        return 2
    return publish(a, event, form, data, pictures, info, submitter, notes, has_label(event, "approved"))


def set_approved(a, event, value):
    """sets the Approved tag on the mod this issue submitted (by mod id, if it's listed at this version or newer);
    None if it isn't listed yet, False if the tag was already so"""
    form = parse_form(event["issue"].get("body") or "")
    idx = load_index(a.index)
    entry = next((m for m in idx["mods"] if str(m.get("id", "")).lower() == form["id"]), None)
    if not entry or version_key(str(entry.get("version", ""))) < version_key(form["version"]):
        return None
    if bool(entry.get("approved")) == value:
        return False
    entry["approved"] = value
    with open(a.index, "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, indent=2, ensure_ascii=False)
        f.write("\n")
    open(a.out + ".msg", "w", encoding="utf-8").write("%s %s (#%d)" % ("Approve" if value else "Unapprove", entry["id"], event["issue"]["number"]))
    return entry


def cmd_approve(a, event):
    e = set_approved(a, event, True)
    if e:
        open(a.out, "w", encoding="utf-8").write(reply([], [], "✓ **Approved.** %s now has the **✓ Approved** tag in **Mods > Browse**." % e["name"]))
        return 0
    if e is False:
        return 3
    # not listed yet (it was waiting for a maintainer, or it failed before): publish it now, approved
    problems, notes, form, data, pictures, info, submitter = evaluate(event, a.index)
    if problems:
        open(a.out, "w", encoding="utf-8").write(reply(problems, notes, ""))
        return 1
    return publish(a, event, form, data, pictures, info, submitter, notes, True)


def cmd_unapprove(a, event):
    return 0 if set_approved(a, event, False) else 3


def cmd_publish(a, event):
    """the old command (publish with the Approved tag); kept so a run by hand still works"""
    return cmd_approve(a, event)


def publish(a, event, form, data, pictures, info, submitter, notes, approved):
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = a.branch
    tag = "%s-v%s" % (form["id"], form["version"])
    asset = "%s-%s.zip" % (form["id"], form["version"])
    with tempfile.TemporaryDirectory() as td:
        zp = os.path.join(td, asset)
        open(zp, "wb").write(data)
        notes_file = os.path.join(td, "notes.md")
        open(notes_file, "w", encoding="utf-8").write("%s\n\nSubmitted in #%d by @%s." % (form["summary"], event["issue"]["number"], submitter))
        if not a.dry_run:
            gh("release", "create", tag, zp, "--repo", repo, "--title", "%s %s" % (form["name"], form["version"]), "--notes-file", notes_file, "--latest=false")
    shots = []
    img_dir = os.path.join(os.path.dirname(os.path.abspath(a.index)), "images", form["id"])
    os.makedirs(img_dir, exist_ok=True)
    for i, (b, ext) in enumerate(pictures):
        name = "%s-%d.%s" % (form["version"], i + 1, ext)
        open(os.path.join(img_dir, name), "wb").write(b)
        shots.append("https://raw.githubusercontent.com/%s/%s/images/%s/%s" % (repo, branch, form["id"], name))
    entry = {
        "id": form["id"],
        "name": form["name"],
        "author": form["author"] or str(info.get("author", "")) or submitter,
        "version": form["version"],
        "summary": form["summary"],
        "description": form["description"] or str(info.get("description", "")),
        "tags": form["tags"],
        "screenshots": shots,
        "download": "https://github.com/%s/releases/download/%s/%s" % (repo, tag, asset),
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "min_game_version": str(info.get("min_game_version", "")) or form["game_version"],
        "released": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),   # (mb2) Recently Added sorts by it
        "discord": form["discord"] if re.match(r"^https://(\w+\.)?discord(app)?\.com/", form["discord"]) else "",
        "submitted_by": submitter,
        "issue": event["issue"]["number"],
    }
    idx = load_index(a.index)
    old = next((m for m in idx["mods"] if str(m.get("id", "")).lower() == entry["id"]), None)
    # (mb2) an update keeps its download count and its Approved mark; Kade's own are approved
    entry["downloads"] = int((old or {}).get("downloads", 0) or 0)
    entry["approved"] = approved or bool((old or {}).get("approved")) or submitter.lower() in AUTO_APPROVED
    idx["mods"] = [m for m in idx["mods"] if str(m.get("id", "")).lower() != entry["id"]] + [entry]
    with open(a.index, "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, indent=2, ensure_ascii=False)
        f.write("\n")
    open(a.out, "w", encoding="utf-8").write(reply([], notes, "🎉 **Published.** %s %s is now in the mod list: players see it under **Mods > Browse** "
                                                         "(press Refresh if the manager is open).%s" % (form["name"], form["version"],
                                                         " It has the **✓ Approved** tag." if entry["approved"] else
                                                         " A maintainer may also give it the **✓ Approved** tag after a look.")))
    open(a.out + ".msg", "w", encoding="utf-8").write("Add %s %s (#%d)" % (form["id"], form["version"], event["issue"]["number"]))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["check", "submit", "approve", "unapprove", "publish"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--index", default="index.json")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--event", default=os.environ.get("GITHUB_EVENT_PATH", ""))
    ap.add_argument("--dry-run", action="store_true", help="publish without making the release (tests)")
    a = ap.parse_args()
    with open(a.event, encoding="utf-8") as f:
        event = json.load(f)
    return {"check": cmd_check, "submit": cmd_submit, "approve": cmd_approve, "unapprove": cmd_unapprove, "publish": cmd_publish}[a.command](a, event)


if __name__ == "__main__":
    sys.exit(main())
