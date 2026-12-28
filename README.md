# Optimized DNS blocklists

**An eighth of the entries, almost the same blocking.** Big blocklists carry hundreds of thousands of names that
hardly anyone ever looks up. These are three of [HaGeZi's lists](https://github.com/hagezi/dns-blocklists), cut
down every night to the entries that block something people really look up or visit.

| | Full lists | Optimized |
|---|--:|--:|
| Ads and trackers (Pro++) | 280,041 | **39,893** |
| Adult sites (NSFW) | 314,143 | **33,235** |
| Gambling (Mini) | 72,193 | **7,911** |
| **All in one file** | 666,377 | **80,169** |
| Lookups still caught | 100% | **98–99.7%** |

Sizes of 28 December 2026. Today's: [STATS.md](STATS.md).

## Why use it

- **Less memory, faster start.** Made for routers such as the GL.iNet Flint 2 with AdGuard Home, where
  every entry is held in memory and is read again at each start and update.
- **Smaller downloads.** 1.6 MB instead of three big files.
- **Measured, not guessed.** Each night's lists are tested against rankings that were not used to make them.
- **Hidden trackers are kept.** Some trackers hide behind a name of the website itself. No ranking shows
  them, so they are kept by a list from AdGuard.
- **Updates itself**, in the open: one short [Python file](build.py) and a [GitHub Action](.github/workflows/update.yml).

## Use it

In AdGuard Home: **Filters → DNS blocklists → Add blocklist → Add a custom list**, with this address:

    https://raw.githubusercontent.com/mmkaya-ui/optimized-blocklist/main/lists/all-in-one.txt

Then turn off the big lists that it replaces. To switch the topics one by one, add these instead:

    https://raw.githubusercontent.com/mmkaya-ui/optimized-blocklist/main/lists/pro-plus.txt
    https://raw.githubusercontent.com/mmkaya-ui/optimized-blocklist/main/lists/nsfw.txt
    https://raw.githubusercontent.com/mmkaya-ui/optimized-blocklist/main/lists/gambling-mini.txt

AdGuard Home fetches changes by itself: **Settings → General settings → Filters update interval**, 24 hours is a good choice. Pi-hole
(version 6 or 5.16 and later), AdGuard and uBlock Origin read the same files.

## What it does not do

**Rarely visited sites get through.** An entry is left out if no popular name matches it. The figures above are
weighted by popularity; counted by name, 91–99% of the popular names are caught. If a child must not reach
*any* adult site, keep the full NSFW list, or use a family DNS server such as Cloudflare's `1.1.1.3` upstream.

It is no protection against malware either: harmful sites are new and rarely visited. Use HaGeZi's
[Threat Intelligence Feeds](https://github.com/hagezi/dns-blocklists#tif) or a filtering server such as Quad9 for that.

## Compared with HaGeZi's own Mini lists

HaGeZi publishes small versions too, built on the same idea. They keep names from wider rankings (top 10 million)
and the past 12 months. Measured in the same way on 28 December 2026:

| | Entries | Lookups caught | Visits caught |
|---|--:|--:|--:|
| Pro++ | 280,041 | 100% | 100% |
| HaGeZi's Pro++ Mini | 133,646 | 99.8% | 99.9% |
| Pro++ here | 39,893 | 99.7% | 99.3% |

If your device has memory to spare, HaGeZi's Mini is the more thorough choice. Use
this one if size matters more, or for the NSFW list, which has no Mini version.

## How it works

Every night at 02:37 UTC the Action downloads the full lists and keeps the entries that match

- the names looked up most: Cisco Umbrella top 1 million, all of the past 28 days,
- the sites visited most: Chrome's top 1 million websites, the past three months,
- known trackers that hide behind a website's own name: AdGuard's cname-trackers.

If a source is down or suddenly almost empty, the old lists stay. To run it at once: **Actions → Update lists →
Run workflow**. To optimize another list, fork this and add a line to `SOURCES` in [build.py](build.py).

A name is blocked that should not be? The entries are HaGeZi's, so please
[report it there](https://github.com/hagezi/dns-blocklists/issues); the fix arrives here with the next update.

## Licence and credit

Open under [GPL-3.0](LICENSE). Use, change and share it freely, but **keep the credit** to HaGeZi for the entries and
to this project for the selection. The words to use are in [NOTICE.md](NOTICE.md).
