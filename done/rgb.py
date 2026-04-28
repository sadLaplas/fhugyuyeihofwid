import time
import numpy as np
from PIL import Image


def load_image(path):
    img = Image.open(path).convert("RGB")
    return np.array(img)


def choose_random_sites(image, n, seed=42):
    h, w, _ = image.shape
    total_pixels = h * w
    n = min(n, total_pixels)

    rng = np.random.default_rng(seed)
    indices = rng.choice(total_pixels, size=n, replace=False)

    ys = indices // w
    xs = indices % w

    coords = np.stack([ys, xs], axis=1)
    colors = image[ys, xs]
    return coords, colors


def voronoi_filter(image, n, seed=42, block_rows=32):
    h, w, _ = image.shape
    coords, colors = choose_random_sites(image, n, seed)

    result = np.empty_like(image)

    x = np.arange(w)[None, :]

    for y0 in range(0, h, block_rows):
        y1 = min(y0 + block_rows, h)
        y = np.arange(y0, y1)[:, None]

        dy2 = (y[:, :, None] - coords[:, 0]) ** 2
        dx2 = (x[:, :, None] - coords[:, 1]) ** 2

        dist2 = dy2 + dx2
        nearest = np.argmin(dist2, axis=2)

        result[y0:y1] = colors[nearest]

    return result


def save_image(image_array, path):
    img = Image.fromarray(image_array.astype(np.uint8))
    img.save(path)


def main():
    image_path = "photo_2026-01-16_02-46-43.jpg"

    total_start = time.perf_counter()

    image = load_image(image_path)

    # N = 500
    start_500 = time.perf_counter()
    result_500 = voronoi_filter(image, n=500, seed=42)
    save_image(result_500, "500.png")
    end_500 = time.perf_counter()

    # N = 2000
    start_2000 = time.perf_counter()
    result_2000 = voronoi_filter(image, n=2000, seed=42)
    save_image(result_2000, "2000.png")
    end_2000 = time.perf_counter()

    total_end = time.perf_counter()

    print(f"N = 500:  {end_500 - start_500:.4f} сек")
    print(f"N = 2000: {end_2000 - start_2000:.4f} сек")
    print(f"Общее время: {total_end - total_start:.4f} сек")


if __name__ == "__main__":
    main()