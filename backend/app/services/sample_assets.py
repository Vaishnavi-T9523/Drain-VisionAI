from pathlib import Path
import cv2
import numpy as np


def ensure_sample_drain_images(sample_dir: Path) -> None:
    """
    Generate realistic synthetic urban storm drain inspection PNGs for Demo Mode
    so OpenCV analysis runs on authentic local image files with varying debris
    and ponding characteristics.
    """
    sample_dir.mkdir(parents=True, exist_ok=True)

    specs = [
        ("sample_clear_drain.png", "clear"),
        ("sample_partial_debris.png", "partial"),
        ("sample_severe_clog.png", "severe"),
        ("sample_flooded_inlet.png", "flooded"),
    ]

    for fname, mode in specs:
        fpath = sample_dir / fname
        if fpath.exists():
            continue
        _render_drain_scene(fpath, mode)


def _render_drain_scene(fpath: Path, mode: str) -> None:
    rng = np.random.default_rng(abs(hash(mode)) % (2**32))
    h, w = 480, 640

    # Asphalt / concrete pavement background
    base = np.full((h, w, 3), (88, 92, 98), dtype=np.uint8)
    noise = rng.integers(-14, 15, size=(h, w, 3), dtype=np.int16)
    img = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Curb line along top
    cv2.rectangle(img, (0, 0), (w, 68), (118, 122, 126), -1)
    cv2.line(img, (0, 68), (w, 68), (58, 60, 64), 4)

    # Iron drain grate frame
    gx1, gy1, gx2, gy2 = 130, 110, 510, 385
    cv2.rectangle(img, (gx1 - 12, gy1 - 12), (gx2 + 12, gy2 + 12), (62, 66, 72), -1)
    cv2.rectangle(img, (gx1, gy1), (gx2, gy2), (24, 27, 31), -1)

    # Grate bars (dark voids between steel bars)
    for x in range(gx1 + 14, gx2 - 10, 28):
        cv2.rectangle(img, (x, gy1), (x + 10, gy2), (76, 80, 86), -1)
    for y in range(gy1 + 60, gy2 - 40, 85):
        cv2.rectangle(img, (gx1, y), (gx2, y + 12), (72, 76, 82), -1)

    if mode == "partial":
        # Scattered autumn leaves & twigs around grate edges and center
        for _ in range(95):
            cx = int(rng.integers(gx1 - 35, gx2 + 35))
            cy = int(rng.integers(gy1 - 25, gy2 + 25))
            ax = int(rng.integers(8, 22))
            ay = int(rng.integers(5, 13))
            angle = int(rng.integers(0, 180))
            color = (
                int(rng.integers(18, 52)),   # B
                int(rng.integers(58, 118)),  # G
                int(rng.integers(95, 168)),  # R (amber/brown leaves)
            )
            cv2.ellipse(img, (cx, cy), (ax, ay), angle, 0, 360, color, -1)
        for _ in range(14):
            cx = int(rng.integers(gx1 + 15, gx2 - 15))
            cy = int(rng.integers(gy1 + 15, gy2 - 15))
            cv2.rectangle(img, (cx, cy), (cx + 18, cy + 12), (210, 185, 45), -1)

    elif mode == "severe":
        # Heavy organic mat + mud + synthetic wrappers covering most grate voids
        for _ in range(360):
            cx = int(rng.integers(gx1 - 45, gx2 + 45))
            cy = int(rng.integers(gy1 - 35, gy2 + 35))
            ax = int(rng.integers(10, 28))
            ay = int(rng.integers(7, 17))
            angle = int(rng.integers(0, 180))
            color = (
                int(rng.integers(16, 48)),
                int(rng.integers(52, 110)),
                int(rng.integers(85, 155)),
            )
            cv2.ellipse(img, (cx, cy), (ax, ay), angle, 0, 360, color, -1)
        # Bright plastic bags / bottles / wrappers
        litter_colors = [(230, 190, 40), (45, 70, 225), (220, 230, 240), (35, 195, 220)]
        for _ in range(32):
            cx = int(rng.integers(gx1 - 10, gx2 + 10))
            cy = int(rng.integers(gy1 - 10, gy2 + 10))
            rw = int(rng.integers(18, 42))
            rh = int(rng.integers(14, 30))
            c = litter_colors[int(rng.integers(0, len(litter_colors)))]
            cv2.rectangle(img, (cx, cy), (cx + rw, cy + rh), c, -1)

    elif mode == "flooded":
        # Standing muddy rainwater ponding across the inlet and pavement
        overlay = img.copy()
        cv2.ellipse(overlay, (320, 260), (295, 190), 0, 0, 360, (78, 86, 74), -1)
        img = cv2.addWeighted(overlay, 0.82, img, 0.18, 0)
        # Subtle water ripple arcs + floating debris
        for r in range(35, 210, 32):
            cv2.ellipse(img, (315, 250), (r + 30, int(r * 0.65)), 0, 15, 165, (118, 128, 118), 2)
        for _ in range(55):
            cx = int(rng.integers(110, 530))
            cy = int(rng.integers(120, 390))
            cv2.ellipse(img, (cx, cy), (12, 7), int(rng.integers(0, 180)), 0, 360, (28, 72, 115), -1)

    # Subtle label stamp in corner for clarity
    cv2.imwrite(str(fpath), img)
