"""Package entry point: `python -m traitor` delegates to the `traitor` cloup
CLI group defined in `traitor.cli`.
"""

from traitor import cli

cli.cli()
