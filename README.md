# Zeen Arts — The Art Collection 2026

*Art that feels alive.* Original hand-painted texture art by **Shehzeen Syed (Zeen Arts)**.

**Website: https://zeenarts.github.io**

This repository holds everything used to make the Zeen Arts catalog and website:

- **Website** (`Website/`): a static site with a home page, a gallery of all 30 artworks, a page per
  artwork (story, size, room mockup, WhatsApp enquiry), About, Contact and a Pay page.
- **Catalog PDFs**: A4 catalogs for sharing and for spiral-bound printing, built from the same data.
- **Artwork images** (`Artwork Images/`): cleaned, cropped photos of every painting.

## Contact

| | |
|---|---|
| WhatsApp | [+91 96864 45120](https://wa.me/919686445120) |
| Instagram | [@zeen_arts_](https://www.instagram.com/zeen_arts_) |
| Facebook | [Zeen Arts](https://www.facebook.com/share/1Dvkc4y1tw/) |
| YouTube | [@zeenarts1](https://youtube.com/@zeenarts1) |

## Folder layout

```
Website/                 the website (open Website/index.html in a browser to preview)
Artwork Images/          final artwork photos (full sets and single panels)
_build/config.py         ALL artwork data: titles, sizes, stories, taglines, crops, contacts, colours
_build/build_site.py     builds the website into Website/
_build/build_pdf.py      builds the catalog PDFs
_build/prep_images.py    crops and straightens the source photos -> _build/processed/
_build/mockups*.py       room mockups (illustrated, styled rooms, photo rooms)
_build/fonts/            Allura, Great Vibes, Montserrat (SIL Open Font License)
_build/rooms/            CC0 room photos used by the photo mockups (sources in rooms/sources.tsv)
WhatsApp Image *.jpeg    original source photos of the paintings
```

## Setup (once)

Needs Python 3.11 or newer.

```bash
cd _build
python3 -m venv .venv
.venv/bin/pip install -r ../requirements.txt
```

## Rebuild everything

```bash
cd _build
.venv/bin/python prep_images.py          # crop/straighten source photos (all artworks; or pass numbers, e.g. 9 10)
.venv/bin/python mockups.py              # illustrated room mockups
.venv/bin/python mockups_styled.py       # styled-room mockups
.venv/bin/python mockups_photo.py        # photo-room mockups
.venv/bin/python build_pdf.py            # main catalog PDF
.venv/bin/python build_pdf.py --share    # smaller PDF for WhatsApp/email
.venv/bin/python build_pdf.py --print-spiral   # A4 print file with spiral-binding gutter
.venv/bin/python build_site.py           # website -> Website/
```

Other PDF variants: `--styled`, `--photo`, `--photo --share`.

## Common edits

**Add or change an artwork:** edit its entry in the `ART` list in `_build/config.py`
(`title`, `size`, `story`, `tagline`, `scene`), then rebuild. A new artwork also needs its photo in
the root folder, a `src=` pointing at it, and an image in `Artwork Images/` named `NN Title.jpg`.

**Change the About text:** edit `about()` in `_build/build_site.py`.

**Switch on online payments:** set these in the `SITE` block at the top of `_build/build_site.py`,
then run `build_site.py` again:

- `upi_id`: your UPI ID (for example `name@okaxis`). The Pay page then shows a UPI QR code and an
  "Open UPI app" button that fills in the amount the buyer types.
- `razorpay_link`: a Razorpay **Payment Page** link set to "customer decides amount". This adds card,
  UPI and netbanking checkout. Create it at [dashboard.razorpay.com](https://dashboard.razorpay.com)
  after completing Razorpay KYC.

Prices are never shown on the website ("price on request"). Buyers agree the price on WhatsApp,
then pay the agreed amount on the Pay page and send a screenshot.

## Artwork presentation (website)

The website shows each painting with a gentle tone lift (slightly richer contrast and colour) in a thin oak
floating frame, and in a realistic room at true scale.

```bash
cd _build
.venv/bin/python mockups_real.py web      # frames + room mockups -> _build/web_assets/
.venv/bin/python build_site.py            # website -> Website/
```

- `mockups_real.py` picks a room for each painting by size and brightness, removes the room photo's original
  picture, hangs the painting at the right height with soft shadows, and matches the room's colour and grain.
- Room photos are in `_build/rooms/` (sources and licences in `rooms/sources.tsv`). The warm rooms are free-to-use
  photos from Unsplash (Unsplash License). The other rooms are Creative Commons Zero / public domain.
- To change the frame, edit `FRAMES` / `ROOM` at the top of `mockups_real.py`.

## Publishing the website for free

The site is plain HTML/CSS, so any static host works:

| Host | Free address | How |
|---|---|---|
| GitHub Pages (in use) | `zeenarts.github.io` | Deploys automatically on every push to `main` via `.github/workflows/pages.yml` |
| Netlify | `name.netlify.app` | Drag the `Website/` folder onto app.netlify.com/drop |
| Cloudflare Pages | `name.pages.dev` | Connect the repo, build output directory `Website` |
| Vercel | `name.vercel.app` | Import the repo, output directory `Website` |

All four give free HTTPS and let you add your own domain later.

## Licence

The code is free to reuse. The **artworks, photos and stories are © Shehzeen Syed (Zeen Arts)**
and may not be reused without permission.
