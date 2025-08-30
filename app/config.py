import json
from dataclasses import dataclass
from pathlib import Path

@dataclass
class AppConfig:
    logger_mq_key: int = 0
    logger_mq_id: int = 0
    logger_mq_mtype: int = 0
    msql_ip: str = "127.0.0.1"
    msql_port: int = 3306
    msql_db: str = "gst"
    debug: int = 1
    log_dir: str = "./logs"
    user: str = "root"
    pwd: str = "7992304986"
    data_file: str = "user_data.txt"
    log_content_flag: int = 1
    proc_status_update: str = "proc_status_update"
    master_table: str = "master_table"
    no_of_master_records: int = 0
    paylod_content_log: int = 1
    reload_data_interval: int = 5

def load_config(path: str | None) -> AppConfig:
    cfg = AppConfig()
    if not path:
        Path(cfg.log_dir).mkdir(parents=True, exist_ok=True)
        return cfg
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for k, v in data.items():
        if hasattr(cfg, k):
            setattr(cfg, k, v)
    Path(cfg.log_dir).mkdir(parents=True, exist_ok=True)
    return cfg