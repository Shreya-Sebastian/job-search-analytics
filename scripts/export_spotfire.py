"""Export the marts as tidy CSVs for Spotfire.

Run: uv run python scripts/export_spotfire.py
Writes spotfire/data/*.csv (gitignored, since it is my real search data).

Spotfire loads these with File > Add Data Tables > local file. The same four
tables the Power BI kit uses; the Spotfire work is the custom expressions and the
Python data function, see spotfire/BUILD.md. The shaping lives in jsa/bi_export.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import bi_export, data  # noqa: E402

if __name__ == "__main__":
    bi_export.write_tables(data.ROOT / "spotfire" / "data")
