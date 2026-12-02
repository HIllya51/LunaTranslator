import ctypes
import threading
import time
from traceback import print_exc


GAMEPAD_PREFIX = "Gamepad+"
TRIGGER_THRESHOLD = 128
_LT_BIT = 0x10000
_RT_BIT = 0x20000
_BUTTONS = [
    ("LB", 0x0100),
    ("RB", 0x0200),
    ("LT", _LT_BIT),
    ("RT", _RT_BIT),
    ("Back", 0x0020),
    ("Start", 0x0010),
    ("L3", 0x0040),
    ("R3", 0x0080),
    ("DPadUp", 0x0001),
    ("DPadDown", 0x0002),
    ("DPadLeft", 0x0004),
    ("DPadRight", 0x0008),
    ("A", 0x1000),
    ("B", 0x2000),
    ("X", 0x4000),
    ("Y", 0x8000),
]
_NAME_TO_BIT = {name.lower(): bit for name, bit in _BUTTONS}
_VALID_BUTTONS_MASK = 0xF3FF
_ALL_MASK = 0x3F3FF
_POLL_INTERVAL_ACTIVE = 0.02
_POLL_INTERVAL_IDLE = 0.25
_ERROR_SUCCESS = 0


class _XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [
        ("wButtons", ctypes.c_ushort),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class _XINPUT_STATE(ctypes.Structure):
    _fields_ = [
        ("dwPacketNumber", ctypes.c_uint32),
        ("Gamepad", _XINPUT_GAMEPAD),
    ]


def _load_xinput():
    if not hasattr(ctypes, "windll"):
        return None
    for name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
        try:
            dll = ctypes.windll.LoadLibrary(name)
            func = dll.XInputGetState
            func.argtypes = (ctypes.c_uint32, ctypes.POINTER(_XINPUT_STATE))
            func.restype = ctypes.c_uint32
            return func
        except Exception:
            continue
    return None


_xinput_get_state = _load_xinput()
_lock = threading.Lock()
_recording_count = 0
_next_uid = 0
_uid_to_entry = {}
_mask_to_uid = {}
_poll_thread = None


def _read_controller_masks():
    masks = [0, 0, 0, 0]
    any_connected = False
    if _xinput_get_state is None:
        return masks, False
    for i in range(4):
        state = _XINPUT_STATE()
        try:
            ret = _xinput_get_state(i, ctypes.byref(state))
        except Exception:
            continue
        if ret != _ERROR_SUCCESS:
            continue
        any_connected = True
        pad = state.Gamepad
        mask = pad.wButtons & _VALID_BUTTONS_MASK
        if pad.bLeftTrigger >= TRIGGER_THRESHOLD:
            mask |= _LT_BIT
        if pad.bRightTrigger >= TRIGGER_THRESHOLD:
            mask |= _RT_BIT
        masks[i] = mask
    return masks, any_connected


def read_gamepad_mask() -> int:
    try:
        masks, _ = _read_controller_masks()
        return masks[0] | masks[1] | masks[2] | masks[3]
    except Exception:
        return 0


def is_gamepad_keystring(keystring: str) -> bool:
    return isinstance(keystring, str) and str.strip(keystring).lower().startswith(
        "gamepad+"
    )


def parse_gamepad_keystring(keystring: str) -> int:
    if not is_gamepad_keystring(keystring):
        try:
            message = str(keystring)
        except Exception:
            message = "Invalid gamepad keystring"
        raise ValueError(message)
    s = str.strip(keystring)
    body = s[len(GAMEPAD_PREFIX):]
    tokens = [token.strip() for token in body.split("+")]
    if "" in tokens:
        raise ValueError(s)

    mask = 0
    unsupported = []
    for token in tokens:
        bit = _NAME_TO_BIT.get(token.lower())
        if bit is not None:
            mask |= bit
        elif token not in unsupported:
            unsupported.append(token)
    if unsupported:
        raise ValueError(",".join(unsupported))
    return mask


def format_gamepad_mask(mask: int) -> str:
    if isinstance(mask, bool) or not isinstance(mask, int):
        return ""
    mask = int.__int__(mask)
    if mask <= 0:
        return ""
    names = [name for name, bit in _BUTTONS if mask & bit]
    return GAMEPAD_PREFIX + "+".join(names) if names else ""


def set_gamepad_recording(active: bool) -> None:
    global _recording_count
    try:
        active = bool(active)
    except Exception:
        return
    with _lock:
        if active:
            _recording_count += 1
        else:
            _recording_count = max(0, _recording_count - 1)


def register_gamepad_hotkey(mask: int, callback) -> int:
    global _next_uid, _poll_thread
    if isinstance(mask, bool) or not isinstance(mask, int):
        return 0
    mask = int.__int__(mask)
    if mask <= 0 or mask & ~_ALL_MASK or not callable(callback):
        return 0
    with _lock:
        if mask in _mask_to_uid:
            return 0
        _next_uid += 1
        uid = _next_uid
        _uid_to_entry[uid] = (mask, callback)
        _mask_to_uid[mask] = uid
        if _poll_thread is None or not _poll_thread.is_alive():
            try:
                t = threading.Thread(target=_poll_loop, name="XboxGamepadHotkeyPoller")
                t.daemon = True
                _poll_thread = t
                t.start()
            except Exception:
                print_exc()
                _poll_thread = None
                del _uid_to_entry[uid]
                del _mask_to_uid[mask]
                return 0
        return uid


def unregister_gamepad_hotkey(uid: int) -> None:
    if isinstance(uid, bool) or not isinstance(uid, int):
        return
    uid = int.__int__(uid)
    with _lock:
        entry = _uid_to_entry.pop(uid, None)
        if entry is not None:
            _mask_to_uid.pop(entry[0], None)


def _select_callbacks(curr_masks, prev_masks, mask_callbacks):
    fired = []
    seen = set()
    for i in range(4):
        curr, prev = curr_masks[i], prev_masks[i]
        if curr and (curr & ~prev) and curr in mask_callbacks and curr not in seen:
            seen.add(curr)
            fired.append(mask_callbacks[curr])
    return fired


def _poll_loop():
    global _poll_thread
    me = threading.current_thread()
    prev_masks = None
    try:
        while True:
            with _lock:
                if not _uid_to_entry:
                    if _poll_thread is me:
                        _poll_thread = None
                    return
            any_connected = False
            try:
                curr_masks, any_connected = _read_controller_masks()
                with _lock:
                    recording = _recording_count > 0
                    mask_callbacks = dict(_uid_to_entry.values())
                if prev_masks is None or recording:
                    to_fire = []
                else:
                    to_fire = _select_callbacks(curr_masks, prev_masks, mask_callbacks)
                prev_masks = list(curr_masks)
                for cb in to_fire:
                    try:
                        cb()
                    except Exception:
                        print_exc()
            except Exception:
                print_exc()
            time.sleep(_POLL_INTERVAL_ACTIVE if any_connected else _POLL_INTERVAL_IDLE)
    finally:
        with _lock:
            if _poll_thread is me:
                _poll_thread = None
