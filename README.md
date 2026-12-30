# Kite Sans and Kite Mono

Typefaces for the Kite app, made to stay clear at small interface sizes (11 to 15px).

- **Kite Sans and Kite Mono 0.200:** Latin, Greek symbols and Cyrillic, uprights and italics, weights
  100 to 900. Modified from [Geist and Geist Mono](https://github.com/vercel/geist-font).
- **Kite Sans Hebrew 0.010, first draft:** modified from [Heebo](https://github.com/OdedEzer/heebo).
- **Kite Sans Arabic 0.010, first draft:** Arabic, Persian, Urdu and Kurdish, modified from
  [Vazirmatn](https://github.com/rastikerdar/vazirmatn).

**Work in progress.** The two drafts still need review by people who read those scripts.

## The design language

Fifteen characters set the style, `a g l t y G K Q R I 0 1 4 7 &`, and the rest follow the same rules:

- **Curved ends** (`c e s r S 3 6`) are trimmed back, with an angled cut that opens into the letter.
- **One-sided bars** (`E F L z 2 5`) are cut at the free end, like the bar of `7`.
- **Strokes run straight** where they can (`y 7 R`), and diagonals meet at the stem (`K k`).
- **Lookalikes stay apart:** `I l 1`, `0 O`.
- **Flat stems and closed rounds** (`H n o`) have no loose ends, so they stay as they were.
- **Joining strokes in Arabic** are never cut, so words stay connected.

## Edit the fonts

```bash
./setup.sh
```

```bash
./studio.sh
```

- **Editor:** http://localhost:8000 opens [Fontra](https://fontra.xyz). Open a file ending in
  `.designspace` to see a whole family with its weights.
- **Specimen:** http://localhost:8001/specimen/ compares Kite with Geist. Refresh it after a rebuild.

Saving in Fontra changes `sources/`, and the fonts rebuild a few seconds later. `./build.sh`
does the same by hand.

Working on a remote machine? On a network you trust, give the studio that machine's address and
open it there. It has no password, so anyone who can reach it can edit the fonts:

```bash
./studio.sh 192.0.2.10
```

Browsers block copy and paste of shapes at an address like that. If you need it, or the network
isn't trusted, run the studio as usual and forward both ports, then use the localhost addresses:

```bash
ssh -L 8000:localhost:8000 -L 8001:localhost:8001 your-server
```

## What is here

| Path | What it is |
|---|---|
| `sources/` | The drawings (UFO + designspace). This is the master copy |
| `fonts/` | Built fonts: WOFF2 for the web, TTF for desktop |
| `kite-type.css` | Font faces, and letter spacing for 11 to 15px |
| `specimen/` | Comparison page |
| `tools/draw.py` | The rules for the 15 characters that set the style |
| `tools/language.py` | The same rules for every other character |
| `tools/make_rtl.py` | Builds the Hebrew and Arabic drafts |
| `redraw.sh` | Starts again from the original fonts and those rules. Overwrites `sources/` |

## Alternates

| Setting | Kite Sans | Kite Mono |
|---|---|---|
| `ss03` | l without a tail | l with a flat base |
| `ss05` | I as a plain bar | not available |
| `ss09` | slashed 0, 1 with a base | 0 without a slash |

Kite Mono Italic keeps the handwritten `a`, `g` and `l` from Geist Mono Italic.

## Licence

This repository has two licences:

- **Fonts:** everything in `fonts/`, `sources/` and `specimen/geist/` is under the
  [SIL Open Font License 1.1](OFL.txt). The original fonts use that licence, and it requires
  modified versions to keep it. You can use, change and ship the fonts, including in commercial
  products, but not sell them on their own.
- **Everything else:** the scripts, tools, CSS and specimen page are under the
  [MIT License](LICENSE).

Based on Geist (commit `d07fbc1`), Heebo (`76c7d53`) and Vazirmatn (`082fd58`); their copyright
notices are in [OFL.txt](OFL.txt). Not affiliated with their authors, Vercel, or other fonts named Kite.
