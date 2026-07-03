"""Shared pytest configuration.

Force a non-interactive matplotlib backend before any test imports
matplotlib (directly or via `traitor.cli.shape`, which calls `plt.show()`
unconditionally). Without this, running the test suite on a machine with
an interactive backend available (e.g. MacOSX) risks the test process
blocking on a GUI event loop or spawning windows -- previous exploration
of this pipeline already hung once on unrelated slow I/O, so this is a
deliberate guard against a second, unrelated source of hangs.
"""

import matplotlib

matplotlib.use("Agg")
