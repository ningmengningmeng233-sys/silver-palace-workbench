"""
Windows Native Global Hotkey Manager (Zero Third-Party Dependencies).
Uses Win32 user32.RegisterHotKey on a dedicated message-loop thread so users can
toggle Invincible, 0 CD, 0.2x Bullet-Time, A/B Slot Swap, Monster Stun, and Reset
directly inside fullscreen UE5 gameplay without Alt+Tabbing.
"""
from __future__ import annotations
import os
import time
import threading
from typing import Dict, Any, List, Callable, Optional, Tuple

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

WM_HOTKEY = 0x0312
WM_APP_RELOAD = 0x8001
WM_APP_QUIT = 0x8002

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

VK_MAP: Dict[str, int] = {
    **{f"F{i}": 0x70 + (i - 1) for i in range(1, 13)},
    **{str(i): 0x30 + i for i in range(10)},
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    "NUMPAD0": 0x60, "NUMPAD1": 0x61, "NUMPAD2": 0x62, "NUMPAD3": 0x63,
    "NUMPAD4": 0x64, "NUMPAD5": 0x65, "NUMPAD6": 0x66, "NUMPAD7": 0x67,
    "NUMPAD8": 0x68, "NUMPAD9": 0x69,
    "INSERT": 0x2D, "DELETE": 0x2E, "HOME": 0x24, "END": 0x23,
    "PAGEUP": 0x21, "PAGEDOWN": 0x22, "PAUSE": 0x13,
}

DEFAULT_BINDINGS: List[Dict[str, Any]] = [
    {
        "action": "toggle_invincible",
        "label": "切换真无敌 / 60Hz 锁满血",
        "combo": "Ctrl+Alt+F1",
        "enabled": True,
    },
    {
        "action": "toggle_zero_cd",
        "label": "切换技能零冷却 & 零消耗",
        "combo": "Ctrl+Alt+F2",
        "enabled": True,
    },
    {
        "action": "toggle_bullet_time",
        "label": "切换 0.20x 子弹时间慢放 ↔ 1.0x 原速",
        "combo": "Ctrl+Alt+F3",
        "enabled": True,
    },
    {
        "action": "swap_ab_slot",
        "label": "一键 A ↔ B 方案槽毫秒瞬切",
        "combo": "Ctrl+Alt+F4",
        "enabled": True,
    },
    {
        "action": "monster_stun_all",
        "label": "场内怪物一键打满失衡晕眩",
        "combo": "Ctrl+Alt+F5",
        "enabled": True,
    },
    {
        "action": "reset_defaults",
        "label": "一键还原所有数值与锁定状态",
        "combo": "Ctrl+Alt+F6",
        "enabled": True,
    },
]


def parse_combo(combo: str) -> Optional[Tuple[int, int, str]]:
    """Parse combo string like 'Ctrl+Alt+F1' into (win_mods, vk, normalized_str)."""
    raw = str(combo or "").strip()
    if not raw:
        return None
    parts = [p.strip().upper() for p in raw.split("+") if p.strip()]
    if not parts:
        return None

    mods = MOD_NOREPEAT
    mod_names: List[str] = []
    vk = 0
    key_name = ""
    for tok in parts:
        if tok in ("CTRL", "CONTROL"):
            mods |= MOD_CONTROL
            if "Ctrl" not in mod_names:
                mod_names.append("Ctrl")
        elif tok == "ALT":
            mods |= MOD_ALT
            if "Alt" not in mod_names:
                mod_names.append("Alt")
        elif tok == "SHIFT":
            mods |= MOD_SHIFT
            if "Shift" not in mod_names:
                mod_names.append("Shift")
        elif tok in VK_MAP:
            vk = VK_MAP[tok]
            key_name = tok
        else:
            return None

    if vk == 0:
        return None
    norm = "+".join(mod_names + [key_name]) if mod_names else key_name
    return mods, vk, norm


