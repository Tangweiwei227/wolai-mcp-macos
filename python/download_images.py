"""Download all images from a wolai page using its signed download URLs."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.request import urlretrieve

sys.path.insert(0, str(Path(__file__).parent))
from wolai_mcp import get_page_blocks  # noqa: E402


def download(page_id: str, out_dir: Path) -> None:
    blocks = get_page_blocks(page_id)
    images = [b for b in blocks if b.get("type") == "image"
              and (b.get("media") or {}).get("download_url")]
    if not images:
        sys.exit(f"No downloadable images found on page {page_id}")

    out_dir.mkdir(parents=True, exist_ok=True)

    for i, b in enumerate(images, 1):
        url = b["media"]["download_url"]
        dim = b.get("dimensions", {})
        ext = "png"
        if "image/jpeg" in url or "jpg" in url.lower():
            ext = "jpg"
        path = out_dir / f"img{i:02d}.{ext}"
        urlretrieve(url, path)
        w = dim.get("original_width", "?")
        h = dim.get("original_height", "?")
        print(f"  {path.name}  {w}x{h}")

    print(f"\nDownloaded {len(images)} images to {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("page_id")
    ap.add_argument("out_dir", nargs="?", default="./wolai_imgs")
    args = ap.parse_args()
    download(args.page_id, Path(args.out_dir))


if __name__ == "__main__":
    main()
