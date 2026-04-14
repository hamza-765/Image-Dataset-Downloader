import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path
from ..db.database import get_connection
from ..config import PARQUET_COMPRESSION

def export_to_parquet(output_path):
    conn = get_connection()
    # Select only images with status=1 (keep)
    df = pd.read_sql_query("SELECT id, filepath, width, height, auto_tags FROM images WHERE status = 1", conn)
    conn.close()

    # Read image bytes
    def read_image_bytes(filepath):
        with open(filepath, 'rb') as f:
            return f.read()
    df['image_bytes'] = df['filepath'].apply(read_image_bytes)

    # Drop filepath column (optional)
    df.drop('filepath', axis=1, inplace=True)

    # Convert to PyArrow Table and write
    table = pa.Table.from_pandas(df)
    pq.write_table(table, output_path, compression=PARQUET_COMPRESSION)
    print(f"Exported {len(df)} images to {output_path}")