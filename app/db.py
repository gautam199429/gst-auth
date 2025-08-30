import threading
from dataclasses import dataclass
from typing import List, Optional
import pymysql

@dataclass
class UserData:
    iId: int
    strFullName: str
    strEmail: str
    strMobile: str
    strReferalEmployee: str
    strAspId: str
    strAspSecret: str
    fBandwidth: float
    iNoOfAccounts: int
    strAddedOn: str
    strModifiedOn: str
    strIp: str
    iIpWhiteList: int
    paylodContentLog: int
    AllowedTPS: int
    strClientId: str
    strClientSecret: str
    addedBy: str
    modifiedBy: str
    active_flag: int
    CurrentTPS: int = 0
    currSecond: int = 0

class DB:
    def __init__(self, cfg):
        self.cfg = cfg
        self.conn: Optional[pymysql.Connection] = None
        self.lock = threading.Lock()
        self.users: List[UserData] = []

    def connect(self) -> None:
        self.conn = pymysql.connect(
            host=self.cfg.msql_ip,
            user=self.cfg.user,
            password=self.cfg.pwd,
            database=self.cfg.msql_db,
            port=self.cfg.msql_port,
            autocommit=True,
            cursorclass=pymysql.cursors.Cursor,
        )

    def execute(self, sql: str) -> List[tuple]:
        assert self.conn is not None
        with self.conn.cursor() as cur:
            cur.execute(sql)
            try:
                return cur.fetchall()
            except Exception:
                return []

    def load_users_from_db(self) -> bool:
        print("self.cfg.master_table", self.cfg.master_table)
        rows = self.execute(f"select * from {self.cfg.master_table} where active_flag = 1")
        print("rows", rows)
        if not rows:
            return False
        users: List[UserData] = []
        for r in rows:
            users.append(UserData(
                iId=int(r[0]),
                strFullName=(r[1] or "BLANK"),
                strEmail=(r[2] or "BLANK"),
                strMobile=(r[3] or "BLANK"),
                strReferalEmployee=(r[4] or "BLANK"),
                strAspId=(r[5] or "BLANK"),
                strAspSecret=(r[6] or "BLANK"),
                fBandwidth=float(r[7] or 0),
                iNoOfAccounts=int(r[8] or 0),
                strAddedOn=(r[9] or "BLANK"),
                strModifiedOn=(r[10] or "BLANK"),
                strIp=(r[11] or "BLANK"),
                iIpWhiteList=int(r[12] or 0),
                paylodContentLog=int(r[13] or 0),
                AllowedTPS=int(r[14] or 0),
                strClientId=(r[15] or "BLANK"),
                strClientSecret=(r[16] or "BLANK"),
                addedBy=(r[17] or "BLANK"),
                modifiedBy=(r[18] or "BLANK"),
                active_flag=int(r[19] or 0),
            ))
        with self.lock:
            self.users = users
            self.cfg.no_of_master_records = len(users)
        return True

    def read_users_from_file(self) -> bool:
        path = f"{self.cfg.log_dir}/{self.cfg.data_file}"
        try:
            users: List[UserData] = []
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    parts = [p.strip() for p in line.rstrip("\n").split("|")]
                    if len(parts) < 20:
                        continue
                    users.append(UserData(
                        iId=int(parts[0]),
                        strFullName=parts[1],
                        strEmail=parts[2],
                        strMobile=parts[3],
                        strReferalEmployee=parts[4],
                        strAspId=parts[5],
                        strAspSecret=parts[6],
                        fBandwidth=float(parts[7]),
                        iNoOfAccounts=int(parts[8]),
                        strAddedOn=parts[9],
                        strModifiedOn=parts[10],
                        strIp=parts[11],
                        iIpWhiteList=int(parts[12]),
                        paylodContentLog=int(parts[13]),
                        AllowedTPS=int(parts[14]),
                        strClientId=parts[15],
                        strClientSecret=parts[16],
                        addedBy=parts[17],
                        modifiedBy=parts[18],
                        active_flag=int(parts[19]),
                    ))
            with self.lock:
                self.users = users
                self.cfg.no_of_master_records = len(users)
            return True
        except FileNotFoundError:
            return False

    def write_users_to_file(self) -> None:
        path = f"{self.cfg.log_dir}/{self.cfg.data_file}"
        with self.lock, open(path, "w", encoding="utf-8") as f:
            for u in self.users:
                f.write(
                    f"{u.iId}|{u.strFullName}|{u.strEmail}|{u.strMobile}|{u.strReferalEmployee}|"
                    f"{u.strAspId}|{u.strAspSecret}|{u.fBandwidth}|{u.iNoOfAccounts}|{u.strAddedOn}|"
                    f"{u.strModifiedOn}|{u.strIp}|{u.iIpWhiteList}|{u.paylodContentLog}|{u.AllowedTPS}|"
                    f"{u.strClientId}|{u.strClientSecret}|{u.addedBy}|{u.modifiedBy}|{u.active_flag}\n"
                )

    def initial_load(self) -> None:
        if not self.load_users_from_db():
            if not self.read_users_from_file():
                raise RuntimeError("Unable to load user data")

    def poll_proc_and_reload_loop(self, stop: threading.Event) -> None:
        while not stop.is_set():
            try:
                self.execute(f"CALL {self.cfg.proc_status_update}(@OutStatus, @OutResponseCode, @OutDesc)")
                out = self.execute("select @OutStatus, @OutResponseCode, @OutDesc")
                resp_code = int(out[0][1]) if out else 0
                if resp_code == 1:
                    if self.load_users_from_db():
                        self.write_users_to_file()
                        self.execute("call proc_update_status()")
            except Exception:
                pass
            stop.wait(self.cfg.reload_data_interval)