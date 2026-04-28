import numpy as np
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle


def generate_crown_points(
    crown_center,
    crown_radius_x,
    crown_radius_y,
    n_points
):
    cx, cy = crown_center
    points = []

    while len(points) < n_points:
        x = np.random.uniform(cx - crown_radius_x, cx + crown_radius_x)
        y = np.random.uniform(cy - crown_radius_y, cy + crown_radius_y)

        # Проверка попадания в эллипс
        if ((x - cx) ** 2) / (crown_radius_x ** 2) + ((y - cy) ** 2) / (crown_radius_y ** 2) <= 1:
            points.append([x, y])

    return np.array(points, dtype=float)


def build_trunk(root_x, trunk_height, step_size):
    trunk_nodes = []
    y = 0.0

    while y <= trunk_height:
        trunk_nodes.append([root_x, y])
        y += step_size

    return np.array(trunk_nodes, dtype=float)


def generate_tree(
    width=260,
    height=460,
    n_leaves=180,
    kill_radius=8.0,
    influence_radius=45.0,
    step_size=6.0,
    max_iterations=500,
    trunk_height=150.0,
    crown_center=None,
    crown_radius_x=110.0,
    crown_radius_y=150.0
):

    if crown_center is None:
        crown_center = (width / 2, trunk_height + crown_radius_y / 2)

    root_x = width / 2
    nodes = build_trunk(root_x=root_x, trunk_height=trunk_height, step_size=step_size)

    segments = []
    for i in range(len(nodes) - 1):
        segments.append((nodes[i], nodes[i + 1]))
    attractors = generate_crown_points(
        crown_center=crown_center,
        crown_radius_x=crown_radius_x,
        crown_radius_y=crown_radius_y,
        n_points=n_leaves
    )

    leaf_points = attractors.copy()

    for _ in range(max_iterations):
        if len(attractors) == 0:
            break

        diff = attractors[:, np.newaxis, :] - nodes[np.newaxis, :, :]
        dists = np.linalg.norm(diff, axis=2)
        min_dists = np.min(dists, axis=1)
        alive_mask = min_dists > kill_radius
        attractors = attractors[alive_mask]

        if len(attractors) == 0:
            break

        dists = dists[alive_mask]
        min_dists = min_dists[alive_mask]

        nearest_node_idx = np.argmin(dists, axis=1)
        active_mask = min_dists <= influence_radius
        active_points = attractors[active_mask]
        active_node_idx = nearest_node_idx[active_mask]

        if len(active_points) == 0:
            break

        unique_nodes = np.unique(active_node_idx)
        new_nodes = []

        for node_idx in unique_nodes:
            current_node = nodes[node_idx]
            related_points = active_points[active_node_idx == node_idx]
            directions = related_points - current_node
            norms = np.linalg.norm(directions, axis=1, keepdims=True)
            directions_normalized = directions / np.where(norms == 0, 1.0, norms)
            avg_direction = np.sum(directions_normalized, axis=0)
            avg_norm = np.linalg.norm(avg_direction)
            if avg_norm == 0:
                continue

            growth_direction = avg_direction / avg_norm
            new_node = current_node + growth_direction * step_size
            new_nodes.append(new_node)
            segments.append((current_node, new_node))

        if len(new_nodes) == 0:
            break

        nodes = np.vstack([nodes, np.array(new_nodes)])

    return segments, leaf_points


def draw_tree(
    segments,
    leaf_points,
    width=260,
    height=460,
    branch_color="#6b4f2a",
    leaf_color="#2ca02c",
    leaf_radius=12,
    branch_width=2.5
):
    fig, ax = plt.subplots(figsize=(6, 9))
    for x, y in leaf_points:
        leaf = Circle((x, y), radius=leaf_radius, color=leaf_color, alpha=0.45)
        ax.add_patch(leaf)
    lc = LineCollection(segments, colors=branch_color, linewidths=branch_width)
    ax.add_collection(lc)
    ax.set_xlim(0, width)
    ax.set_ylim(-10, height)
    ax.set_aspect('equal')
    ax.axis('on')
    plt.tight_layout()
    plt.show()


def main():
    segments, leaf_points = generate_tree(
        width=260,
        height=460,
        n_leaves=170,
        kill_radius=10.0,
        influence_radius=42.0,
        step_size=6.0,
        max_iterations=600,
        trunk_height=150.0,
        crown_center=(130, 300),
        crown_radius_x=115.0,
        crown_radius_y=150.0
    )

    draw_tree(
        segments=segments,
        leaf_points=leaf_points,
        width=260,
        height=460,
        branch_color="#7a2d2d",
        leaf_color="#2ca02c",
        leaf_radius=13,
        branch_width=2.5
    )


if __name__ == "__main__":
    main()