#!/usr/bin/env python3
"""fox_safari sync: keeps the generated parts of the theme in step with your bookmark toolbar.

What it does (all inside your Firefox profile, never touches places.sqlite except for reading a copy):
  --pinned   write the toolbar bookmarks as pinned shortcuts into user.js (block "favorites") and
             generate icon rules for the new-tab tiles in chrome/userContent.css
  --icons    download high-resolution icons (apple-touch-icon / SVG) for the toolbar bookmarks into
             chrome/icons/ (needs network; already downloaded icons are kept)
  always     generate the high-resolution bookmark icon rules in chrome/userChrome.css from
             chrome/icons/icons.json

Usage:  python3 -I foxsync.py [--pinned] [--icons] [--profile PATH]
Profile: --profile, else $FF_PROFILE, else the default profile from profiles.ini.
Restart Firefox (Cmd+Q) afterwards: user.js and the CSS are only read at startup.
"""
import argparse, configparser, json, os, re, shutil, sqlite3, struct, subprocess, sys, tempfile
from urllib.parse import urljoin, urlparse

MAX_SITES = 48  # 4 rows x 12 tiles
FF_ROOT = os.path.expanduser("~/Library/Application Support/Firefox")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
DARK_FILTER = "grayscale(1) invert(1) contrast(.5) brightness(1.2)"


def find_profile(explicit=None):
    p = explicit or os.environ.get("FF_PROFILE")
    if p:
        p = os.path.expanduser(p)
        if not os.path.isdir(p):
            sys.exit("Profile does not exist: %s" % p)
        return p
    ini = configparser.RawConfigParser()
    ini.read(os.path.join(FF_ROOT, "profiles.ini"))
    for sec in ini.sections():  # [Install...] holds the profile the installed Firefox really uses
        if sec.startswith("Install") and ini.has_option(sec, "Default"):
            return os.path.join(FF_ROOT, ini.get(sec, "Default"))
    for sec in ini.sections():
        if ini.has_option(sec, "Default") and ini.get(sec, "Default") == "1" and ini.has_option(sec, "Path"):
            return os.path.join(FF_ROOT, ini.get(sec, "Path"))
    sys.exit("Could not find the default Firefox profile (pass --profile or set FF_PROFILE).")


def read(path):
    return open(path, encoding="utf-8").read() if os.path.exists(path) else ""


def write_if_changed(path, text):
    if read(path) == text:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)
    return True


def replace_block(text, name, body, comment_style):
    """Replace the block between BEGIN/END markers called `name` (append it when missing)."""
    if comment_style == "css":
        begin, end = "/* BEGIN %s */" % name, "/* END %s */" % name
    else:
        begin, end = "// BEGIN %s" % name, "// END %s" % name
    block = "%s\n%s\n%s" % (begin, body.rstrip("\n"), end) if body.strip() else "%s\n%s" % (begin, end)
    i = text.find(begin if comment_style != "css" else "/* BEGIN %s" % name)
    j = text.find(end)
    if i != -1 and j != -1 and j > i:
        return text[:i] + block + text[j + len(end):]
    return text.rstrip("\n") + "\n\n" + block + "\n"


def toolbar_sites(profile):
    tmp = tempfile.mkdtemp()
    try:
        for f in ("places.sqlite", "places.sqlite-wal"):
            src = os.path.join(profile, f)
            if os.path.exists(src):
                shutil.copy(src, tmp)
        db = sqlite3.connect(os.path.join(tmp, "places.sqlite"))
        rows = db.execute(
            "select b.title, p.url from moz_bookmarks b join moz_places p on p.id = b.fk "
            "where b.parent = (select id from moz_bookmarks where guid = 'toolbar_____') order by b.position"
        ).fetchall()
        db.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return [(t, u) for t, u in rows if u.startswith(("http://", "https://")) and t]


def slug(host):
    return re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-")


# ---------- icons ----------

def curl(url, dest=None, max_bytes=3_000_000):
    cmd = ["curl", "-sL", "--max-time", "15", "--max-filesize", str(max_bytes), "-A", UA, "-w", "%{http_code} %{content_type}"]
    cmd += ["-o", dest] if dest else ["-o", "-"]
    r = subprocess.run(cmd + [url], capture_output=True)
    if dest:
        out = r.stdout.decode("utf-8", "replace").strip()
        code, _, ctype = out.partition(" ")
        return (int(code) if code.isdigit() else 0), ctype
    return r.stdout


