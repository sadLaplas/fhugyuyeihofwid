import numpy as np


def main(D, S, W, X, Y):
    term1 = (D @ X).T
    term2 = Y.T - W
    term3 = np.linalg.matrix_power(D @ W - 2 * S, 7)
    matrix_expr = W - term1 + term2 @ S @ term3
    result = np.linalg.norm(matrix_expr, 'fro')
    return result


def test():
    D1 = np.array([
        [0.12, 0.26, 0.72],
        [0.71, 0.56, 0.33]
    ])

    S1 = np.array([
        [1.0, 0.0],
        [0.0, 1.0]
    ])

    W1 = np.array([
        [0.26, 1.0],
        [0.55, 0.32],
        [0.14, 0.23]
    ])

    X1 = np.array([
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0]
    ])

    Y1 = np.array([
        [0.41, 0.10, 0.17],
        [0.47, 0.51, 0.57]
    ])

    expected_1 = 68.44707255775049
    assert np.isclose(main(D1, S1, W1, X1, Y1), expected_1, atol=1e-10)

    # --- Тест 2: дополнительный ---
    D2 = np.array([
        [0.2, 0.4, 0.1],
        [0.5, 0.3, 0.7]
    ])

    S2 = np.array([
        [1.1, 0.2],
        [0.3, 0.9]
    ])

    W2 = np.array([
        [0.8, 0.4],
        [0.6, 0.2],
        [0.1, 0.5]
    ])

    X2 = np.array([
        [1.0, 0.0, 0.0],
        [0.0, 2.0, 0.0],
        [0.0, 0.0, 1.5]
    ])

    Y2 = np.array([
        [0.9, 0.3, 0.2],
        [0.4, 0.8, 0.6]
    ])

    expected_2 = 14.578975702566426
    assert np.isclose(main(D2, S2, W2, X2, Y2), expected_2, atol=1e-10)


if __name__ == '__main__':
    test()
