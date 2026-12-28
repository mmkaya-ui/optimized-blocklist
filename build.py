#!/usr/bin/env python3
"""Cuts big DNS blocklists down to the entries that block something in practice.

An entry stays if it blocks at least one name that people really look up or visit:
  - Cisco Umbrella top 1 million: the names looked up most, on any of the past 28 days
  - Chrome's top 1 million websites (CrUX): the sites visited most, from the past three months
  - AdGuard's list of trackers that hide behind a name of the website itself: nobody looks these up
    directly, so no ranking shows them, but AdGuard Home finds them in the answer
Everything else in the big lists is left out. Needs only Python; writes lists/*.txt and STATS.md.

Copyright 2026 mmkaya-ui. GPL-3.0, with credit required: see NOTICE.md.
"""
import concurrent.futures, datetime, gzip, io, os, sys, time, urllib.error, urllib.request, zipfile

HAGEZI = "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/wildcard/"
UMBRELLA = "https://s3-us-west-1.amazonaws.com/umbrella-static/top-1m-{}.csv.zip"
CRUX = "https://raw.githubusercontent.com/zakird/crux-top-lists/main/data/global/{}.csv.gz"
CLOAKED = "https://raw.githubusercontent.com/AdguardTeam/cname-trackers/master/data/combined_original_trackers_justdomains.txt"

# output name: (title, source). To optimize another list, add a line here.
SOURCES = {
    "pro-plus": ("HaGeZi Pro++", HAGEZI + "pro.plus-onlydomains.txt"),
    "nsfw": ("HaGeZi NSFW", HAGEZI + "nsfw-onlydomains.txt"),
    "gambling-mini": ("HaGeZi Gambling Mini", HAGEZI + "gambling.mini-onlydomains.txt"),
}
HOME = "https://github.com/" + os.environ.get("GITHUB_REPOSITORY", "mmkaya-ui/optimized-blocklist")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists")


def get(url, optional=False):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if optional and e.code in (403, 404):
                return None  # not published (yet)
            error = e
        except OSError as e:
            error = e
        time.sleep(5 * 2**attempt)
    sys.exit(f"cannot get {url}: {error}")


def parents(name):
    """a.b.com -> a.b.com, b.com, com"""
    out = [name]
    while "." in name:
        name = name.split(".", 1)[1]
        out.append(name)
    return out


def umbrella(day):
    data = get(UMBRELLA.format(day.isoformat()), optional=True)
    if data is None:
        return None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        rows = z.read(z.namelist()[0]).decode().split()
    return [(int(r), n.lower()) for r, n in (row.split(",", 1) for row in rows)]


def crux(month):
    data = get(CRUX.format(month), optional=True)
    if data is None:
        return None
    rows = gzip.decompress(data).decode().split()[1:]
    return [(int(r), o.split("//", 1)[1].split(":")[0].lower()) for o, r in (row.rsplit(",", 1) for row in rows)]


def newest(found, what, need):
    found = [f for f in found if f]
    if len(found) < need:
        sys.exit(f"too few rankings from {what}: {len(found)}")
    return found


def rankings():
    today = datetime.datetime.now(datetime.timezone.utc).date()
    # Umbrella publishes two days late. Every day counts, not a sample: otherwise names that are looked
    # up only on some days would be blocked one night and let through the next.
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        days = newest(pool.map(umbrella, (today - datetime.timedelta(days=d) for d in range(1, 31))), "Umbrella", 14)[:28]
    months, m = [], today.replace(day=1)
    for _ in range(4):
        months.append(f"{m:%Y%m}")
        m = (m - datetime.timedelta(days=1)).replace(day=1)
    return days, newest((crux(m) for m in months), "CrUX", 2)[:3]


def entry(domains, name):
    """The widest entry that blocks this name, or None."""
    for n in reversed(parents(name)):
        if n in domains:
            return n


def pick(domains, tables, cloaked):
    names = {name for table in tables for _, name in table} | cloaked
    return {entry(domains, name) for name in names} - {None}


def caught(full, small, table):
    """The part of the traffic blocked by the full list that the small one blocks too."""
    a = b = 0.0
    for rank, name in table:
        if entry(full, name):
            a += 1 / rank
            b += (1 / rank) if entry(small, name) else 0
    return b / a if a else 1.0


def write(name, title, domains, sources):
    path = os.path.join(OUT, name + ".txt")
    if os.path.exists(path):
        old = sum(1 for line in open(path) if line.startswith("||"))
        if len(domains) < old / 2:  # a broken source must not switch off the blocking
            sys.exit(f"{name} would shrink from {old} to {len(domains)} entries; keeping the old one")
    with open(path, "w") as f:
        f.write(f"! Title: {title} Optimized\n")
        f.write("! Description: Only the entries that block something people really look up.\n")
        f.write("! Expires: 1 day\n! License: GPL-3.0, credit required, see NOTICE.md\n")
        f.write(f"! Homepage: {HOME}\n! Selection: mmkaya-ui. Entries: HaGeZi, https://github.com/hagezi/dns-blocklists\n")
        f.write(f"! Last modified: {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC\n")
        for s in sources:
            f.write(f"! Cut from: {s}\n")
        f.write(f"! Number of entries: {len(domains)}\n")
        f.writelines(f"||{d}^\n" for d in sorted(domains))


def main():
    os.makedirs(OUT, exist_ok=True)
    days, months = rankings()
    cloaked = {l.strip().lower() for l in get(CLOAKED).decode().splitlines() if l.strip() and not l.startswith("#")}
    everything, total, rows, results = set(), 0, [], []
    for name, (title, url) in SOURCES.items():
        lines = (l.strip().lower() for l in get(url).decode().splitlines())
        full = {l for l in lines if l and not l.startswith("#") and "." in l}
        if len(full) < 1000:
            sys.exit(f"{url} has only {len(full)} entries")
        # judged by the newest rankings with a list that was made without them, nor the week before them
        trial = pick(full, days[7:] + months[1:], cloaked)
        rows.append((title, len(full), caught(full, trial, days[0]), caught(full, trial, months[0])))
        small = pick(full, days + months, cloaked)
        results.append((name, title, small, [url]))
        everything |= small
        total += len(full)
    # an entry already blocks everything below it
    everything = {d for d in everything if not any(p in everything for p in parents(d)[1:])}
    results.append(("all-in-one", "HaGeZi Pro++, NSFW and Gambling Mini", everything, [u for _, u in SOURCES.values()]))
    for r in results:
        write(*r)
    with open(os.path.join(os.path.dirname(OUT), "STATS.md"), "w") as f:
        f.write("| List | Full | Optimized | Share | DNS lookups caught | Website visits caught |\n|---|--:|--:|--:|--:|--:|\n")
        for (title, n, u, c), (_, _, small, _) in zip(rows, results):
            f.write(f"| {title} | {n:,} | {len(small):,} | {len(small)/n:.0%} | {u:.1%} | {c:.1%} |\n")
        f.write(f"| **All in one** | {total:,} | {len(everything):,} | {len(everything)/total:.0%} | | |\n\n")
        f.write("Caught: of the popular names that the full list blocks, weighted by popularity, the part that the\n"
                "optimized list blocks too. Measured with the newest rankings, on lists made without the newest week or month.\n")
    print(open(os.path.join(os.path.dirname(OUT), "STATS.md")).read())


main()
