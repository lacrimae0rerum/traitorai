import numpy as np
import pytest

from traitor.tools import rotate_upright


def test_rotate_upright_rejects_unknown_box_type():
    """An unrecognised box_type must raise ValueError (not a bare Exception)."""
    points = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)
    with pytest.raises(ValueError, match=r'Unknown box_type "triangle"'):
        rotate_upright(points, box_type="triangle")
