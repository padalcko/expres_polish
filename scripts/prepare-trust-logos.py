#!/usr/bin/env python3
"""One-off asset preparation. Not called by the site build. See docs/trust-logos.md."""
from pathlib import Path
import argparse
import io
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'img' / 'trust'
W = 'https://upload.wikimedia.org/wikipedia/commons/'
SOURCES = {
    'nova-poshta': W + '6/63/Nova_Poshta_2022_logo.png',
    'lidl': W + '9/91/Lidl-Logo.svg',
    'biedronka': 'https://prowly-prod.s3.eu-west-1.amazonaws.com/uploads/8222/assets/147468/original-26306b7177f0be2509e0e785e9b7e1c4.png',
    'nestle': 'https://logohistory.net/wp-content/uploads/2023/06/Nestle-Logo.png',
    'lg-energy-solution': W + '4/42/LG_Energy_Solution_logo_EN.svg',
    'kaufland': W + '4/44/Kaufland_201x_logo.svg',
    'bolt': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8a/Bolt_Technology_Logo_2019.svg/960px-Bolt_Technology_Logo_2019.svg.png',
    'uber': W + 'c/cc/Uber_logo_2018.png',
    'raccoon-seo-studio': 'https://lasertechservice.pl/img/partnerzy/raccoon-seo-studio-logo.webp',
    'laser-tech-service': None,
    'lts-market': 'https://lasertechservice.pl/img/partnerzy/lts-market-logo.webp',
    'velora-studio': 'https://lasertechservice.pl/img/partnerzy/velora-studio-logo.svg',
    'gloss-garage': None,
    'softserve': W + '8/84/SoftServe_logo.png',
    'epam': W + '7/72/Effective_Programming_for_America_logo.svg',
    'zabka': W + 'd/d3/Zabka_logo_2020.svg',
    'glovo': W + '9/9e/Glovo_Logo.svg',
    'uber-eats': W + 'b/b3/Uber_Eats_2020_logo.svg',
    'carrefour': 'https://cdn-netpr.pl/file/attachment/919241/e3/logo_carrefour_bez_tla.png',
    'amazon': W + '0/06/Amazon_2024.svg',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local', action='append', default=[], metavar='SLUG=PATH', help='Use an original local logo instead of a download; required for laser-tech-service and gloss-garage.')
    parser.add_argument('--refresh', action='append', choices=sorted(SOURCES), default=[], help='Replace an existing asset from its source; repeat for multiple logos.')
    parser.add_argument('--check', action='store_true', help='Only verify the registered local WebP files; no network.')
    args = parser.parse_args()
    try:
        from PIL import Image, ImageChops, ImageOps
    except ImportError:
        parser.error('Asset preparation requires Pillow (not a site/build dependency).')
    overrides = {}
    for spec in args.local:
        slug, sep, path = spec.partition('=')
        if not sep or slug not in SOURCES or not path:
            parser.error('Expected --local KNOWN-SLUG=PATH')
        overrides[slug] = Path(path).expanduser()
    OUT.mkdir(parents=True, exist_ok=True)
    failures = []
    for slug, url in SOURCES.items():
        dst = OUT / (slug + '.webp')
        try:
            if not args.check and (slug in overrides or slug in args.refresh or not dst.exists()):
                if slug in overrides:
                    raw = overrides[slug].read_bytes()
                elif url:
                    req = urllib.request.Request(url, headers={'User-Agent':'ExpresPolish-LogoPreparation/1.0 (expres-polish.pl; one-off asset import)'})
                    with urllib.request.urlopen(req, timeout=25) as response:
                        raw = response.read(8_000_001)
                else:
                    raise ValueError('Provide the original asset via --local ' + slug + '=PATH')
                if len(raw) > 8_000_000:
                    raise ValueError('Source exceeds 8 MB')
                if b'<svg' in raw[:4096].lower():
                    try:
                        import cairosvg
                    except ImportError:
                        raise ValueError('SVG conversion requires CairoSVG (asset preparation only)')
                    raw = cairosvg.svg2png(bytestring=raw, output_width=640)
                im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGBA')
                # Crop only transparent padding or near-white borders, never redraw a mark.
                alpha = im.getchannel('A')
                bbox = alpha.getbbox()
                if bbox and alpha.getextrema()[0] < 255:
                    im = im.crop(bbox)
                elif alpha.getextrema() == (255, 255):
                    rgb = im.convert('RGB')
                    if all(min(rgb.getpixel(pt)) > 240 for pt in [(0, 0), (rgb.width-1, 0), (0, rgb.height-1), (rgb.width-1, rgb.height-1)]):
                        diff = ImageChops.difference(rgb, Image.new('RGB', rgb.size, 'white')).convert('L')
                        bbox = diff.point(lambda x: 255 if x > 24 else 0).getbbox()
                        if bbox:
                            im = im.crop(bbox)
                im.thumbnail((480, 320), Image.Resampling.LANCZOS)
                if min(im.size) < 8:
                    raise ValueError('Source too small or invalid')
                temp = dst.with_suffix('.tmp')
                im.save(temp, 'WEBP', lossless=True, method=6)
                temp.replace(dst)
            with Image.open(dst) as image:
                if image.format != 'WEBP' or min(image.size) < 8:
                    raise ValueError('Invalid WebP file')
                image.verify()
            print('OK', dst.relative_to(ROOT))
        except Exception as exc:
            failures.append(slug)
            print(f'FAIL {slug}: {exc}', file=sys.stderr)
    if failures:
        print(f'{len(SOURCES)-len(failures)}/{len(SOURCES)} logos ready; {len(failures)} missing/invalid. Do not publish.', file=sys.stderr)
        return 1
    print(f'{len(SOURCES)}/{len(SOURCES)} local brand assets ready. Confirm the artwork and permission to use before publishing.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
