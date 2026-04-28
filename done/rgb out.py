import random
import time
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor
from PIL import Image


def load_rgb_image(filename):
    img = Image.open(filename).convert("RGB")
    width, height = img.size
    raw = list(img.getdata())

    image = []
    pos = 0
    for _ in range(height):
        row = []
        for _ in range(width):
            r, g, b = raw[pos]
            row.append([r, g, b])
            pos += 1
        image.append(row)

    return image


def save_rgb_image(image_matrix, filename):
    height = len(image_matrix)
    width = len(image_matrix[0])

    img = Image.new("RGB", (width, height))
    data = []

    for y in range(height):
        for x in range(width):
            r, g, b = image_matrix[y][x]
            data.append((int(r), int(g), int(b)))

    img.putdata(data)
    img.save(filename)


def choose_random_sites(image_matrix, n, seed=None):
    if seed is not None:
        random.seed(seed)

    height = len(image_matrix)
    width = len(image_matrix[0])
    total = width * height

    n = min(n, total)
    indices = random.sample(range(total), n)

    sites = []
    for idx in indices:
        y, x = divmod(idx, width)
        color = tuple(image_matrix[y][x])
        sites.append((x, y, color))

    return sites


def prepare_sites_sorted_by_x(sites):
    sites_sorted = sorted(sites, key=lambda p: p[0])

    sx = [p[0] for p in sites_sorted]
    sy = [p[1] for p in sites_sorted]
    sc = [p[2] for p in sites_sorted]

    return sx, sy, sc


def build_row_voronoi(y, width, sx, sy, sc):
    row = []
    site_count = len(sx)

    for x in range(width):
        pos = bisect_left(sx, x)

        best_dist2 = float("inf")
        best_idx = -1

        left = pos - 1
        right = pos

        while left >= 0 or right < site_count:
            progressed = False

            if left >= 0:
                dx = x - sx[left]
                dx2 = dx * dx

                if dx2 <= best_dist2:
                    dy = y - sy[left]
                    dist2 = dx2 + dy * dy
                    if dist2 < best_dist2:
                        best_dist2 = dist2
                        best_idx = left
                    left -= 1
                    progressed = True
                else:
                    left = -1

            if right < site_count:
                dx = sx[right] - x
                dx2 = dx * dx

                if dx2 <= best_dist2:
                    dy = y - sy[right]
                    dist2 = dx2 + dy * dy
                    if dist2 < best_dist2:
                        best_dist2 = dist2
                        best_idx = right
                    right += 1
                    progressed = True
                else:
                    right = site_count

            if not progressed:
                break

        r, g, b = sc[best_idx]
        row.append([r, g, b])

    return row


def _worker_chunk(args):
    y_start, y_end, width, sx, sy, sc = args
    chunk = []

    for y in range(y_start, y_end):
        chunk.append(build_row_voronoi(y, width, sx, sy, sc))

    return y_start, chunk


def voronoi_filter_faster(image_matrix, n, seed=None, sites=None, workers=None, chunk_size=16):
    height = len(image_matrix)
    width = len(image_matrix[0])

    if sites is None:
        sites = choose_random_sites(image_matrix, n, seed=seed)

    sx, sy, sc = prepare_sites_sorted_by_x(sites)

    tasks = []
    y = 0
    while y < height:
        y_end = min(y + chunk_size, height)
        tasks.append((y, y_end, width, sx, sy, sc))
        y = y_end

    result = [None] * height

    if workers == 1:
        for task in tasks:
            start_y, chunk = _worker_chunk(task)
            for i, row in enumerate(chunk):
                result[start_y + i] = row
    else:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            for start_y, chunk in executor.map(_worker_chunk, tasks):
                for i, row in enumerate(chunk):
                    result[start_y + i] = row

    return result, sites


def print_image_info(image_matrix):
    height = len(image_matrix)
    width = len(image_matrix[0])
    print(f"Размер изображения: {width} x {height}")


def main():
    input_file = "photo_2026-01-16_02-46-43.jpg"
    random_seed = 42
    n_values = [500, 2000]

    image_matrix = load_rgb_image(input_file)
    print_image_info(image_matrix)

    for n in n_values:
        print(f"\n=== Обработка для N = {n} ===")

        sites = choose_random_sites(image_matrix, n, seed=random_seed)

        start = time.perf_counter()
        result, _ = voronoi_filter_faster(
            image_matrix=image_matrix,
            n=n,
            sites=sites,
            workers=None,
            chunk_size=16
        )
        end = time.perf_counter()

        out_name = f"voronoi_faster_{n}.png"
        save_rgb_image(result, out_name)
        print(f"Время: {end - start:.3f} сек -> {out_name}")



if __name__ == "__main__":
    main()