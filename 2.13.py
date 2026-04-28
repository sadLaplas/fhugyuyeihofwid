import time
import numpy as np
import matplotlib.pyplot as plt


# -------------------------------------------------
# Генерация карты высот и текстуры внутри одного файла
# -------------------------------------------------

def bilinear_resize(grid, out_shape):
    in_h, in_w = grid.shape
    out_h, out_w = out_shape

    y = np.linspace(0, in_h - 1, out_h)
    x = np.linspace(0, in_w - 1, out_w)

    y0 = np.floor(y).astype(int)
    x0 = np.floor(x).astype(int)

    y1 = np.clip(y0 + 1, 0, in_h - 1)
    x1 = np.clip(x0 + 1, 0, in_w - 1)

    wy = (y - y0)[:, None]
    wx = (x - x0)[None, :]

    g00 = grid[y0[:, None], x0[None, :]]
    g01 = grid[y0[:, None], x1[None, :]]
    g10 = grid[y1[:, None], x0[None, :]]
    g11 = grid[y1[:, None], x1[None, :]]

    top = g00 * (1 - wx) + g01 * wx
    bottom = g10 * (1 - wx) + g11 * wx

    return top * (1 - wy) + bottom * wy


def fractal_noise(shape, octaves=6, persistence=0.5, lacunarity=2.0, base_frequency=2, seed=0):
    rng = np.random.default_rng(seed)

    result = np.zeros(shape, dtype=np.float32)
    amplitude = 1.0
    frequency = float(base_frequency)
    amplitude_sum = 0.0

    for _ in range(octaves):
        grid_size = max(2, int(frequency) + 1)
        coarse = rng.random((grid_size, grid_size), dtype=np.float32)
        layer = bilinear_resize(coarse, shape)

        result += amplitude * layer
        amplitude_sum += amplitude

        amplitude *= persistence
        frequency *= lacunarity

    result /= amplitude_sum
    result -= result.min()
    result /= result.max() + 1e-9
    return result


def generate_heightmap(size=256, seed=7):
    base = fractal_noise((size, size), octaves=7, persistence=0.55, lacunarity=2.0, base_frequency=2, seed=seed)
    detail = fractal_noise((size, size), octaves=4, persistence=0.45, lacunarity=2.0, base_frequency=6, seed=seed + 1)

    yy, xx = np.mgrid[0:size, 0:size]
    cx = size / 2
    cy = size / 2
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (size / 2)

    island = np.clip(1.15 - dist, 0, 1)

    heightmap = 0.65 * base + 0.20 * detail + 0.15 * island
    heightmap = heightmap ** 1.4

    heightmap -= heightmap.min()
    heightmap /= heightmap.max() + 1e-9

    return (heightmap * 255).astype(np.uint8)


def generate_texture(heightmap):
    h = heightmap.astype(np.float32) / 255.0

    gy, gx = np.gradient(h)
    slope = np.hypot(gx, gy)

    texture = np.zeros((*h.shape, 3), dtype=np.uint8)

    water = h < 0.28
    sand = (h >= 0.28) & (h < 0.34)
    grass = (h >= 0.34) & (h < 0.65) & (slope < 0.08)
    forest = (h >= 0.34) & (h < 0.65) & (slope >= 0.08)
    rock = ((h >= 0.65) & (h < 0.85)) | ((slope > 0.12) & (h >= 0.40))
    snow = h >= 0.85

    texture[water] = [30, 80, 170]
    texture[sand] = [210, 198, 145]
    texture[grass] = [55, 150, 60]
    texture[forest] = [28, 110, 35]
    texture[rock] = [120, 120, 120]
    texture[snow] = [245, 245, 245]

    light = 0.75 + 0.9 * (-(0.8 * gx + 0.2 * gy))
    light = np.clip(light, 0.55, 1.15)

    texture = np.clip(texture.astype(np.float32) * light[..., None], 0, 255).astype(np.uint8)
    return texture


# -------------------------------------------------
# Общая функция рисования вертикального отрезка
# -------------------------------------------------

def draw_vertical(frame, x, y_top, y_bottom, color):
    h, w = frame.shape[:2]

    x = int(x)
    y_top = max(0, int(y_top))
    y_bottom = min(h, int(y_bottom))

    if 0 <= x < w and y_top < y_bottom:
        frame[y_top:y_bottom, x] = color


# -------------------------------------------------
# Медленный рендер: логика 2.12
# Рисуем от дальнего к ближнему и каждый раз перерисовываем столбцы
# -------------------------------------------------

