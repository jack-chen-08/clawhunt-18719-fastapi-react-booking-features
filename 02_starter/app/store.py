"""内存仓储：载入 seed.py 的固定种子，tests 用 reset() 复位（无数据库、无系统时钟）。"""
import copy

from . import seed


def default_state():
    return {
        "pets": copy.deepcopy(seed.PETS),
        "vets": copy.deepcopy(seed.VETS),
        "items": copy.deepcopy(seed.ITEMS),
        "appointments": copy.deepcopy(seed.APPOINTMENTS),
        "fees": copy.deepcopy(seed.FEES),
        "seq": {"appointment": 13, "fee": 4},
    }


_state = None


def get_state():
    global _state
    if _state is None:
        _state = default_state()
    return _state


def reset():
    global _state
    _state = default_state()
    return _state
