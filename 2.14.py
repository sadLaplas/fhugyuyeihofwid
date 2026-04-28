import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import RectBivariateSpline
from matplotlib.colors import LinearSegmentedColormap


def generate_heightmap(size=256, octaves=7, persistence=0.55, lacunarity=2.0, base_frequency=2):
    heightmap = np.zeros((size, size))
    amplitude = 1.0
    frequency = base_frequency

    for _ in range(octaves):
        grid_size = int(frequency) + 1
        random_grid = np.random.rand(grid_size, grid_size)

        x = np.linspace(0, 1, grid_size)
        y = np.linspace(0, 1, grid_size)

        k = min(3, grid_size - 1)
        spline = RectBivariateSpline(x, y, random_grid, kx=k, ky=k)

        x_eval = np.linspace(0, 1, size)
        y_eval = np.linspace(0, 1, size)
        smoothed_noise = spline(x_eval, y_eval)

        heightmap += smoothed_noise * amplitude

        amplitude *= persistence
        frequency *= lacunarity

    # Нормализация
    heightmap = (heightmap - np.min(heightmap)) / (np.max(heightmap) - np.min(heightmap))

    # Добавляем "островной" эффект, чтобы центр был выше, а края ниже
    yy, xx = np.mgrid[0:size, 0:size]
    cx = size / 2
    cy = size / 2
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (size / 2)

    island_mask = np.clip(1.15 - dist, 0, 1)
    heightmap = 0.75 * heightmap + 0.25 * island_mask

    # Немного усиливаем перепады
    heightmap = heightmap ** 1.6

    # Ещё раз нормализуем
    heightmap = (heightmap - np.min(heightmap)) / (np.max(heightmap) - np.min(heightmap))
    return heightmap


def show_terrain_3d(heightmap, title="3D Ландшафт"):
    size_y, size_x = heightmap.shape
    X, Y = np.meshgrid(np.arange(size_x), np.arange(size_y))

    fig = plt.figure(figsize=(16, 7))

    # 2D карта высот
    ax1 = fig.add_subplot(1, 2, 1)
    img = ax1.imshow(heightmap, cmap='gray', origin='lower')
    ax1.set_title("2D Текстура (Карта высот)")
    plt.colorbar(img, ax=ax1, fraction=0.046, pad=0.04)

    # 3D ландшафт
    ax2 = fig.add_subplot(1, 2, 2, projection='3d')

    colors = ['#0c2a0c', '#1f5f1e', '#488f31', '#91c255']
    cmap_mountains = LinearSegmentedColormap.from_list('mountains', colors)

    ax2.plot_surface(
        X, Y, heightmap,
        cmap=cmap_mountains,
        linewidth=0,
        antialiased=False,
        shade=True
    )

    ax2.set_facecolor('#0077ff')
    ax2.set_axis_off()
    ax2.set_title(title)
    ax2.view_init(elev=22, azim=-60)
    ax2.set_box_aspect((1, 1, 0.35))

    plt.tight_layout()
    plt.show()



if __name__ == "__main__":
    terrain_map = generate_heightmap(
        size=256,
        octaves=7,
        persistence=0.55,
        lacunarity=2.0,
        base_frequency=2
    )

    show_terrain_3d(terrain_map, title="2.14 — Трёхмерный ландшафт")