def render_landscape_slow(
    texture,
    heightmap,
    camera_x,
    camera_y,
    angle=0.0,
    screen_width=480,
    screen_height=300,
    horizon=150,
    max_depth=300,
    step_depth=1.0,
    fov=1.0,
    camera_height=120.0,
    height_scale=120.0,
    sky_color=(135, 206, 235),
):
    tex_h, tex_w = texture.shape[:2]

    frame = np.empty((screen_height, screen_width, 3), dtype=np.uint8)
    frame[:] = np.array(sky_color, dtype=np.uint8)

    dir_x = np.cos(angle)
    dir_y = np.sin(angle)

    right_x = -dir_y
    right_y = dir_x

    # Как в 2.12: от дальнего к ближнему
    for z in np.arange(max_depth, 1.0, -step_depth, dtype=np.float32):
        half_width = z * fov

        left_x = camera_x + dir_x * z - right_x * half_width
        left_y = camera_y + dir_y * z - right_y * half_width

        right_world_x = camera_x + dir_x * z + right_x * half_width
        right_world_y = camera_y + dir_y * z + right_y * half_width

        xs = np.linspace(left_x, right_world_x, screen_width, dtype=np.float32)
        ys = np.linspace(left_y, right_world_y, screen_width, dtype=np.float32)

        map_x = xs.astype(np.int32) % tex_w
        map_y = ys.astype(np.int32) % tex_h

        colors = texture[map_y, map_x]
        heights = heightmap[map_y, map_x].astype(np.float32)

        projected_y = horizon - ((heights - camera_height) / z) * height_scale

        # В медленном варианте просто рисуем каждый столбец заново
        for x in range(screen_width):
            draw_vertical(frame, x, projected_y[x], screen_height, colors[x])

    return frame



def render_landscape_fast(
    texture,
    heightmap,
    camera_x,
    camera_y,
    angle=0.0,
    screen_width=480,
    screen_height=300,
    horizon=150,
    max_depth=300,
    step_depth=1.0,
    fov=1.0,
    camera_height=120.0,
    height_scale=120.0,
    sky_color=(135, 206, 235),
):
    tex_h, tex_w = texture.shape[:2]

    frame = np.empty((screen_height, screen_width, 3), dtype=np.uint8)
    frame[:] = np.array(sky_color, dtype=np.uint8)

    # Главная идея 2.13:
    # храним текущую видимую верхнюю строку для каждого столбца
    y_buffer = np.full(screen_width, screen_height, dtype=np.int32)

    dir_x = np.cos(angle)
    dir_y = np.sin(angle)

    right_x = -dir_y
    right_y = dir_x

    # Главное отличие:
    # рисуем от ближнего слоя к дальнему
    for z in np.arange(1.0, max_depth, step_depth, dtype=np.float32):
        half_width = z * fov

        left_x = camera_x + dir_x * z - right_x * half_width
        left_y = camera_y + dir_y * z - right_y * half_width

        right_world_x = camera_x + dir_x * z + right_x * half_width
        right_world_y = camera_y + dir_y * z + right_y * half_width

        xs = np.linspace(left_x, right_world_x, screen_width, dtype=np.float32)
        ys = np.linspace(left_y, right_world_y, screen_width, dtype=np.float32)

        map_x = xs.astype(np.int32) % tex_w
        map_y = ys.astype(np.int32) % tex_h

        colors = texture[map_y, map_x]
        heights = heightmap[map_y, map_x].astype(np.float32)

        projected_y = horizon - ((heights - camera_height) / z) * height_scale
        projected_y = projected_y.astype(np.int32)

        # Рисуем только там, где новый слой реально виден
        visible_columns = np.where(projected_y < y_buffer)[0]

        for x in visible_columns:
            y_top = projected_y[x]
            y_bottom = y_buffer[x]

            if y_top < y_bottom:
                draw_vertical(frame, x, y_top, y_bottom, colors[x])
                y_buffer[x] = max(0, y_top)

        # Если всё уже закрыто, дальше можно не рисовать
        if np.all(y_buffer <= 0):
            break

    return frame


# -------------------------------------------------
# Демонстрация
# -------------------------------------------------

if __name__ == "__main__":
    heightmap = generate_heightmap(size=256, seed=7)
    texture = generate_texture(heightmap)

    params = dict(
        texture=texture,
        heightmap=heightmap,
        camera_x=128,
        camera_y=40,
        angle=0.35,
        screen_width=480,
        screen_height=300,
        horizon=150,
        max_depth=300,
        step_depth=1.0,
        fov=1.0,
        camera_height=120,
        height_scale=120,
    )

    t1 = time.perf_counter()
    slow_frame = render_landscape_slow(**params)
    t2 = time.perf_counter()

    t3 = time.perf_counter()
    fast_frame = render_landscape_fast(**params)
    t4 = time.perf_counter()

    slow_time = t2 - t1
    fast_time = t4 - t3
    speedup = slow_time / fast_time if fast_time > 0 else float("inf")

    print(f"Время медленного рендера: {slow_time:.4f} сек")
    print(f"Время быстрого рендера:   {fast_time:.4f} сек")
    print(f"Ускорение: ~{speedup:.2f}x")

    plt.figure(figsize=(15, 8))

    plt.subplot(2, 2, 1)
    plt.imshow(heightmap, cmap="gray", origin="lower")
    plt.title("Карта высот")
    plt.axis("off")

    plt.subplot(2, 2, 2)
    plt.imshow(texture, origin="lower")
    plt.title("Текстура")
    plt.axis("off")

    plt.subplot(2, 2, 3)
    plt.imshow(slow_frame)
    plt.title(f"Медленный рендер (2.12)\n{slow_time:.4f} сек")
    plt.axis("off")

    plt.subplot(2, 2, 4)
    plt.imshow(fast_frame)
    plt.title(f"Ускоренный рендер (2.13)\n{fast_time:.4f} сек")
    plt.axis("off")

    plt.tight_layout()
    plt.show()