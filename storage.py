"""Content log: every generated or published asset is saved to a CSV file and can be exported."""
import io
from datetime import datetime
from pathlib import Path

import pandas as pd

LOG_FILE = Path(__file__).parent / "data" / "content_log.csv"
COLUMNS = ["timestamp", "action", "asset_type", "audience", "written_by", "platform", "content"]


def load_log() -> pd.DataFrame:
    if LOG_FILE.exists():
        return pd.read_csv(LOG_FILE)
    return pd.DataFrame(columns=COLUMNS)


def add_entry(action: str, asset_type: str, audience: str, written_by: str,
              content: str, platform: str = "") -> None:
    LOG_FILE.parent.mkdir(exist_ok=True)
    row = pd.DataFrame([{
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "action": action, "asset_type": asset_type, "audience": audience,
        "written_by": written_by, "platform": platform, "content": content,
    }])
    row.to_csv(LOG_FILE, mode="a", header=not LOG_FILE.exists(), index=False)


def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")  # utf-8-sig opens cleanly in Excel


def to_xlsx(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Content log")
    return buf.getvalue()


def to_tsv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, sep="\t").encode("utf-8")
