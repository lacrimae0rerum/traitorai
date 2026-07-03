"""Central configuration constants shared across the traitor CLI commands.

Values here (supported image extensions, default output names, colour and
sizing defaults) are imported by extract, align, measure and shape so that
changing a default only requires touching this one file.
"""

DEFAULT_HIGH_N_CONTOURS = 500
DEFAULT_N_POLYGON_VERTICES = 500
DEFAULT_AREA_THRESHOLD = 1024
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif")
DEFAULT_N_CONTOUR_VERTICES = 50
