from pathlib import Path
import sys
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.performance.local_benchmark import _make_table

OUT = ROOT / "data" / "part-09" / "runtime" / "redshift_source_1m.parquet"
OUT.parent.mkdir(parents=True, exist_ok=True)
table = _make_table(0, 1_000_000)
pq.write_table(table, OUT, compression="zstd", row_group_size=100_000)
print(str(OUT))
print(OUT.stat().st_size)
