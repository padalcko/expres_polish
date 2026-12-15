# Expres Polish: trust carousel assets

Both localized homepages use the same local `img/trust/*.webp` images. The UI uses grayscale/opacity in CSS and restores the original colors on hover/focus. No external image URL is requested by the production site. Names remain visible if the images are absent. **Do not publish the text-only fallback as the finished logo carousel.**

## One-time preparation

The working environment used for the patch could not retrieve binary images from the internet. This patch contains the design, source URLs and a preparation script, not the finished artwork files. `laser-tech-service` and `gloss-garage` require genuine local files from the respective repositories; their direct logo URLs were not confirmed. The other URLs are identified sources, not guarantees of successful downloads. Verify the images visually before deployment. No mock or generated marks.

Use a Python environment with Pillow and CairoSVG (Cairo required for SVG rendering). These are one-time asset preparation tools, not dependencies of the website or production build. You can override every source with a local original; provide the two missing logos via `--local`:

```sh
python3 scripts/prepare-trust-logos.py \
  --local laser-tech-service=/path/to/original-lts-logo.svg \
  --local gloss-garage=/path/to/original-gloss-garage-logo.png
python3 scripts/prepare-trust-logos.py --check
sh scripts/preflight.sh
```

If a download fails, use the relevant original asset from the source page or a brand-approved copy via `--local SLUG=PATH`. Never substitute an unrelated favicon or screenshot. Asset conversion crops padding and optimizes the original, without recoloring the stored image.

## Source registry

| Slug | Source |
| --- | --- |
| nova-poshta | https://commons.wikimedia.org/wiki/File:Nova_Poshta_2022_logo.png (FEDORIV) |
| lidl | https://commons.wikimedia.org/wiki/File:Lidl-Logo.svg |
| biedronka | https://media.biedronka.pl/presskits/logotypy (no-claim PNG) |
| nestle | https://logohistory.net/wp-content/uploads/2023/06/Nestle-Logo.png (transparent PNG with the full wordmark) |
| lg-energy-solution | https://commons.wikimedia.org/wiki/File:LG_Energy_Solution_logo_EN.svg |
| kaufland | https://commons.wikimedia.org/wiki/File:Kaufland_201x_logo.svg |
| bolt | https://commons.wikimedia.org/wiki/File:Bolt_Technology_Logo_2019.svg (960px PNG preview of original) |
| uber | https://commons.wikimedia.org/wiki/File:Uber_logo_2018.png (original PNG) |
| raccoon-seo-studio | https://lasertechservice.pl/partnerzy/ |
| laser-tech-service | https://lasertechservice.pl/ (original local logo required) |
| lts-market | https://lasertechservice.pl/partnerzy/ |
| velora-studio | https://lasertechservice.pl/partnerzy/ |
| gloss-garage | https://gg-pdr.pl/ (original local logo required) |
| softserve | https://commons.wikimedia.org/wiki/File:SoftServe_logo.png (SoftServe, CC BY 3.0; https://creativecommons.org/licenses/by/3.0/; cropped/converted to WebP) |
| epam | https://commons.wikimedia.org/wiki/File:Effective_Programming_for_America_logo.svg |
| zabka | https://commons.wikimedia.org/wiki/File:Zabka_logo_2020.svg |
| glovo | https://commons.wikimedia.org/wiki/File:Glovo_Logo.svg |
| uber-eats | https://commons.wikimedia.org/wiki/File:Uber_Eats_2020_logo.svg |
| carrefour | https://media.carrefour.pl/zalacznik/919241 (official transparent brand symbol) |
| amazon | https://commons.wikimedia.org/wiki/File:Amazon_2024.svg |

Confirm the correct relationship and permission to display each trademark in the trust section. The wording assumes these are employers of students, not necessarily corporate clients. Do not assert corporate contracts, endorsements or partnerships without confirmation. Review the grayscale/hover use against each brand's usage rules. Make any required attribution visible on the public site before publication.

## Replace the two malformed logos

Run `python3 scripts/prepare-trust-logos.py --refresh bolt --refresh uber` to explicitly replace both files, even if they already exist. Both sources now use PNG to avoid SVG rasterization/viewBox errors. Check the full wordmarks and size before publishing; if the network is unavailable, supply the original PNGs using `--local bolt=PATH --local uber=PATH`. The preparation script writes only after a successful conversion.

## Restore Nestlé artwork

Run `python3 scripts/prepare-trust-logos.py --refresh nestle` to replace any text-only or missing artwork from the transparent PNG source above. Conversion preserves the original colors and aspect ratio and trims only transparent padding. Verify that the birds, nest, and full Nestlé wordmark are visible. Do not report the logo as repaired if the image is still missing or incomplete.
