import argparse
import threading
import logging
from typing import Optional
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
# Use relative imports
from .config import load_config, AppConfig
from .db import DB, UserData
from .crypto_api import encrypt_api, decrypt_api
from .tps import check_tps
from .logger import debug_logging

app = FastAPI()
state = type("S", (), {})()
state.cfg = None
state.db: DB | None = None
state.stop = threading.Event()
state.reload_thread: threading.Thread | None = None
APP_NAME = "Error"

def get_header(req: Request, key: str) -> str | None:
    return req.headers.get(key) or req.headers.get(key.lower()) or req.headers.get(key.replace("_", "-").lower())

@app.on_event("startup")
async def startup():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-c", dest="config", required=False)
    args, _ = parser.parse_known_args()
    state.cfg = load_config(args.config)
    state.db = DB(state.cfg)
    state.db.connect()
    state.db.initial_load()
    state.stop.clear()
    state.reload_thread = threading.Thread(target=state.db.poll_proc_and_reload_loop, args=(state.stop,), daemon=True)
    state.reload_thread.start()

@app.on_event("shutdown")
async def shutdown():
    state.stop.set()
    if state.reload_thread:
        state.reload_thread.join(timeout=2)

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def handle(path: str, request: Request) -> Response:
    cfg = state.cfg
    db = state.db
    assert cfg and db

    hdr_method = request.method
    hdr_uri = request.url.path
    hdr_qs = request.url.query
    hdr_proto = request.scope.get("http_version", "1.1")
    asp_id = get_header(request, "asp-id") or ""
    asp_secret = get_header(request, "asp-secret") or ""
    ip_usr = get_header(request, "ip-usr") or request.client.host
    tid = get_header(request, "txn") or ""
    state_cd = get_header(request, "state-cd") or ""
    body = await request.body()
    content_len = str(len(body))

    log_content_flag = 0
    resp_client_id = ""
    resp_client_secret = ""
    index = -1

    user_match: UserData | None = None
    with db.lock:
        for i, u in enumerate(db.users):
            print("u", u.strAspId, u.strAspSecret,u.strIp,u.iIpWhiteList)
            if u.strAspId == asp_id and u.strAspSecret == asp_secret:
                if u.iIpWhiteList == 1:
                    if u.strIp and ip_usr and (u.strIp.find(ip_usr) != -1):
                        user_match = u
                        index = i
                        break
                else:
                    print("ELSE CONDITION")
                    user_match = u
                    index = i
                    break
    print("user_match", user_match)
    if user_match:
        ok, new_tps, new_sec, _ = check_tps(user_match.AllowedTPS, user_match.CurrentTPS, user_match.currSecond)
        with db.lock:
            db.users[index].CurrentTPS = new_tps
            db.users[index].currSecond = new_sec
        if not ok:
            hdrdump = "|".join([f"HTTP_{k.decode().upper().replace('-', '_')}:{v.decode()}" for k, v in request.headers.raw])
            debug_logging(cfg.log_dir, APP_NAME, f"TPS_BREACH|{hdr_method}|{hdr_uri}|{hdr_qs}|{hdr_proto}|{hdrdump}{body.decode(errors='ignore')}")
            return PlainTextResponse("", status_code=403, headers={"Status": "403 OK"})
        resp_client_id = user_match.strClientId or ""
        resp_client_secret = user_match.strClientSecret or ""
        log_content_flag = user_match.paylodContentLog
        hdrdump = "|".join([f"HTTP_{k.decode().upper().replace('-', '_')}:{v.decode()}" for k, v in request.headers.raw])
        payload_part = body.decode(errors="ignore") if log_content_flag else ""
        debug_logging(cfg.log_dir, APP_NAME, f"{hdr_method}|{hdr_uri}|{hdr_qs}|{hdr_proto}|{hdrdump}{payload_part}|PayloadSize:{len(body)+len(hdrdump)}")
        return PlainTextResponse("", status_code=200, headers={
            "Status": "200 OK",
            "clientid": resp_client_id,
            "clientsecret": resp_client_secret
        })
    else:
        hdrdump = "|".join([f"HTTP_{k.decode().upper().replace('-', '_')}:{v.decode()}" for k, v in request.headers.raw])
        debug_logging(cfg.log_dir, APP_NAME, f"UNAUTHORIZED|{hdr_method}|{hdr_uri}|{hdr_qs}|{hdr_proto}|{hdrdump}{body.decode(errors='ignore')}")
        return PlainTextResponse("", status_code=403, headers={"Status": "403 NOK"})