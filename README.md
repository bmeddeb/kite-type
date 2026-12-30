# Kite Sans and Kite Mono

Two typefaces for the Kite app, made to stay clear at small interface sizes (11 to 15px).
They are modified versions of [Geist and Geist Mono](https://github.com/vercel/geist-font)
with 15 characters redrawn: `a g l t y G K Q R I 0 1 4 7 &`, plus their accented versions.
Everything else is Geist.

**Work in progress, version 0.120.** Uprights and italics, weights 100 to 900.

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
| `tools/draw.py` | The rules that drew the first versions of the 15 characters |
| `redraw.sh` | Starts again from Geist and those rules. Overwrites `sources/` |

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
  [SIL Open Font License 1.1](OFL.txt). Geist uses that licence, and it requires modified
  versions to keep it. You can use, change and ship the fonts, including in commercial
  products, but not sell them on their own.
- **Everything else:** the scripts, tools, CSS and specimen page are under the
  [MIT License](LICENSE).

Based on Geist, Copyright 2024 The Geist Project Authors, commit
`d07fbc10040381664adb11ca590ba9402ee1914c`. Not affiliated with Vercel or with other
fonts named Kite.
