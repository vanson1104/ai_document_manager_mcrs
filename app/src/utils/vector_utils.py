import numpy as np


def normalize_vector(vec):
    vec = np.array(vec, dtype=np.float32)
    return vec / np.linalg.norm(vec)