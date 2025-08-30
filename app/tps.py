import time
from typing import Tuple

def check_tps(max_tps: int, current_tps: int, curr_second: int) -> Tuple[bool, int, int, int]:
    now = int(time.time())
    if curr_second != now:
        curr_second = now
        current_tps = 0
    if current_tps >= max_tps:
        return False, current_tps, curr_second, max_tps
    current_tps += 1
    return True, current_tps, curr_second, max_tps