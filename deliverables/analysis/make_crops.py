"""Generate deterministic close-up crops of dashboard defects for the business report appendix."""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "evidence" / "screenshots"
OUT = ROOT / "evidence" / "figures"

CROPS = {
    "crop_nav_truncation.png": ("p1_overview.png", (975, 90, 1915, 165)),
    "crop_pipeline_blank_cards.png": ("p4_pipeline.png", (80, 268, 1912, 396)),
    "crop_pipeline_empty_visuals.png": ("p4_pipeline.png", (80, 775, 1912, 1110)),
    "crop_lag_truncated_chart.png": ("p08_lag.png", (80, 412, 692, 760)),
    "crop_coherence_blank_kpi.png": ("p11_coherence.png", (1488, 265, 1918, 398)),
    "crop_coherence_empty_scatter.png": ("p11_coherence.png", (80, 780, 700, 1110)),
}


def main() -> None:
    for name, (src, box) in CROPS.items():
        with Image.open(SHOTS / src) as image:
            crop = image.crop(box)
        crop.save(OUT / name, dpi=(300, 300))
        print(f"{name}: {crop.width}x{crop.height} from {src} {box}")


if __name__ == "__main__":
    main()
