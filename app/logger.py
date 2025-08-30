from pathlib import Path
from datetime import datetime

def debug_logging(log_dir: str, app: str, msg: str) -> None:
    ts = datetime.now()
    fname = Path(log_dir) / f"{ts:%Y%m%d%H}-{app}.txt"
    with open(fname, "a", encoding="utf-8") as f:
        f.write(f"{ts:%Y/%m/%d %H:%M:%S:%f}|{msg}\n")

def log_master_data(log_dir: str, file_name: str, content: str) -> None:
    path = Path(log_dir) / file_name
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)