def find_icon_candidates(base_url, html):
    cands = []
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        attrs = dict((k.lower(), v) for k, v in re.findall(r'([\w-]+)\s*=\s*["\']([^"\']*)["\']', tag))
        rel = attrs.get("rel", "").lower()
        if "icon" not in rel or "mask-icon" in rel or not attrs.get("href"):
            continue
        href = urljoin(base_url, attrs["href"])
        m = re.search(r"(\d+)\s*x\s*(\d+)", attrs.get("sizes", ""))
        size = int(m.group(1)) if m else 0
        if attrs.get("type", "") == "image/svg+xml" or href.split("?")[0].lower().endswith(".svg") or attrs.get("sizes", "") == "any":
            size = max(size, 512)
        elif "apple-touch" in rel:
            size = max(size, 180)
        cands.append((size, href))
    cands.sort(key=lambda c: -c[0])
    origin = "{0.scheme}://{0.netloc}".format(urlparse(base_url))
    return [h for _, h in cands] + [origin + "/apple-touch-icon.png"]


def sniff(path):
    """Return (ext, px) for a usable icon file, else None."""
    head = open(path, "rb").read(2048)
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        w, h = struct.unpack(">II", head[16:24])
        return ("png", min(w, h)) if min(w, h) >= 64 else None
    if b"<svg" in head.lower():
        return ("svg", 512)
    return None


def fetch_icon(origin_url, dest_base):
    tmp = dest_base + ".tmp"
    page = curl(origin_url + "/", max_bytes=1_500_000).decode("utf-8", "replace")
    for href in find_icon_candidates(origin_url + "/", page):
        code, _ = curl(href, tmp)
        if code == 200 and os.path.exists(tmp):
            kind = sniff(tmp)
            if kind:
                final = "%s.%s" % (dest_base, kind[0])
                os.replace(tmp, final)
                return final, kind[1]
        if os.path.exists(tmp):
            os.remove(tmp)
    return None


def brightness(path):
    """Mean brightness (0-255) of the non-transparent pixels of a PNG, or None. Uses macOS sips."""
    if not path.endswith(".png"):
        return None
    bmp = tempfile.mktemp(suffix=".bmp")
    try:
        r = subprocess.run(["sips", "-s", "format", "bmp", "-z", "32", "32", path, "--out", bmp], capture_output=True)
        if r.returncode or not os.path.exists(bmp):
            return None
        b = open(bmp, "rb").read()
        off = struct.unpack_from("<I", b, 10)[0]
        w, h, _, bpp = struct.unpack_from("<iihh", b, 18)
        if bpp not in (24, 32):
            return None
        bs = bpp // 8
        row = (w * bs + 3) // 4 * 4
        tot = n = 0
        for y in range(abs(h)):
            for x in range(w):
                o = off + y * row + x * bs
                a = b[o + 3] if bs == 4 else 255
                if a > 128:
                    tot += 0.299 * b[o + 2] + 0.587 * b[o + 1] + 0.114 * b[o]
                    n += 1
        return tot / n if n else None
    except (OSError, struct.error):
        return None
    finally:
        if os.path.exists(bmp):
            os.remove(bmp)


def download_icons(profile, sites, manifest):
    icons_dir = os.path.join(profile, "chrome", "icons")
    os.makedirs(icons_dir, exist_ok=True)
    done = missing = 0
    seen = set()
    for title, url in sites:
        p = urlparse(url)
        host = p.hostname
        if host in seen:
            continue
        seen.add(host)
        cur = manifest.get(host)
        if cur and os.path.exists(os.path.join(icons_dir, cur["file"])):
            continue
        got = fetch_icon("%s://%s" % (p.scheme, p.netloc), os.path.join(icons_dir, slug(host)))
        if not got:
            missing += 1
            print("  no icon: %s (%s)" % (title, host))
            continue
        path, px = got
        lum = brightness(path)
        manifest[host] = {"file": os.path.basename(path), "title": title, "dark": bool(lum is not None and lum < 55)}
        done += 1
        print("  icon: %s (%s, %d px%s)" % (title, host, px, ", dark" if manifest[host]["dark"] else ""))
    return done, missing


# ---------- generated CSS / user.js ----------