class GlobalHotkeyManager:
    def __init__(
        self,
        dispatcher: Callable[[str], Dict[str, Any]],
        initial_enabled: bool = False,
        initial_bindings: Optional[List[Dict[str, Any]]] = None,
    ):
        self._dispatcher = dispatcher
        self._lock = threading.RLock()
        self._enabled: bool = bool(initial_enabled)
        self._bindings: List[Dict[str, Any]] = self._merge_bindings(initial_bindings)
        self._registered: Dict[int, Dict[str, Any]] = {}
        self._reg_errors: Dict[str, str] = {}
        self._last_event: Optional[Dict[str, Any]] = None
        self._thread: Optional[threading.Thread] = None
        self._thread_id: int = 0
        self._ready_ev = threading.Event()
        self._supported = (os.name == "nt")

        if self._supported:
            self._thread = threading.Thread(target=self._win32_loop, daemon=True, name="SPGlobalHotkeys")
            self._thread.start()
            self._ready_ev.wait(timeout=2.0)

    @staticmethod
    def _merge_bindings(custom: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        by_action = {d["action"]: dict(d) for d in DEFAULT_BINDINGS}
        if isinstance(custom, list):
            for item in custom:
                if not isinstance(item, dict):
                    continue
                act = str(item.get("action") or "")
                if act in by_action:
                    parsed = parse_combo(str(item.get("combo") or ""))
                    if parsed:
                        by_action[act]["combo"] = parsed[2]
                    if "enabled" in item:
                        by_action[act]["enabled"] = bool(item["enabled"])
        return [by_action[d["action"]] for d in DEFAULT_BINDINGS]

    def _win32_loop(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = int(kernel32.GetCurrentThreadId())

        msg = wintypes.MSG()
        # Force message queue creation before signaling ready
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._apply_registrations_in_thread(user32)
        self._ready_ev.set()

        while True:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
            if msg.message == WM_APP_QUIT:
                break
            if msg.message == WM_APP_RELOAD:
                self._apply_registrations_in_thread(user32)
                continue
            if msg.message == WM_HOTKEY:
                hk_id = int(msg.wParam)
                with self._lock:
                    binding = self._registered.get(hk_id)
                if binding:
                    act = str(binding["action"])
                    threading.Thread(
                        target=self._run_action_async,
                        args=(act, binding["combo"], "hotkey"),
                        daemon=True,
                    ).start()

        self._clear_registrations_in_thread(user32)

    def _clear_registrations_in_thread(self, user32) -> None:
        with self._lock:
            for hk_id in list(self._registered.keys()):
                try:
                    user32.UnregisterHotKey(None, hk_id)
                except Exception:
                    pass
            self._registered.clear()
            self._reg_errors.clear()

    def _apply_registrations_in_thread(self, user32) -> None:
        self._clear_registrations_in_thread(user32)
        with self._lock:
            if not self._enabled:
                return
            for idx, b in enumerate(self._bindings, start=101):
                if not b.get("enabled", True):
                    continue
                parsed = parse_combo(str(b.get("combo") or ""))
                if not parsed:
                    self._reg_errors[b["action"]] = "invalid_combo"
                    continue
                mods, vk, norm = parsed
                ok = bool(user32.RegisterHotKey(None, idx, mods, vk))
                if ok:
                    self._registered[idx] = {"action": b["action"], "combo": norm, "label": b["label"]}
                else:
                    self._reg_errors[b["action"]] = "already_in_use_by_another_app"

    def _signal_reload(self) -> None:
        if self._supported and self._thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_APP_RELOAD, 0, 0)
            except Exception:
                pass

    def _run_action_async(self, action: str, combo: str, source: str) -> Dict[str, Any]:
        try:
            res = self._dispatcher(action)
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        ev = {
            "action": action,
            "combo": combo,
            "source": source,
            "ok": bool(res.get("ok")),
            "message": str(res.get("message") or action),
            "timestamp": time.time(),
        }
        with self._lock:
            self._last_event = ev
        return {**res, "event": ev}

    def trigger_action(self, action: str, source: str = "ui") -> Dict[str, Any]:
        with self._lock:
            b = next((x for x in self._bindings if x["action"] == action), None)
            combo = b["combo"] if b else ""
        return self._run_action_async(action, combo, source)

    def configure(
        self,
        enabled: Optional[bool] = None,
        bindings: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if enabled is not None:
                self._enabled = bool(enabled)
            if bindings is not None:
                self._bindings = self._merge_bindings(bindings)
        self._signal_reload()
        time.sleep(0.06)
        return self.get_status()

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            reg_actions = {v["action"] for v in self._registered.values()}
            items = []
            for b in self._bindings:
                act = b["action"]
                items.append({
                    "action": act,
                    "label": b["label"],
                    "combo": b["combo"],
                    "enabled": bool(b.get("enabled", True)),
                    "registered": act in reg_actions,
                    "error": self._reg_errors.get(act, ""),
                })
            return {
                "ok": True,
                "supported": self._supported,
                "enabled": self._enabled,
                "registered_count": len(self._registered),
                "bindings": items,
                "last_event": self._last_event,
            }

    def shutdown(self) -> None:
        if self._supported and self._thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_APP_QUIT, 0, 0)
            except Exception:
                pass
