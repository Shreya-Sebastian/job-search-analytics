"""Export the marts as tidy CSVs for Power BI.

Run: uv run python scripts/export_powerbi.py
Writes powerbi/data/*.csv (gitignored, since it is my real search data).

Power BI imports these with Get Data > Folder or Text/CSV. See powerbi/BUILD.md.
The shaping lives in jsa/bi_export.py, shared with the Spotfire kit.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import bi_export, data  # noqa: E402

if __name__ == "__main__":
    bi_export.write_tables(data.ROOT / "powerbi" / "data")