def chrome_icon_rules(manifest):
    lines = ["/* generated by tools/foxsync.py from chrome/icons/icons.json - do not edit by hand */"]
    dark = ["/* generated by tools/foxsync.py - dark icons are inverted in graphite mode so the symbol stays light on the dark tile */",
            '@media -moz-pref("userchrome.graphite") {']
    nd = 0
    for host in sorted(manifest):
        m = manifest[host]
        sel = '#PlacesToolbarItems > .bookmark-item[image*="://%s/"] .toolbarbutton-icon' % host
        lines.append('%s { content: url("icons/%s") !important; }   /* %s */' % (sel, m["file"], m.get("title", host)))
        if m.get("dark"):
            nd += 1
            dark.append('  %s { filter: %s !important; }   /* %s */' % (sel, DARK_FILTER, m.get("title", host)))
    dark.append("}")
    return "\n".join(lines), ("\n".join(dark) if nd else "/* no dark icons */")


def content_icon_rules(shown, manifest):
    lines = ["/* generated by tools/foxsync.py - do not edit by hand */", '@-moz-document url("about:newtab"), url("about:home") {']
    n = 0
    for title, url in shown:
        host = urlparse(url).hostname
        m = manifest.get(host)
        if not m:
            continue
        n += 1
        sel = '.top-site-outer a.top-site-button[href*="://%s/"] .icon-wrapper' % host
        lines.append('  %s { background: url("icons/%s") center / contain no-repeat !important; }   /* %s */' % (sel, m["file"], title))
        lines.append("  %s::before { content: none !important; }" % sel)
        lines.append("  %s > * { display: none !important; }" % sel)
        if m.get("dark"):
            lines.append('  @media -moz-pref("userchrome.graphite") { %s { filter: %s !important; } }' % (sel, DARK_FILTER))
    lines.append("}")
    return "\n".join(lines), n


def pinned_block(shown):
    pinned = json.dumps([{"url": u, "label": t} for t, u in shown], ensure_ascii=False)
    return "\n".join([
        'user_pref("browser.newtabpage.activity-stream.feeds.topsites", true);',
        'user_pref("browser.newtabpage.activity-stream.topSitesRows", 4);',
        'user_pref("browser.newtabpage.activity-stream.topSitesMaxSitesPerRow", 12);',
        'user_pref("browser.newtabpage.activity-stream.showSponsoredTopSites", false);',
        'user_pref("browser.newtabpage.pinned", %s);' % json.dumps(pinned, ensure_ascii=False),
    ])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile")
    ap.add_argument("--pinned", action="store_true", help="write the favorites (new tab tiles) into user.js and userContent.css")
    ap.add_argument("--icons", action="store_true", help="download high-resolution icons for the toolbar bookmarks")
    a = ap.parse_args()

    profile = find_profile(a.profile)
    chrome = os.path.join(profile, "chrome")
    sites = toolbar_sites(profile)
    manifest_path = os.path.join(chrome, "icons", "icons.json")
    manifest = json.loads(read(manifest_path) or "{}")
    changed = False

    if a.icons:
        print("Downloading icons for %d toolbar bookmarks..." % len(sites))
        done, missing = download_icons(profile, sites, manifest)
        print("Icons: %d new, %d without a usable high-resolution icon." % (done, missing))
        changed |= write_if_changed(manifest_path, json.dumps(manifest, indent=1, ensure_ascii=False, sort_keys=True) + "\n")

    # drop manifest entries whose file was deleted by hand
    manifest = {h: m for h, m in manifest.items() if os.path.exists(os.path.join(chrome, "icons", m["file"]))}

    cp = os.path.join(chrome, "userChrome.css")
    if os.path.exists(cp):
        light, dark = chrome_icon_rules(manifest)
        t = replace_block(read(cp), "bookmark-icons", light, "css")
        t = replace_block(t, "dark-icons", dark, "css")
        changed |= write_if_changed(cp, t)

    n_tiles = 0
    if a.pinned:
        shown, cut = sites[:MAX_SITES], sites[MAX_SITES:]
        uj = os.path.join(profile, "user.js")
        changed |= write_if_changed(uj, replace_block(read(uj), "fox_safari favorites", pinned_block(shown), "js"))
        css, n_tiles = content_icon_rules(shown, manifest)
        ucp = os.path.join(chrome, "userContent.css")
        if os.path.exists(ucp):
            changed |= write_if_changed(ucp, replace_block(read(ucp), "favorites-icons", css, "css"))
        print("Favorites: %d shortcuts, %d with a high-resolution icon." % (len(shown), n_tiles))
        if cut:
            print("Did not fit (limit %d): %s" % (MAX_SITES, ", ".join(t for t, _ in cut)))

    print("Profile:", profile)
    print("Changed - quit (Cmd+Q) and reopen Firefox to apply." if changed else "No change.")


if __name__ == "__main__":
    main()
