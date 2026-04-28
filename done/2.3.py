import math
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

PICO8_HEX = [
    "1D2B53", "7E2553", "008751", "AB5236", "5F574F",
    "C2C3C7", "FFF1E8", "FF004D", "FFA300", "FFEC27",
    "00E436", "29ADFF", "83769C", "FF77A8", "FFCCAA"
]

PALETTE_HEX = ["000000"] + PICO8_HEX


def hex_to_rgb01(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))


CMAP = ListedColormap([hex_to_rgb01(c) for c in PALETTE_HEX])


def apply_symmetry(arr, mode):
    h, w = arr.shape

    if mode == "vertical":
        left = arr[:, : (w + 1) // 2]
        if w % 2 == 0:
            right = np.fliplr(left)
        else:
            right = np.fliplr(left[:, :-1])
        return np.hstack([left, right])

    if mode == "horizontal":
        top = arr[: (h + 1) // 2, :]
        if h % 2 == 0:
            bottom = np.flipud(top)
        else:
            bottom = np.flipud(top[:-1, :])
        return np.vstack([top, bottom])

    if mode == "both":
        return apply_symmetry(apply_symmetry(arr, "vertical"), "horizontal")

    if mode == "rotational":
        result = arr.copy()
        for r in range(h):
            for c in range(w):
                rr, cc = h - 1 - r, w - 1 - c
                if (r > rr) or (r == rr and c > cc):
                    continue
                result[rr, cc] = result[r, c]
        return result

    if mode == "diag":
        if h != w:
            return arr
        result = arr.copy()
        for r in range(h):
            for c in range(r + 1, w):
                result[c, r] = result[r, c]
        return result

    if mode == "anti_diag":
        if h != w:
            return arr
        result = arr.copy()
        for r in range(h):
            for c in range(w):
                if r + c >= h - 1:
                    continue
                rr, cc = h - 1 - c, h - 1 - r
                result[rr, cc] = result[r, c]
        return result

    return arr


def available_modes(rows, cols):
    modes = ["vertical", "horizontal", "both", "rotational"]
    if rows == cols:
        modes += ["diag", "anti_diag"]
    return modes


def random_base_mask(rows, cols, rng):
    y, x = np.indices((rows, cols))

    cx = (cols - 1) / 2
    cy = (rows - 1) / 2

    nx = np.abs(x - cx) / max(cx, 1)
    ny = np.abs(y - cy) / max(cy, 1)

    p = 0.22 + 0.38 * (1 - 0.5 * (nx + ny))
    p = np.clip(p, 0.10, 0.75)

    return rng.random((rows, cols)) < p


def generate_sprite(rows=8, cols=8, rng=None):
    if rng is None:
        rng = np.random.default_rng()

    modes = available_modes(rows, cols)

    if rows == cols:
        weights = np.array([3, 2, 4, 2, 1, 1], dtype=float)
    else:
        weights = np.array([3, 2, 4, 2], dtype=float)

    mode = rng.choice(modes, p=weights / weights.sum())

    for _ in range(30):
        mask = random_base_mask(rows, cols, rng)
        mask = apply_symmetry(mask.astype(np.uint8), mode).astype(bool)
        density = mask.mean()
        if 0.18 <= density <= 0.75:
            break

    color_ids = rng.choice(np.arange(1, len(PALETTE_HEX)), size=3, replace=False)
    main_color, second_color, accent_color = color_ids
    style = rng.choice([0, 1, 2], size=(rows, cols), p=[0.55, 0.25, 0.20])
    style = apply_symmetry(style, mode)
    sprite = np.zeros((rows, cols), dtype=np.uint8)
    sprite[mask & (style == 0)] = main_color
    sprite[mask & (style == 1)] = second_color
    sprite[mask & (style == 2)] = accent_color
    if rng.random() < 0.7:
        eye_seed = np.zeros((rows, cols), dtype=np.uint8)
        rr = int(rng.integers(1, max(2, rows // 2 + 1)))
        cc = int(rng.integers(0, cols))
        eye_seed[rr, cc] = 1
        eye_mask = apply_symmetry(eye_seed, mode).astype(bool)
        eye_mask &= mask
        white_id = PALETTE_HEX.index("FFF1E8")
        if 1 <= eye_mask.sum() <= max(2, cols):
            sprite[eye_mask] = white_id
    return sprite, mode


def upscale_sprite(sprite, scale=2):
    return np.kron(sprite, np.ones((scale, scale), dtype=np.uint8))


def generate_sprite_sheet(
    count=200,
    rows=8,
    cols=8,
    sprites_per_row=20,
    scale=2,
    padding=2,
    seed=42
):
    rng = np.random.default_rng(seed)

    cell_h = rows * scale
    cell_w = cols * scale

    sheet_rows = math.ceil(count / sprites_per_row)
    sheet_h = sheet_rows * cell_h + (sheet_rows - 1) * padding
    sheet_w = sprites_per_row * cell_w + (sprites_per_row - 1) * padding

    sheet = np.zeros((sheet_h, sheet_w), dtype=np.uint8)
    used_modes = []

    for i in range(count):
        sprite, mode = generate_sprite(rows, cols, rng)
        sprite_big = upscale_sprite(sprite, scale=scale)

        row = i // sprites_per_row
        col = i % sprites_per_row

        y0 = row * (cell_h + padding)
        x0 = col * (cell_w + padding)

        sheet[y0:y0 + cell_h, x0:x0 + cell_w] = sprite_big
        used_modes.append(mode)

    return sheet, used_modes


def show_like_example(sheet):
    h, w = sheet.shape

    fig, ax = plt.subplots(figsize=(12, 7))

    ax.imshow(
        sheet,
        cmap=CMAP,
        interpolation="nearest",
        origin="upper"
    )

    ax.set_xticks(np.arange(0, w + 1, 50))
    ax.set_yticks(np.arange(0, h + 1, 20))

    ax.set_xlim(0, w - 1)
    ax.set_ylim(h - 1, 0)

    ax.tick_params(axis='both', labelsize=12)
    ax.set_facecolor("black")

    plt.tight_layout()
    plt.show()


def main():
    rows = 8
    cols = 8

    sheet, modes = generate_sprite_sheet(
        count=200,
        rows=rows,
        cols=cols,
        sprites_per_row=20,
        scale=2,
        padding=2,
        seed=7
    )

    show_like_example(sheet)




if __name__ == "__main__":
    main()