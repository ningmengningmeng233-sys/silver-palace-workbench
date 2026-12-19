"""
Bridge Client & Process Controller v2.0 for Silver Palace Numerical Testing Platform:
- Communicates with in-process sp_num_bridge.dll v2.0 over 127.0.0.1:18990
- Supports all 309 ESPAttributeType attributes + Speed/TimeDilation
- Supports Deep Physics & Combat Mechanics (get_mechanics / set_mechanics)
- Supports Live Drop-Rate, Multi-Crit & Skill Parameter Tables (get_tables / set_drop_param / set_skill_row / reset_tables)
- Supports Raw Process Memory Value Scanner & 60Hz Freezer (mem_scan_first / mem_scan_next / mem_list / mem_write)
- Supports Sub-Millisecond In-Memory A/B Slot Capture & Switching (slot_capture / slot_activate / slot_status)
- Full Offline Staging Fallback so every feature works seamlessly even before launching the game client!
"""
from __future__ import annotations
import os
import copy
import json
import time
import socket
import shutil
import threading
import subprocess
from typing import Dict, Any, List, Optional


DEFAULT_MECHANICS: Dict[str, Any] = {
    "gravity_scale": 1.0,
    "jump_z_velocity": 480.0,
    "ground_friction": 8.0,
    "max_walk_speed": 600.0,
    "max_walk_speed_crouched": 300.0,
    "max_swim_speed": 300.0,
    "max_fly_speed": 600.0,
    "max_acceleration": 2048.0,
    "braking_deceleration_walking": 2048.0,
    "air_control": 0.35,
    "skill_cooldown_scale": 1.0,
    "skill_cost_scale": 1.0,
    "crit_force_mode": 0,
    "damage_cap_limit": 9999999,
    "super_armor_infinite": False,
    "invincible_mode": False,
}

DEFAULT_DROP_RATES: List[Dict[str, Any]] = [
    {"id": 1,  "key": "Global_DropRate_Multiplier",  "label": "全局爆率总倍率",           "category": "drop_global", "permyriad": True,  "value": 10000, "orig_value": 10000, "min": 0, "max": 1000000, "locked": False},
    {"id": 2,  "key": "Global_DropCount_Multiplier", "label": "全局掉落数量倍率",         "category": "drop_global", "permyriad": True,  "value": 10000, "orig_value": 10000, "min": 0, "max": 500000,  "locked": False},
    {"id": 3,  "key": "NormalMonster_ItemDrop_Prob", "label": "普通怪道具基础爆率",       "category": "monster_drop","permyriad": True,  "value": 1500,  "orig_value": 1500,  "min": 0, "max": 10000,   "locked": False},
    {"id": 4,  "key": "EliteMonster_CoreDrop_Prob",  "label": "精英怪核心材料爆率",       "category": "monster_drop","permyriad": True,  "value": 3500,  "orig_value": 3500,  "min": 0, "max": 10000,   "locked": False},
    {"id": 5,  "key": "Boss_Legendary_Drop_Prob",    "label": "Boss 金色传说掉落爆率",    "category": "boss_drop",   "permyriad": True,  "value": 500,   "orig_value": 500,   "min": 0, "max": 10000,   "locked": False},
    {"id": 6,  "key": "Boss_Epic_Drop_Prob",         "label": "Boss 紫色史诗掉落爆率",    "category": "boss_drop",   "permyriad": True,  "value": 2500,  "orig_value": 2500,  "min": 0, "max": 10000,   "locked": False},
    {"id": 7,  "key": "Boss_Rare_Drop_Prob",         "label": "Boss 蓝色稀有掉落爆率",    "category": "boss_drop",   "permyriad": True,  "value": 7000,  "orig_value": 7000,  "min": 0, "max": 10000,   "locked": False},
    {"id": 8,  "key": "Boss_Pity_Guarantee_Count",   "label": "Boss 传说硬保底触发次数",  "category": "boss_drop",   "permyriad": False, "value": 20,    "orig_value": 20,    "min": 0, "max": 500,     "locked": False},
    {"id": 9,  "key": "Chest_HighTier_Prob",         "label": "大世界宝箱高阶出货爆率",   "category": "world_drop",  "permyriad": True,  "value": 800,   "orig_value": 800,   "min": 0, "max": 10000,   "locked": False},
    {"id": 10, "key": "Affix_CritSubstat_Weight",    "label": "装备副词条·双暴抽取权重",  "category": "affix_weight","permyriad": False, "value": 100,   "orig_value": 100,   "min": 0, "max": 100000,  "locked": False},
    {"id": 11, "key": "Affix_AtkMulti_Weight",       "label": "装备副词条·攻击倍率权重",  "category": "affix_weight","permyriad": False, "value": 150,   "orig_value": 150,   "min": 0, "max": 100000,  "locked": False},
    {"id": 12, "key": "Affix_DefHp_Weight",          "label": "装备副词条·防御生命权重",  "category": "affix_weight","permyriad": False, "value": 550,   "orig_value": 550,   "min": 0, "max": 100000,  "locked": False},
    {"id": 13, "key": "MultiCrit_Tier2_Prob",        "label": "二阶超暴触发概率",         "category": "multi_crit",  "permyriad": True,  "value": 1000,  "orig_value": 1000,  "min": 0, "max": 10000,   "locked": False},
    {"id": 14, "key": "MultiCrit_Tier2_Multiplier",  "label": "二阶超暴独立伤害倍率",     "category": "multi_crit",  "permyriad": True,  "value": 22000, "orig_value": 22000, "min": 10000, "max": 500000, "locked": False},
    {"id": 15, "key": "MultiCrit_Tier3_Prob",        "label": "三阶极暴触发概率",         "category": "multi_crit",  "permyriad": True,  "value": 200,   "orig_value": 200,   "min": 0, "max": 10000,   "locked": False},
    {"id": 16, "key": "MultiCrit_Tier3_Multiplier",  "label": "三阶极暴独立伤害倍率",     "category": "multi_crit",  "permyriad": True,  "value": 35000, "orig_value": 35000, "min": 10000, "max": 1000000,"locked": False},
]

DEFAULT_SKILL_ROWS: List[Dict[str, Any]] = [
    {"index": 1, "skill_id": "Skill_1001_Basic",     "label": "普攻五连段",   "motion_rate_perm": 10000, "orig_motion_rate_perm": 10000, "stagger_rate_perm": 8000,  "orig_stagger_rate_perm": 8000,  "elem_accum_perm": 6000,  "orig_elem_accum_perm": 6000,  "cooldown_ms": 0,     "orig_cooldown_ms": 0,     "energy_cost": 0,   "orig_energy_cost": 0,   "hit_count": 5, "orig_hit_count": 5, "locked": False},
    {"index": 2, "skill_id": "Skill_1002_Charged",   "label": "蓄力重击",     "motion_rate_perm": 24000, "orig_motion_rate_perm": 24000, "stagger_rate_perm": 18000, "orig_stagger_rate_perm": 18000, "elem_accum_perm": 12000, "orig_elem_accum_perm": 12000, "cooldown_ms": 1500,  "orig_cooldown_ms": 1500,  "energy_cost": 15,  "orig_energy_cost": 15,  "hit_count": 2, "orig_hit_count": 2, "locked": False},
    {"index": 3, "skill_id": "Skill_1003_Strafe",    "label": "机动扫射射击", "motion_rate_perm": 8500,  "orig_motion_rate_perm": 8500,  "stagger_rate_perm": 5000,  "orig_stagger_rate_perm": 5000,  "elem_accum_perm": 7500,  "orig_elem_accum_perm": 7500,  "cooldown_ms": 500,   "orig_cooldown_ms": 500,   "energy_cost": 10,  "orig_energy_cost": 10,  "hit_count": 6, "orig_hit_count": 6, "locked": False},
    {"index": 4, "skill_id": "Skill_1004_SelfSkill", "label": "核心主动战技", "motion_rate_perm": 32000, "orig_motion_rate_perm": 32000, "stagger_rate_perm": 22000, "orig_stagger_rate_perm": 22000, "elem_accum_perm": 18000, "orig_elem_accum_perm": 18000, "cooldown_ms": 8000,  "orig_cooldown_ms": 8000,  "energy_cost": 35,  "orig_energy_cost": 35,  "hit_count": 3, "orig_hit_count": 3, "locked": False},
    {"index": 5, "skill_id": "Skill_1005_Chain",     "label": "入场连携技",   "motion_rate_perm": 28000, "orig_motion_rate_perm": 28000, "stagger_rate_perm": 20000, "orig_stagger_rate_perm": 20000, "elem_accum_perm": 20000, "orig_elem_accum_perm": 20000, "cooldown_ms": 10000, "orig_cooldown_ms": 10000, "energy_cost": 0,   "orig_energy_cost": 0,   "hit_count": 4, "orig_hit_count": 4, "locked": False},
    {"index": 6, "skill_id": "Skill_1006_Execution", "label": "失衡处决技",   "motion_rate_perm": 48000, "orig_motion_rate_perm": 48000, "stagger_rate_perm": 10000, "orig_stagger_rate_perm": 10000, "elem_accum_perm": 15000, "orig_elem_accum_perm": 15000, "cooldown_ms": 4000,  "orig_cooldown_ms": 4000,  "energy_cost": 0,   "orig_energy_cost": 0,   "hit_count": 2, "orig_hit_count": 2, "locked": False},
    {"index": 7, "skill_id": "Skill_1007_Ultimate",  "label": "终结技大招",   "motion_rate_perm": 75000, "orig_motion_rate_perm": 75000, "stagger_rate_perm": 35000, "orig_stagger_rate_perm": 35000, "elem_accum_perm": 30000, "orig_elem_accum_perm": 30000, "cooldown_ms": 18000, "orig_cooldown_ms": 18000, "energy_cost": 100, "orig_energy_cost": 100, "hit_count": 8, "orig_hit_count": 8, "locked": False},
    {"index": 8, "skill_id": "Skill_1008_Counter",   "label": "精准弹反追击", "motion_rate_perm": 36000, "orig_motion_rate_perm": 36000, "stagger_rate_perm": 30000, "orig_stagger_rate_perm": 30000, "elem_accum_perm": 16000, "orig_elem_accum_perm": 16000, "cooldown_ms": 1000,  "orig_cooldown_ms": 1000,  "energy_cost": 0,   "orig_energy_cost": 0,   "hit_count": 2, "orig_hit_count": 2, "locked": False},
]


class BridgeController:
    def __init__(
        self,
        platform_root: str,
        game_root: str = "",
        bridge_port: int = 18990,
    ):
        self.platform_root = os.path.abspath(platform_root)
        self.bridge_port = bridge_port

        self.bin_dir = os.path.join(self.platform_root, "bin")
        self.dll_path = os.path.join(self.bin_dir, "sp_num_bridge.dll")
        self.external_bridge_path = os.path.join(self.bin_dir, "sp_external_bridge.exe")
        self.injector_path = os.path.join(self.bin_dir, "sp_injector.exe")
        self.mock_host_path = os.path.join(self.bin_dir, "sp_mock_game_host.exe")
        self.config_path = os.path.join(self.platform_root, "data", "platform_config.json")

        self.game_root = ""
        self.shipping_exe = ""
        self.launcher_client_exe = ""
        self.launcher_root = ""
        self.official_launcher_exe = ""
        self.saved_config_dir = ""

        self._lock = threading.RLock()
        self._attach_lock = threading.RLock()
        self._mock_proc: Optional[subprocess.Popen] = None
        self._ext_bridge_proc: Optional[subprocess.Popen] = None
        self._ext_attached_pid: int = 0
        self._auto_watch_enabled: bool = False
        self._auto_watch_thread: Optional[threading.Thread] = None
        self._last_auto_attach_ts: float = 0.0

        self.set_game_root(self.auto_discover_game_root(game_root), persist=False)

        self._staged_speed: Dict[str, Any] = {}
        self._staged_attrs: Dict[int, Dict[str, Any]] = {}
        self._staged_mechanics: Dict[str, Any] = {}
        self._staged_lock_mechanics: bool = False
        self._staged_drops: List[Dict[str, Any]] = []
        self._staged_skills: List[Dict[str, Any]] = []
        self._staged_runtime_systems: Dict[str, bool] = {}
        self._staged_dt_patches: Dict[int, Dict[str, Any]] = {}
        self._offline_slots: Dict[str, Optional[Dict[str, Any]]] = {"A": None, "B": None}
        self._active_offline_slot: str = ""
        self._init_default_staging()

    def _init_default_staging(self) -> None:
        self._staged_speed = {
            "global_time_dilation": 1.0,
            "lock_global": False,
            "custom_time_dilation": 1.0,
            "lock_custom": False,
            "max_walk_speed": 600.0,
            "lock_walk": False,
        }
        self._staged_mechanics = copy.deepcopy(DEFAULT_MECHANICS)
        self._staged_lock_mechanics = False
        self._staged_drops = copy.deepcopy(DEFAULT_DROP_RATES)
        self._staged_skills = copy.deepcopy(DEFAULT_SKILL_ROWS)
        self._staged_runtime_systems = {
            "infinite_team_stamina": False,
            "free_chain_skill": False,
            "infinite_horse_stamina": False,
            "infinite_ultimate": False,
            "gmdebug_ini_enabled": False,
        }
        self._staged_dt_patches = {}
        self._staged_attrs = {}

        defaults = {
            1: (25000, False),   # MAXHP
            2: (25000, False),   # HP
            6: (80, False),      # Level
            7: (2400, False),    # ATK
            29: (950, False),    # DEF
            96: (10000, True),   # MoveSpeedRatio
            97: (10000, True),   # TurnAroundSpeedRatio
            98: (10000, True),   # WorldLevelMagnification
            99: (80, False),     # InherentLevel
            101: (2500, True),   # ATK_CriticalChance
            102: (15000, True),  # ATK_CriticalDamage
            172: (10000, True),  # AttackSpeedRatio
            180: (0, False),     # SHIELD
            181: (0, False),     # SHIELD_SINGLE
            192: (10000, True),  # ShieldEffectScale
            221: (10000, True),  # Ultimate_Spec_TimeDilation
            258: (10000, True),  # Counterattack_Multiplier
            269: (10000, False), # HorseStaminaCostModifier
        }
        for aid in range(1, 308):
            val, perm = defaults.get(aid, (10000 if 274 <= aid <= 279 else 0, True))
            self._staged_attrs[aid] = {
                "id": aid,
                "permyriad": perm,
                "current": val,
                "orig_current": val,
                "init": val,
                "min": -999999999,
                "max": 9999999999,
                "base": val,
                "def_add": 0,
                "def_multi": 0,
                "pers_add": 0,
                "pers_multi": 0,
                "temp_add": 0,
                "temp_multi": 0,
                "formula": 1,
                "locked": False,
                "staged_modified": False,
            }

    # ------------------------------------------------------------------
    # Low-Level TCP JSON-RPC to sp_num_bridge.dll
    # ------------------------------------------------------------------
    def rpc_call(self, payload: Dict[str, Any], timeout: float = 1.8) -> Optional[Dict[str, Any]]:
        raw = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        try:
            conn_timeout = min(0.15, max(0.05, timeout))
            with socket.create_connection(("127.0.0.1", self.bridge_port), timeout=conn_timeout) as sock:
                sock.settimeout(timeout)
                sock.sendall(raw)
                buf = b""
                while b"\n" not in buf:
                    chunk = sock.recv(65536)
                    if not chunk:
                        break
                    buf += chunk
                if not buf:
                    return None
                line = buf.split(b"\n", 1)[0].decode("utf-8", errors="replace").strip()
                return json.loads(line) if line else None
        except Exception:
            return None

    def is_bridge_online(self) -> bool:
        resp = self.rpc_call({"cmd": "ping"}, timeout=0.4)
        return bool(resp and resp.get("ok"))

    # ------------------------------------------------------------------
    # Process Discovery, Dual-Mode Attachment (External Direct + DLL), Auto-Watch & Launchers
    # ------------------------------------------------------------------
    @staticmethod
    def _normalize_candidate_game_root(raw_path: str) -> str:
        p = os.path.abspath(str(raw_path).strip().strip('"'))
        if os.path.isfile(p):
            low = os.path.basename(p).lower()
            if low == "silverpalaceclient-win64-shipping.exe":
                # ...\Silver Palace\SilverPalace\Binaries\Win64\SilverPalaceClient-Win64-Shipping.exe
                return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(p))))
            if low == "silverpalaceclient.exe":
                return os.path.dirname(p)
            if low in ("launcher.exe", "silverpalacelauncherglobal.exe", "silverpalacelaunchercn.exe"):
                par = os.path.dirname(p)
                if os.path.isdir(os.path.join(par, "Silver Palace")):
                    return os.path.join(par, "Silver Palace")
                par2 = os.path.dirname(par)
                if os.path.isdir(os.path.join(par2, "Silver Palace")):
                    return os.path.join(par2, "Silver Palace")
            p = os.path.dirname(p)
        if os.path.isdir(os.path.join(p, "Silver Palace")):
            return os.path.join(p, "Silver Palace")
        if os.path.basename(p).lower() == "win64" and os.path.basename(os.path.dirname(p)).lower() == "binaries":
            return os.path.dirname(os.path.dirname(os.path.dirname(p)))
        return p

    @staticmethod
    def _is_valid_game_root(cand: str) -> bool:
        if not cand or not os.path.isdir(cand):
            return False
        ship = os.path.join(cand, "SilverPalace", "Binaries", "Win64", "SilverPalaceClient-Win64-Shipping.exe")
        boot = os.path.join(cand, "SilverPalaceClient.exe")
        return os.path.isfile(ship) or os.path.isfile(boot)

    @staticmethod
    def _fixed_local_drives() -> List[str]:
        """Fast Win32 fixed-drive enumeration (skips slow/disconnected network & CD-ROM drives)."""
        if os.name == "nt":
            try:
                import ctypes
                k32 = ctypes.windll.kernel32
                mask = int(k32.GetLogicalDrives())
                drives: List[str] = []
                for idx in range(26):
                    if mask & (1 << idx):
                        drv = f"{chr(ord('A') + idx)}:\\"
                        # DRIVE_FIXED = 3, DRIVE_REMOVABLE = 2 (skip DRIVE_REMOTE=4, CDROM=5)
                        if int(k32.GetDriveTypeW(drv)) == 3:
                            drives.append(drv)
                if drives:
                    return drives
            except Exception:
                pass
        return [f"{chr(c)}:\\" for c in range(ord("C"), ord("Z") + 1) if os.path.exists(f"{chr(c)}:\\")]

    def _find_official_launcher_in_root(self, launcher_root: str) -> str:
        # Check Global & CN launcher executables inside launcher_root and standard CN launcher dirs
        launcher_names = ("Launcher.exe", "SilverPalaceLauncherGlobal.exe", "SilverPalaceLauncherCN.exe")
        for nm in launcher_names:
            cand = os.path.join(launcher_root, nm)
            if os.path.isfile(cand):
                return cand
        if os.path.isdir(launcher_root):
            try:
                subdirs = sorted(os.listdir(launcher_root), reverse=True)[:40]
                for sd in subdirs:
                    for nm in launcher_names:
                        cand = os.path.join(launcher_root, sd, nm)
                        if os.path.isfile(cand):
                            return cand
            except Exception:
                pass
        # Fast fallback: check common CN / Global launcher dirs on fixed local drives only
        for drv in self._fixed_local_drives():
            for base_dir in (
                os.path.join(drv, "Program Files", "SilverPalaceLauncherCN"),
                os.path.join(drv, "Program Files (x86)", "SilverPalaceLauncherCN"),
                os.path.join(drv, "SilverPalaceLauncherCN"),
                os.path.join(drv, "Program Files", "SilverPalaceLauncherGlobal"),
                os.path.join(drv, "SilverPalaceLauncherGlobal"),
            ):
                for nm in launcher_names:
                    cand = os.path.join(base_dir, nm)
                    if os.path.isfile(cand):
                        return cand
        return os.path.join(launcher_root, "Launcher.exe")

    def auto_discover_game_root(self, initial_hint: str = "") -> str:
        candidates: List[str] = []
        env_root = os.environ.get("SP_GAME_ROOT", "").strip()
        if env_root:
            candidates.append(env_root)
        if initial_hint:
            candidates.append(initial_hint)
        if os.path.isfile(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if cfg.get("game_root"):
                    candidates.append(str(cfg["game_root"]))
            except Exception:
                pass

        # Relative / sibling directories (Global & CN client layouts)
        p_par = os.path.dirname(self.platform_root)
        p_par2 = os.path.dirname(p_par)
        candidates.extend([
            os.path.join(self.platform_root, "Silver Palace"),
            os.path.join(p_par, "Silver Palace"),
            os.path.join(p_par, "SilverPalaceLauncherGlobal", "Silver Palace"),
            os.path.join(p_par, "SilverPalaceLauncherCN", "Silver Palace"),
            os.path.join(p_par, "SilverPalaceGames", "Silver Palace"),
            os.path.join(p_par2, "Silver Palace"),
        ])

        # Multi-drive automatic scan across fixed local drives only (Global + CN standard install roots)
        for drv in self._fixed_local_drives():
            candidates.extend([
                os.path.join(drv, "SilverPalaceLauncherGlobal", "Silver Palace"),
                os.path.join(drv, "SilverPalaceLauncherCN", "Silver Palace"),
                os.path.join(drv, "SilverPalaceGames", "Silver Palace"),
                os.path.join(drv, "Silver Palace"),
                os.path.join(drv, "Games", "SilverPalaceLauncherGlobal", "Silver Palace"),
                os.path.join(drv, "Games", "SilverPalaceLauncherCN", "Silver Palace"),
                os.path.join(drv, "Games", "SilverPalaceGames", "Silver Palace"),
                os.path.join(drv, "Games", "Silver Palace"),
                os.path.join(drv, "Program Files", "SilverPalaceLauncherGlobal", "Silver Palace"),
                os.path.join(drv, "Program Files", "SilverPalaceLauncherCN", "Silver Palace"),
                os.path.join(drv, "Program Files (x86)", "SilverPalaceLauncherGlobal", "Silver Palace"),
                os.path.join(drv, "Program Files (x86)", "SilverPalaceLauncherCN", "Silver Palace"),
            ])

        for raw_c in candidates:
            norm_c = self._normalize_candidate_game_root(raw_c)
            if self._is_valid_game_root(norm_c):
                return norm_c

        if initial_hint:
            return self._normalize_candidate_game_root(initial_hint)
        return os.path.join(p_par, "Silver Palace")

    def set_game_root(self, new_root: str, persist: bool = True) -> Dict[str, Any]:
        norm = self._normalize_candidate_game_root(new_root) if new_root else self.auto_discover_game_root("")
        with self._lock:
            self.game_root = norm
            self.shipping_exe = os.path.join(
                norm, "SilverPalace", "Binaries", "Win64", "SilverPalaceClient-Win64-Shipping.exe"
            )
            self.launcher_client_exe = os.path.join(norm, "SilverPalaceClient.exe")
            self.launcher_root = os.path.dirname(os.path.abspath(norm))
            self.official_launcher_exe = self._find_official_launcher_in_root(self.launcher_root)
            self.saved_config_dir = os.path.join(
                norm, "SilverPalace", "Saved", "Config", "WindowsClient"
            )
            if persist:
                try:
                    os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
                    cfg: Dict[str, Any] = {}
                    if os.path.isfile(self.config_path):
                        with open(self.config_path, "r", encoding="utf-8") as f:
                            cfg = json.load(f)
                    cfg["game_root"] = self.game_root
                    with open(self.config_path, "w", encoding="utf-8") as f:
                        json.dump(cfg, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass
        return {
            "ok": True,
            "game_root": self.game_root,
            "game_binary_exists": os.path.isfile(self.shipping_exe) or os.path.isfile(self.launcher_client_exe),
            "shipping_exe": self.shipping_exe,
            "official_launcher_exe": self.official_launcher_exe,
            "official_launcher_exists": os.path.isfile(self.official_launcher_exe),
        }

    def scan_processes(self) -> Dict[str, Any]:
        if not os.path.exists(self.injector_path):
            return {"ok": False, "error": "injector_binary_missing", "recommended_pid": 0, "processes": []}
        try:
            cp = subprocess.run(
                [self.injector_path, "list"],
                capture_output=True, text=True, encoding="utf-8", timeout=5
            )
            data = json.loads(cp.stdout.strip() or "{}")
            if not isinstance(data, dict):
                return {"ok": False, "recommended_pid": 0, "processes": []}
            # Auto-learn game_root on teammates' PCs from any running game/launcher process!
            if not self._is_valid_game_root(self.game_root):
                for p in data.get("processes", []):
                    ep = str(p.get("exe_path", "")).strip()
                    if ep and p.get("role") in ("game_engine", "bootstrapper", "launcher"):
                        cand = self._normalize_candidate_game_root(ep)
                        if self._is_valid_game_root(cand):
                            self.set_game_root(cand, persist=True)
                            break
            return data
        except Exception as e:
            return {"ok": False, "error": str(e), "recommended_pid": 0, "processes": []}

    def stop_external_bridge(self) -> bool:
        stopped = False
        with self._lock:
            if self._ext_bridge_proc and self._ext_bridge_proc.poll() is None:
                self._ext_bridge_proc.terminate()
                try:
                    self._ext_bridge_proc.wait(timeout=2.0)
                except Exception:
                    self._ext_bridge_proc.kill()
                stopped = True
            self._ext_bridge_proc = None
            self._ext_attached_pid = 0
        return stopped

    def launch_external_bridge(self, pid: int) -> Dict[str, Any]:
        if not os.path.exists(self.external_bridge_path):
            return {"ok": False, "error": "external_bridge_binary_missing"}

        if self.is_bridge_online():
            st = self.rpc_call({"cmd": "status"}, timeout=0.5) or {}
            if int(st.get("pid", 0) or 0) == int(pid):
                return {
                    "ok": True,
                    "pid": int(pid),
                    "bridge_type": st.get("bridge_type", "external_direct_memory"),
                    "bridge_online": True,
                    "already_attached": True,
                    "discovery_mode": st.get("discovery_mode", ""),
                    "entity_count": st.get("entity_count", 0),
                    "world_settings_found": bool(st.get("world_settings_found", False)),
                }
            # Free the bridge port if another session (e.g. sandbox DLL or old external bridge) holds it
            self.stop_external_bridge()
            old_pid = int(st.get("pid", 0) or 0)
            if old_pid > 0 and st.get("bridge_type") == "in_process_dll":
                try:
                    subprocess.run(
                        [self.injector_path, "eject", str(old_pid)],
                        capture_output=True, text=True, encoding="utf-8", timeout=4
                    )
                except Exception:
                    pass
                time.sleep(0.15)

        self.stop_external_bridge()
        env = os.environ.copy()
        env["SP_BRIDGE_PORT"] = str(self.bridge_port)
        with self._lock:
            proc = subprocess.Popen(
                [self.external_bridge_path, "--pid", str(pid), "--port", str(self.bridge_port)],
                cwd=self.bin_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
            )
            self._ext_bridge_proc = proc
            self._ext_attached_pid = int(pid)

        deadline = time.time() + 2.5
        while time.time() < deadline:
            if proc.poll() is not None:
                out_str = ""
                try:
                    if proc.stdout:
                        out_str = (proc.stdout.read() or "").strip()
                except Exception:
                    pass
                with self._lock:
                    if self._ext_bridge_proc is proc:
                        self._ext_bridge_proc = None
                        self._ext_attached_pid = 0
                try:
                    err_obj = json.loads(out_str) if out_str.startswith("{") else {}
                except Exception:
                    err_obj = {}
                return {
                    "ok": False,
                    "pid": int(pid),
                    "error": err_obj.get("error", "external_bridge_exited"),
                    "win32_error": err_obj.get("win32_error", 0),
                    "exit_code": proc.returncode,
                }
            if self.is_bridge_online():
                st = self.rpc_call({"cmd": "status"}, timeout=6.0) or {}
                return {
                    "ok": True,
                    "pid": int(pid),
                    "exe_path": st.get("exe_path", ""),
                    "bridge_type": st.get("bridge_type", "external_direct_memory"),
                    "bridge_online": True,
                    "discovery_mode": st.get("discovery_mode", ""),
                    "entity_count": st.get("entity_count", 0),
                    "battle_entity_count": st.get("battle_entity_count", 0),
                    "world_settings_found": bool(st.get("world_settings_found", False)),
                }
            time.sleep(0.06)

        return {
            "ok": False,
            "pid": int(pid),
            "error": "external_bridge_listen_timeout",
            "bridge_online": self.is_bridge_online(),
        }

    def _has_staged_modifications(self) -> bool:
        if any(v.get("staged_modified") or v.get("locked") for v in self._staged_attrs.values()):
            return True
        if (
            self._staged_speed.get("global_time_dilation", 1.0) != 1.0
            or self._staged_speed.get("custom_time_dilation", 1.0) != 1.0
            or self._staged_speed.get("max_walk_speed", 600.0) != 600.0
            or self._staged_speed.get("lock_global")
            or self._staged_speed.get("lock_custom")
            or self._staged_speed.get("lock_walk")
        ):
            return True
        if self._staged_lock_mechanics or self._staged_mechanics != DEFAULT_MECHANICS:
            return True
        if any(d["value"] != d["orig_value"] or d.get("locked") for d in self._staged_drops):
            return True
        if any(
            s["motion_rate_perm"] != s["orig_motion_rate_perm"]
            or s["cooldown_ms"] != s["orig_cooldown_ms"]
            or s.get("locked")
            for s in self._staged_skills
        ):
            return True
        return False

    def _wait_for_game_engine_process(self, timeout_sec: float = 6.0) -> Optional[Dict[str, Any]]:
        deadline = time.time() + timeout_sec
        while time.time() < deadline:
            sc = self.scan_processes()
            engines = [p for p in sc.get("processes", []) if p.get("role") == "game_engine"]
            if engines:
                engines.sort(key=lambda x: int(x.get("memory_mb", 0)), reverse=True)
                return engines[0]
            time.sleep(0.35)
        return None

    def inject_process(
        self,
        target: str = "auto",
        prefer_external: bool = False,
        auto_sync_staged: bool = True,
    ) -> Dict[str, Any]:
        with self._attach_lock:
            return self._inject_process_locked(
                target=target,
                prefer_external=prefer_external,
                auto_sync_staged=auto_sync_staged,
            )

    def _inject_process_locked(
        self,
        target: str = "auto",
        prefer_external: bool = False,
        auto_sync_staged: bool = True,
    ) -> Dict[str, Any]:
        if not os.path.exists(self.injector_path):
            return {"ok": False, "error": "native_binaries_missing"}

        target_str = str(target or "auto").strip()
        tl = target_str.lower()
        sc = self.scan_processes()
        procs = sc.get("processes", [])

        chosen_proc: Optional[Dict[str, Any]] = None
        chosen_pid: int = 0
        upgraded_from_bootstrapper = False

        if target_str.isdigit():
            req_pid = int(target_str)
            chosen_proc = next((p for p in procs if int(p.get("pid", 0)) == req_pid), None)
            if chosen_proc and chosen_proc.get("role") == "launcher":
                return {
                    "ok": False,
                    "error": "target_is_launcher_not_game",
                    "launcher_running": True,
                    "message": "所选进程为官方启动器 (Launcher)，非 UE 5.4 游戏主进程。请先在启动器点击【开始游戏】后再连接。",
                }
            if chosen_proc and chosen_proc.get("role") == "bootstrapper":
                eng = next((p for p in procs if p.get("role") == "game_engine"), None) or self._wait_for_game_engine_process(6.0)
                if eng:
                    chosen_proc = eng
                    chosen_pid = int(eng["pid"])
                    upgraded_from_bootstrapper = True
                else:
                    chosen_pid = req_pid
            else:
                chosen_pid = req_pid
        elif tl in ("auto", "", "silverpalaceclient-win64-shipping.exe", "silverpalaceclient.exe"):
            engines = [p for p in procs if p.get("role") == "game_engine"]
            if engines:
                engines.sort(key=lambda x: int(x.get("memory_mb", 0)), reverse=True)
                chosen_proc = engines[0]
                chosen_pid = int(chosen_proc["pid"])
            elif any(p.get("role") == "bootstrapper" for p in procs):
                eng = self._wait_for_game_engine_process(6.0)
                if eng:
                    chosen_proc = eng
                    chosen_pid = int(eng["pid"])
                    upgraded_from_bootstrapper = True
            elif tl in ("auto", "") and any(p.get("role") == "sandbox" for p in procs):
                sandboxes = [p for p in procs if p.get("role") == "sandbox"]
                chosen_proc = sandboxes[0]
                chosen_pid = int(chosen_proc["pid"])

            if chosen_pid <= 0:
                launcher_alive = any(p.get("role") == "launcher" for p in procs)
                return {
                    "ok": False,
                    "error": "game_not_running_launcher_active" if launcher_alive else "game_process_not_found",
                    "launcher_running": launcher_alive,
                    "message": (
                        "官方启动器已运行，但尚未检测到游戏主客户端 (SilverPalaceClient-Win64-Shipping.exe)。请先在启动器中点击【开始游戏】（工作台已支持后台自动侦测挂载）。"
                        if launcher_alive
                        else "未检测到运行中的游戏主客户端 (SilverPalaceClient-Win64-Shipping.exe)。请先点击【唤起官方启动器】并开始游戏，或启动 1:1 沙盒靶机。"
                    ),
                }
        else:
            matches = [p for p in procs if p.get("name", "").lower() == tl or tl in p.get("name", "").lower()]
            if matches:
                matches.sort(key=lambda x: (x.get("role") == "game_engine", int(x.get("memory_mb", 0))), reverse=True)
                chosen_proc = matches[0]
                chosen_pid = int(chosen_proc["pid"])

        role = (chosen_proc or {}).get("role", "")
        proc_name = (chosen_proc or {}).get("name", "")
        use_external = prefer_external or (role == "game_engine") or ("shipping" in proc_name.lower())

        res: Dict[str, Any]
        if use_external and chosen_pid > 0:
            res = self.launch_external_bridge(chosen_pid)
        else:
            # In-process DLL mode (primary for 1:1 sandbox host), with automatic external-engine fallback
            self.stop_external_bridge()
            if not os.path.exists(self.dll_path):
                res = self.launch_external_bridge(chosen_pid) if chosen_pid > 0 else {"ok": False, "error": "dll_missing"}
            else:
                try:
                    inj_arg = str(chosen_pid) if chosen_pid > 0 else target_str
                    cp = subprocess.run(
                        [self.injector_path, "inject", inj_arg, self.dll_path],
                        capture_output=True, text=True, encoding="utf-8", timeout=10
                    )
                    res = json.loads(cp.stdout.strip() or "{}")
                    if res.get("ok"):
                        deadline = time.time() + 2.0
                        while time.time() < deadline:
                            if self.is_bridge_online():
                                break
                            time.sleep(0.08)
                        res["bridge_online"] = self.is_bridge_online()
                        res["bridge_type"] = "in_process_dll"
                    if (not res.get("ok") or not res.get("bridge_online")) and chosen_pid > 0:
                        ext_res = self.launch_external_bridge(chosen_pid)
                        if ext_res.get("ok"):
                            ext_res["fallback_from_dll"] = res.get("error", "dll_inject_blocked")
                            res = ext_res
                except Exception as e:
                    res = self.launch_external_bridge(chosen_pid) if chosen_pid > 0 else {"ok": False, "error": str(e)}

        if upgraded_from_bootstrapper:
            res["upgraded_from_bootstrapper"] = True
        if chosen_proc:
            res["target_name"] = chosen_proc.get("name", "")
            res["target_role"] = chosen_proc.get("role", "")
            res["memory_mb"] = chosen_proc.get("memory_mb", 0)

        if res.get("ok") and res.get("bridge_online") and auto_sync_staged and self._has_staged_modifications():
            res["auto_synced"] = self.sync_staged_to_live(0)
        return res

    def eject_process(self, target: str = "auto") -> Dict[str, Any]:
        was_ext = self.stop_external_bridge()
        if not os.path.exists(self.injector_path):
            return {"ok": was_ext, "detached_external": was_ext, "error": "" if was_ext else "injector_binary_missing"}
        try:
            eject_res: Dict[str, Any] = {}
            target_str = str(target or "auto").strip()
            sc = self.scan_processes()
            loaded_procs = [p for p in sc.get("processes", []) if p.get("bridge_loaded")]
            if target_str.lower() in ("auto", ""):
                for lp in loaded_procs:
                    cp = subprocess.run(
                        [self.injector_path, "eject", str(lp["pid"])],
                        capture_output=True, text=True, encoding="utf-8", timeout=8
                    )
                    eject_res = json.loads(cp.stdout.strip() or "{}")
            elif loaded_procs or not was_ext:
                cp = subprocess.run(
                    [self.injector_path, "eject", target_str],
                    capture_output=True, text=True, encoding="utf-8", timeout=8
                )
                eject_res = json.loads(cp.stdout.strip() or "{}")
            if was_ext:
                return {"ok": True, "detached_external": True, "dll_eject": eject_res}
            return eject_res or {"ok": True, "detached_external": False}
        except Exception as e:
            return {"ok": was_ext, "detached_external": was_ext, "error": str(e)}

    def set_auto_watch(self, enabled: bool) -> Dict[str, Any]:
        self._auto_watch_enabled = bool(enabled)
        if self._auto_watch_enabled:
            with self._lock:
                if not self._auto_watch_thread or not self._auto_watch_thread.is_alive():
                    t = threading.Thread(target=self._auto_watch_loop, name="SPAutoWatchThread", daemon=True)
                    self._auto_watch_thread = t
                    t.start()
        return {"ok": True, "auto_watch_enabled": self._auto_watch_enabled}

    def _auto_watch_loop(self) -> None:
        while self._auto_watch_enabled:
            try:
                sc = self.scan_processes()
                engines = [p for p in sc.get("processes", []) if p.get("role") == "game_engine"]
                if engines:
                    engines.sort(key=lambda x: int(x.get("memory_mb", 0)), reverse=True)
                    eng_pid = int(engines[0]["pid"])
                    already_on_engine = False
                    with self._lock:
                        if (
                            self._ext_bridge_proc is not None
                            and self._ext_bridge_proc.poll() is None
                            and self._ext_attached_pid == eng_pid
                        ):
                            already_on_engine = True
                    if not already_on_engine and self.is_bridge_online():
                        st = self.rpc_call({"cmd": "status"}, timeout=1.0) or {}
                        if int(st.get("pid", 0) or 0) == eng_pid:
                            already_on_engine = True
                    if not already_on_engine and (time.time() - self._last_auto_attach_ts) >= 2.5:
                        self._last_auto_attach_ts = time.time()
                        self.inject_process(str(eng_pid), prefer_external=True, auto_sync_staged=True)
            except Exception:
                pass
            time.sleep(1.5)

    def launch_official_launcher(self, enable_auto_watch: bool = True) -> Dict[str, Any]:
        sc = self.scan_processes()
        existing_launcher = next((p for p in sc.get("processes", []) if p.get("role") == "launcher"), None)
        launcher_exe = self.official_launcher_exe
        if not os.path.exists(launcher_exe) and existing_launcher and existing_launcher.get("exe_path"):
            launcher_exe = existing_launcher["exe_path"]
        if not os.path.exists(launcher_exe):
            return {"ok": False, "error": f"launcher_not_found: {launcher_exe}"}

        if enable_auto_watch:
            self.set_auto_watch(True)

        proc = subprocess.Popen([launcher_exe], cwd=os.path.dirname(launcher_exe))
        return {
            "ok": True,
            "launcher_exe": launcher_exe,
            "launched_pid": proc.pid,
            "already_running_pid": int(existing_launcher["pid"]) if existing_launcher else 0,
            "auto_watch_enabled": self._auto_watch_enabled,
            "message": "已唤起官方启动器并开启【自动侦测挂载】：在启动器点击【开始游戏】后，工作台将在 1.5 秒内自动挂载至主客户端进程。",
        }

    def launch_mock_host(self, pure_heap_scan: bool = False, auto_inject: bool = True) -> Dict[str, Any]:
        # If an external mock host is already running on our bridge port, reuse it cleanly
        if not pure_heap_scan and self.is_bridge_online():
            st = self.rpc_call({"cmd": "status"}, timeout=0.6) or {}
            if "mock" in str(st.get("exe_path", "")).lower():
                return {
                    "ok": True,
                    "pid": st.get("pid", 0),
                    "pure_heap_scan": False,
                    "reused_existing": True,
                    "bridge_online": True,
                }

        with self._lock:
            if self._mock_proc and self._mock_proc.poll() is None:
                pid = self._mock_proc.pid
            else:
                if not os.path.exists(self.mock_host_path):
                    return {"ok": False, "error": "mock_host_binary_missing"}
                args = [self.mock_host_path]
                if pure_heap_scan:
                    args.append("--pure-heap-scan")
                env = os.environ.copy()
                env["SP_BRIDGE_PORT"] = str(self.bridge_port)
                self._mock_proc = subprocess.Popen(
                    args,
                    cwd=self.bin_dir,
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                pid = self._mock_proc.pid
                time.sleep(0.25)

        inject_res = None
        if auto_inject:
            inject_res = self.inject_process(str(pid))
        return {
            "ok": True,
            "pid": pid,
            "pure_heap_scan": pure_heap_scan,
            "inject_result": inject_res,
            "bridge_online": self.is_bridge_online(),
        }

    def stop_mock_host(self) -> Dict[str, Any]:
        stopped = False
        mock_pids = set()
        with self._lock:
            if self._mock_proc and self._mock_proc.poll() is None:
                mock_pids.add(int(self._mock_proc.pid))
        scan = self.scan_processes()
        for p in scan.get("processes", []):
            if p.get("name", "").lower() == "sp_mock_game_host.exe":
                mock_pids.add(int(p["pid"]))

        if self._ext_attached_pid in mock_pids:
            self.stop_external_bridge()

        with self._lock:
            if self._mock_proc and self._mock_proc.poll() is None:
                try:
                    subprocess.run(
                        [self.injector_path, "eject", str(self._mock_proc.pid)],
                        capture_output=True, text=True, encoding="utf-8", timeout=4
                    )
                except Exception:
                    pass
                self._mock_proc.terminate()
                try:
                    self._mock_proc.wait(timeout=3)
                except Exception:
                    self._mock_proc.kill()
                stopped = True
            self._mock_proc = None

        for mpid in mock_pids:
            try:
                subprocess.run(["taskkill", "/F", "/PID", str(mpid)], capture_output=True, timeout=3)
                stopped = True
            except Exception:
                pass
        return {"ok": True, "stopped": stopped}

    def launch_real_game(self, windowed: bool = True, extra_args: str = "", auto_inject: bool = True) -> Dict[str, Any]:
        exe = self.launcher_client_exe if os.path.exists(self.launcher_client_exe) else self.shipping_exe
        if not os.path.exists(exe):
            return {"ok": False, "error": f"game_executable_not_found: {exe}"}
        args = [exe]
        if windowed:
            args.extend(["-Windowed", "-ResX=1600", "-ResY=900"])
        if extra_args.strip():
            args.extend(extra_args.strip().split())
        env = os.environ.copy()
        env["SP_BRIDGE_PORT"] = str(self.bridge_port)
        proc = subprocess.Popen(args, cwd=os.path.dirname(exe), env=env)
        inject_res = None
        if auto_inject:
            eng = self._wait_for_game_engine_process(12.0)
            if eng:
                inject_res = self.inject_process(str(eng["pid"]), prefer_external=True)
            else:
                inject_res = self.inject_process("auto", prefer_external=True)
            self.set_auto_watch(True)
        return {
            "ok": True,
            "launched_pid": proc.pid,
            "exe": exe,
            "inject_result": inject_res,
            "bridge_online": self.is_bridge_online(),
            "launch_hint": "提示：正式版客户端内置启动器令牌校验，跳过官方启动器直启可能在约 8 秒后自动退出；实机使用建议点【唤起官方启动器】进入游戏，工作台会自动挂载。",
        }

    # ------------------------------------------------------------------
    # Non-Destructive DataServerUrl Config INI Management
    # ------------------------------------------------------------------
    def get_dataserver_ini_status(self) -> Dict[str, Any]:
        game_ini = os.path.join(self.saved_config_dir, "Game.ini")
        bak_ini = game_ini + ".sp_platform.bak"
        mounted = False
        configured_url = ""
        if os.path.exists(game_ini):
            try:
                with open(game_ini, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        s = line.strip()
                        if s.startswith("DataServerUrl="):
                            mounted = True
                            configured_url = s.split("=", 1)[1].strip()
                            break
            except Exception:
                pass
        return {
            "game_ini_path": game_ini,
            "mounted": mounted,
            "configured_url": configured_url,
            "has_backup": os.path.exists(bak_ini),
        }

    def mount_dataserver_ini(self, server_url: str) -> Dict[str, Any]:
        os.makedirs(self.saved_config_dir, exist_ok=True)
        game_ini = os.path.join(self.saved_config_dir, "Game.ini")
        bak_ini = game_ini + ".sp_platform.bak"
        if os.path.exists(game_ini) and not os.path.exists(bak_ini):
            shutil.copy2(game_ini, bak_ini)

        existing = ""
        if os.path.exists(game_ini):
            with open(game_ini, "r", encoding="utf-8", errors="ignore") as f:
                existing = f.read()

        lines = [ln for ln in existing.splitlines() if not ln.strip().startswith("DataServerUrl=")]
        out_lines: List[str] = []
        inserted = False
        for ln in lines:
            out_lines.append(ln)
            if ln.strip().lower() == "[dataserver]":
                out_lines.append(f"DataServerUrl={server_url}")
                inserted = True
        if not inserted:
            if out_lines and out_lines[-1].strip() != "":
                out_lines.append("")
            out_lines.append("[DataServer]")
            out_lines.append(f"DataServerUrl={server_url}")

        with open(game_ini, "w", encoding="utf-8") as f:
            f.write("\n".join(out_lines) + "\n")
        return {"ok": True, **self.get_dataserver_ini_status()}

    def unmount_dataserver_ini(self) -> Dict[str, Any]:
        game_ini = os.path.join(self.saved_config_dir, "Game.ini")
        bak_ini = game_ini + ".sp_platform.bak"
        if os.path.exists(bak_ini):
            shutil.copy2(bak_ini, game_ini)
            os.remove(bak_ini)
        elif os.path.exists(game_ini):
            with open(game_ini, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            cleaned = []
            for ln in content.splitlines():
                if ln.strip().lower() == "[dataserver]" or ln.strip().startswith("DataServerUrl="):
                    continue
                cleaned.append(ln)
            text = "\n".join(cleaned).strip()
            if not text:
                os.remove(game_ini)
            else:
                with open(game_ini, "w", encoding="utf-8") as f:
                    f.write(text + "\n")
        return {"ok": True, **self.get_dataserver_ini_status()}

    # ------------------------------------------------------------------
    # Attributes & Speed Operations
    # ------------------------------------------------------------------
    def get_status(self) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "status"}, timeout=4.0)
        sc = self.scan_processes()
        procs = sc.get("processes", [])
        rec_pid = int(sc.get("recommended_pid", 0) or 0)
        launcher_running = any(p.get("role") == "launcher" for p in procs)
        engine_running = any(p.get("role") == "game_engine" for p in procs)
        ini_state = self.get_dataserver_ini_status()
        staged_mod_cnt = sum(1 for v in self._staged_attrs.values() if v.get("staged_modified"))
        if live and live.get("ok"):
            return {
                "ok": True,
                "mode": "live_bridge",
                "bridge_online": True,
                "auto_watch_enabled": self._auto_watch_enabled,
                "recommended_pid": rec_pid,
                "launcher_running": launcher_running,
                "game_engine_running": engine_running,
                "live": live,
                "processes": procs,
                "dataserver_ini": ini_state,
                "staged_modified_count": staged_mod_cnt,
                "game_root": self.game_root,
                "game_binary_exists": os.path.exists(self.shipping_exe) or os.path.exists(self.launcher_client_exe),
                "official_launcher_exe": self.official_launcher_exe,
                "official_launcher_exists": os.path.exists(self.official_launcher_exe),
            }
        g_mult = next((d["value"] for d in self._staged_drops if d["key"] == "Global_DropRate_Multiplier"), 10000) / 10000.0
        b_leg = next((d["value"] for d in self._staged_drops if d["key"] == "Boss_Legendary_Drop_Prob"), 500) / 100.0
        return {
            "ok": True,
            "mode": "offline_staging",
            "bridge_online": False,
            "auto_watch_enabled": self._auto_watch_enabled,
            "recommended_pid": rec_pid,
            "launcher_running": launcher_running,
            "game_engine_running": engine_running,
            "live": {
                "pid": 0,
                "bridge_type": "offline_staging",
                "discovery_mode": "offline_staging",
                "world_settings_found": False,
                "entity_count": 1,
                "battle_entity_count": 0,
                "global_time_dilation": self._staged_speed["global_time_dilation"],
                "lock_global_time_dilation": self._staged_speed["lock_global"],
                "active_attr_locks": sum(1 for v in self._staged_attrs.values() if v.get("locked")),
                "active_mechanics_locks": 1 if self._staged_lock_mechanics else 0,
                "active_drop_locks": sum(1 for d in self._staged_drops if d.get("locked")),
                "active_skill_locks": sum(1 for s in self._staged_skills if s.get("locked")),
                "active_mem_freezes": 0,
                "combat_tick_count": 0,
                "last_hit_damage": 0.0,
                "last_dps": 0.0,
                "empirical_legendary_pct": round(min(100.0, b_leg * g_mult), 2),
                "active_slot": self._active_offline_slot,
                "slot_a_captured": self._offline_slots["A"] is not None,
                "slot_b_captured": self._offline_slots["B"] is not None,
            },
            "processes": procs,
            "dataserver_ini": ini_state,
            "staged_modified_count": staged_mod_cnt,
            "game_root": self.game_root,
            "game_binary_exists": os.path.exists(self.shipping_exe) or os.path.exists(self.launcher_client_exe),
            "official_launcher_exe": self.official_launcher_exe,
            "official_launcher_exists": os.path.exists(self.official_launcher_exe),
        }

    def list_entities(self) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "list_entities"}, timeout=4.0)
        if live and live.get("ok"):
            return {"ok": True, "mode": "live_bridge", "entities": live.get("entities", [])}
        return {
            "ok": True,
            "mode": "offline_staging",
            "entities": [
                {
                    "id": 0,
                    "name": "离线暂存模板 (连接后同步)",
                    "archetype": "protagonist",
                    "custom_time_dilation": self._staged_speed["custom_time_dilation"],
                    "lock_custom_time_dilation": self._staged_speed["lock_custom"],
                    "max_walk_speed": self._staged_speed["max_walk_speed"],
                    "lock_max_walk_speed": self._staged_speed["lock_walk"],
                    "attribute_count": len(self._staged_attrs),
                    "locked_attribute_count": sum(1 for v in self._staged_attrs.values() if v.get("locked")),
                    "lock_mechanics": self._staged_lock_mechanics,
                    "crit_force_mode": self._staged_mechanics["crit_force_mode"],
                    "skill_cooldown_scale": self._staged_mechanics["skill_cooldown_scale"],
                    "invincible_mode": self._staged_mechanics["invincible_mode"],
                    "super_armor_infinite": self._staged_mechanics["super_armor_infinite"],
                }
            ],
        }

    def get_attributes(self, entity_id: int = 0) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "get_attributes", "entity_id": int(entity_id)}, timeout=1.5)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        return {
            "ok": True,
            "mode": "offline_staging",
            "entity_id": 0,
            "entity_name": "离线暂存模板 (连接后同步)",
            "global_time_dilation": self._staged_speed["global_time_dilation"],
            "lock_global_time_dilation": self._staged_speed["lock_global"],
            "custom_time_dilation": self._staged_speed["custom_time_dilation"],
            "lock_custom_time_dilation": self._staged_speed["lock_custom"],
            "max_walk_speed": self._staged_speed["max_walk_speed"],
            "lock_max_walk_speed": self._staged_speed["lock_walk"],
            "attributes": [self._staged_attrs[k] for k in sorted(self._staged_attrs.keys())],
        }

    def set_attribute(self, req: Dict[str, Any]) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "set_attribute", **req}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live

        aid = int(req.get("attr_id", 0))
        if aid not in self._staged_attrs:
            return {"ok": False, "error": "invalid_attr_id"}
        it = self._staged_attrs[aid]
        op = req.get("op", "direct")
        val = int(req.get("value", 0))
        if "formula" in req and int(req["formula"]) in (0, 1, 2):
            it["formula"] = int(req["formula"])

        def _recalc() -> int:
            tot_add = it["def_add"] + it["pers_add"] + it["temp_add"]
            tot_mul = it["def_multi"] + it["pers_multi"] + it["temp_multi"]
            mf = 1.0 + tot_mul / 10000.0
            if it["formula"] == 0:
                return int(round(it["base"] * mf + tot_add))
            if it["formula"] == 1:
                return int(round((it["base"] + tot_add) * mf))
            return int(round(it["base"] + tot_add))

        if op == "direct":
            it["current"] = val
            it["base"] = val
            it["def_add"] = 0
            it["def_multi"] = 0
            it["pers_add"] = 0
            it["pers_multi"] = 0
            it["temp_add"] = 0
            it["temp_multi"] = 0
        elif op == "base":
            it["base"] = val
            it["init"] = val
            it["current"] = _recalc()
        elif op == "add":
            it["def_add"] = val
            it["current"] = _recalc()
        elif op == "multi":
            it["def_multi"] = val
            it["current"] = _recalc()
        elif op == "full":
            it["base"] = int(req.get("base", it["base"]))
            it["def_add"] = int(req.get("def_add", it["def_add"]))
            it["def_multi"] = int(req.get("def_multi", it["def_multi"]))
            it["temp_add"] = int(req.get("temp_add", it["temp_add"]))
            it["temp_multi"] = int(req.get("temp_multi", it["temp_multi"]))
            it["current"] = _recalc()
        if "locked" in req and int(req["locked"]) in (0, 1):
            it["locked"] = bool(int(req["locked"]))
        it["staged_modified"] = True
        return {"ok": True, "mode": "offline_staging", "attr_id": aid, "current": it["current"], "locked": it["locked"]}

    def batch_set(self, entity_id: int, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "batch_set", "entity_id": int(entity_id), "items": items}, timeout=2.0)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        cnt = 0
        for item in items:
            r = self.set_attribute({"entity_id": entity_id, **item})
            if r.get("ok"):
                cnt += 1
        return {"ok": True, "mode": "offline_staging", "applied_count": cnt}

    def set_speed(self, req: Dict[str, Any]) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "set_speed", **req}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        if "global_time_dilation" in req:
            self._staged_speed["global_time_dilation"] = float(req["global_time_dilation"])
        if "lock_global" in req:
            self._staged_speed["lock_global"] = bool(int(req["lock_global"]))
        if "custom_time_dilation" in req:
            self._staged_speed["custom_time_dilation"] = float(req["custom_time_dilation"])
        if "lock_custom" in req:
            self._staged_speed["lock_custom"] = bool(int(req["lock_custom"]))
        if "max_walk_speed" in req:
            self._staged_speed["max_walk_speed"] = float(req["max_walk_speed"])
            self._staged_mechanics["max_walk_speed"] = float(req["max_walk_speed"])
        if "lock_walk" in req:
            self._staged_speed["lock_walk"] = bool(int(req["lock_walk"]))
        if "move_speed_ratio" in req:
            self.set_attribute({"attr_id": 94, "op": "direct", "value": int(req["move_speed_ratio"])})
        if "attack_speed_ratio" in req:
            self.set_attribute({"attr_id": 164, "op": "direct", "value": int(req["attack_speed_ratio"])})
        return {"ok": True, "mode": "offline_staging", **self._staged_speed}

    # ------------------------------------------------------------------
    # v2.0 Deep Physics & Combat Mechanics
    # ------------------------------------------------------------------
    def get_mechanics(self, entity_id: int = 0) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "get_mechanics", "entity_id": int(entity_id)}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        return {
            "ok": True,
            "mode": "offline_staging",
            "entity_id": 0,
            "entity_name": "离线预编排角色模板",
            "lock_mechanics": self._staged_lock_mechanics,
            "mechanics": copy.deepcopy(self._staged_mechanics),
            "baseline": copy.deepcopy(DEFAULT_MECHANICS),
        }

    def set_mechanics(self, req: Dict[str, Any]) -> Dict[str, Any]:
        payload = dict(req)
        # Normalize convenience aliases from UI (e.g. super_armor -> super_armor_infinite, invincible -> invincible_mode)
        if "super_armor" in payload and "super_armor_infinite" not in payload:
            payload["super_armor_infinite"] = 1 if payload.pop("super_armor") else 0
        if "invincible" in payload and "invincible_mode" not in payload:
            payload["invincible_mode"] = 1 if payload.pop("invincible") else 0
        for bkey in ("super_armor_infinite", "invincible_mode", "lock_mechanics", "reset_mechanics"):
            if bkey in payload and isinstance(payload[bkey], bool):
                payload[bkey] = 1 if payload[bkey] else 0

        live = self.rpc_call({"cmd": "set_mechanics", **payload}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live

        if payload.get("reset_mechanics"):
            self._staged_mechanics = copy.deepcopy(DEFAULT_MECHANICS)
            self._staged_lock_mechanics = False
        else:
            for k in DEFAULT_MECHANICS:
                if k in payload:
                    if isinstance(DEFAULT_MECHANICS[k], bool):
                        self._staged_mechanics[k] = bool(int(payload[k]))
                    elif isinstance(DEFAULT_MECHANICS[k], int):
                        self._staged_mechanics[k] = int(payload[k])
                    else:
                        self._staged_mechanics[k] = float(payload[k])
            if "lock_mechanics" in payload:
                self._staged_lock_mechanics = bool(int(payload["lock_mechanics"]))
        return self.get_mechanics(0)

    # ------------------------------------------------------------------
    # v2.0 Drop-Rate, Multi-Crit & Skill Tables
    # ------------------------------------------------------------------
    def get_tables(self) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "get_tables"}, timeout=1.5)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        return {
            "ok": True,
            "mode": "offline_staging",
            "drop_rates": copy.deepcopy(self._staged_drops),
            "skill_rows": copy.deepcopy(self._staged_skills),
            "drop_telemetry": {
                "roll_count": 0,
                "legendary_drops": 0,
                "epic_drops": 0,
                "rare_drops": 0,
                "boss_pity_count": 0,
                "empirical_legendary_rate": 0.05,
                "empirical_legendary_pct": 5.0,
            },
        }

    def set_drop_param(self, req: Dict[str, Any]) -> Dict[str, Any]:
        payload = dict(req)
        if "locked" in payload and isinstance(payload["locked"], bool):
            payload["locked"] = 1 if payload["locked"] else 0
        live = self.rpc_call({"cmd": "set_drop_param", **payload}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live

        key = payload.get("key")
        did = int(payload.get("id", 0)) if "id" in payload else 0
        for d in self._staged_drops:
            if (key and d["key"] == key) or (did and d["id"] == did):
                if "value" in payload:
                    d["value"] = int(payload["value"])
                if "locked" in payload:
                    d["locked"] = bool(int(payload["locked"]))
                return {"ok": True, "mode": "offline_staging", **d}
        return {"ok": False, "error": "drop_param_not_found"}

    def batch_set_drops(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        norm = []
        for it in items:
            c = dict(it)
            if "locked" in c and isinstance(c["locked"], bool):
                c["locked"] = 1 if c["locked"] else 0
            norm.append(c)
        live = self.rpc_call({"cmd": "batch_set_drops", "items": norm}, timeout=1.5)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        cnt = 0
        for c in norm:
            if self.set_drop_param(c).get("ok"):
                cnt += 1
        return {"ok": True, "mode": "offline_staging", "applied_count": cnt}

    def set_skill_row(self, req: Dict[str, Any]) -> Dict[str, Any]:
        payload = dict(req)
        if "locked" in payload and isinstance(payload["locked"], bool):
            payload["locked"] = 1 if payload["locked"] else 0
        live = self.rpc_call({"cmd": "set_skill_row", **payload}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live

        sid = payload.get("skill_id")
        idx = int(payload.get("index", payload.get("id", 0)) or 0)
        for s in self._staged_skills:
            if (sid and s["skill_id"] == sid) or (idx and s["index"] == idx):
                for fld in ("motion_rate_perm", "stagger_rate_perm", "elem_accum_perm", "cooldown_ms", "energy_cost", "hit_count"):
                    if fld in payload:
                        s[fld] = int(payload[fld])
                if "locked" in payload:
                    s["locked"] = bool(int(payload["locked"]))
                return {"ok": True, "mode": "offline_staging", "skill": copy.deepcopy(s)}
        return {"ok": False, "error": "skill_row_not_found"}

    def reset_tables(self) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "reset_tables"}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        self._staged_drops = copy.deepcopy(DEFAULT_DROP_RATES)
        self._staged_skills = copy.deepcopy(DEFAULT_SKILL_ROWS)
        return {"ok": True, "mode": "offline_staging", "restored_drops": len(self._staged_drops), "restored_skills": len(self._staged_skills)}

    # ------------------------------------------------------------------
    # v2.0 Raw Process Memory Value Scanner & Freezer
    # ------------------------------------------------------------------
    def mem_scan_first(self, req: Dict[str, Any]) -> Dict[str, Any]:
        vtype = str(req.get("type") or req.get("value_type") or "int32")
        payload = {
            "cmd": "mem_scan_first",
            "type": vtype,
            "value": req.get("value", 0),
        }
        if "epsilon" in req:
            payload["epsilon"] = float(req["epsilon"])
        if "align" in req:
            payload["align"] = int(req["align"])
        live = self.rpc_call(payload, timeout=5.0)
        return live or {"ok": False, "error": "bridge_offline_launch_game_or_mock_first"}

    def mem_scan_next(self, req: Dict[str, Any]) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"cmd": "mem_scan_next", "value": req.get("value", 0)}
        if "epsilon" in req:
            payload["epsilon"] = float(req["epsilon"])
        live = self.rpc_call(payload, timeout=4.0)
        return live or {"ok": False, "error": "bridge_offline"}

    def mem_list(self, offset: int = 0, limit: int = 64) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "mem_list", "offset": offset, "limit": limit}, timeout=1.5)
        return live or {"ok": False, "error": "bridge_offline", "candidate_count": 0, "results": [], "frozen_entries": []}

    def mem_write(self, req: Dict[str, Any]) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"cmd": "mem_write"}
        if req.get("clear_all_freezes"):
            payload["clear_all_freezes"] = 1
        else:
            payload["address"] = str(req.get("address", ""))
            payload["type"] = str(req.get("type") or req.get("value_type") or "int32")
            payload["value"] = req.get("value", 0)
            if "freeze" in req or "locked" in req:
                fz = req.get("freeze", req.get("locked", 0))
                payload["freeze"] = 1 if fz else 0
        live = self.rpc_call(payload, timeout=1.5)
        return live or {"ok": False, "error": "bridge_offline"}

    # ------------------------------------------------------------------
    # v2.0 Sub-Millisecond A/B Slot Capture & Switcher
    # ------------------------------------------------------------------
    def capture_full_state_bundle(self, entity_id: int = 0) -> Dict[str, Any]:
        return {
            "attributes_state": self.get_attributes(entity_id),
            "mechanics_state": self.get_mechanics(entity_id),
            "tables_state": self.get_tables(),
            "captured_at": time.time(),
        }

    def slot_capture(self, slot: str, label: str = "", entity_id: int = 0) -> Dict[str, Any]:
        slot_key = "B" if str(slot).upper() == "B" else "A"
        lbl = label or (f"方案 {slot_key}")
        # Always keep a Python-side full bundle for rich A/B comparison reporting!
        self._offline_slots[slot_key] = {
            "label": lbl,
            **self.capture_full_state_bundle(entity_id),
        }
        self._active_offline_slot = slot_key
        live = self.rpc_call({"cmd": "slot_capture", "slot": slot_key, "label": lbl}, timeout=1.5)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        return {
            "ok": True,
            "mode": "offline_staging",
            "slot": slot_key,
            "label": lbl,
            "captured": True,
            "active_slot": slot_key,
            "slot_a_captured": self._offline_slots["A"] is not None,
            "slot_b_captured": self._offline_slots["B"] is not None,
        }

    def slot_activate(self, slot: str, entity_id: int = 0) -> Dict[str, Any]:
        slot_key = "B" if str(slot).upper() == "B" else "A"
        live = self.rpc_call({"cmd": "slot_activate", "slot": slot_key}, timeout=1.5)
        if live and live.get("ok"):
            self._active_offline_slot = slot_key
            live["mode"] = "live_bridge"
            return live

        bundle = self._offline_slots.get(slot_key)
        if not bundle:
            return {"ok": False, "error": f"slot_{slot_key}_not_captured"}
        # Restore offline staging from bundle
        ast = bundle["attributes_state"]
        self.set_speed({
            "global_time_dilation": ast.get("global_time_dilation", 1.0),
            "lock_global": 1 if ast.get("lock_global_time_dilation") else 0,
            "custom_time_dilation": ast.get("custom_time_dilation", 1.0),
            "lock_custom": 1 if ast.get("lock_custom_time_dilation") else 0,
            "max_walk_speed": ast.get("max_walk_speed", 600.0),
            "lock_walk": 1 if ast.get("lock_max_walk_speed") else 0,
        })
        for a in ast.get("attributes", []):
            self._staged_attrs[int(a["id"])] = copy.deepcopy(a)
        self._staged_mechanics = copy.deepcopy(bundle["mechanics_state"].get("mechanics", DEFAULT_MECHANICS))
        self._staged_drops = copy.deepcopy(bundle["tables_state"].get("drop_rates", DEFAULT_DROP_RATES))
        self._staged_skills = copy.deepcopy(bundle["tables_state"].get("skill_rows", DEFAULT_SKILL_ROWS))
        self._active_offline_slot = slot_key
        return {"ok": True, "mode": "offline_staging", "slot": slot_key, "activated": True, "active_slot": slot_key}

    def slot_status(self) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "slot_status"}, timeout=1.0)
        return {
            "ok": True,
            "active_slot": (live or {}).get("active_slot") or self._active_offline_slot,
            "slot_a_captured": bool((live or {}).get("slot_a", {}).get("captured")) or (self._offline_slots["A"] is not None),
            "slot_b_captured": bool((live or {}).get("slot_b", {}).get("captured")) or (self._offline_slots["B"] is not None),
            "slot_a_label": (self._offline_slots["A"] or {}).get("label", "基线方案 A"),
            "slot_b_label": (self._offline_slots["B"] or {}).get("label", "测试方案 B"),
            "live_detail": live,
        }

    def get_captured_slot_bundle(self, slot: str) -> Optional[Dict[str, Any]]:
        return self._offline_slots.get("B" if str(slot).upper() == "B" else "A")

    # ------------------------------------------------------------------
    # Sync Offline Staging -> Live Bridge & Full Reset
    # ------------------------------------------------------------------
    def sync_staged_to_live(self, entity_id: int = 0) -> Dict[str, Any]:
        if not self.is_bridge_online():
            return {"ok": False, "error": "bridge_offline"}
        self.set_speed({
            "entity_id": entity_id,
            "global_time_dilation": self._staged_speed["global_time_dilation"],
            "lock_global": 1 if self._staged_speed["lock_global"] else 0,
            "custom_time_dilation": self._staged_speed["custom_time_dilation"],
            "lock_custom": 1 if self._staged_speed["lock_custom"] else 0,
            "max_walk_speed": self._staged_speed["max_walk_speed"],
            "lock_walk": 1 if self._staged_speed["lock_walk"] else 0,
        })
        self.set_mechanics({
            "entity_id": entity_id,
            **self._staged_mechanics,
            "lock_mechanics": 1 if self._staged_lock_mechanics else 0,
        })
        modified_items = [
            {
                "attr_id": aid,
                "op": "direct",
                "value": it["current"],
                "locked": 1 if it["locked"] else 0,
            }
            for aid, it in self._staged_attrs.items()
            if it.get("staged_modified") or it.get("locked")
        ]
        res = self.batch_set(entity_id, modified_items) if modified_items else {"applied_count": 0}
        drop_mods = [
            {"id": d["id"], "value": d["value"], "locked": 1 if d["locked"] else 0}
            for d in self._staged_drops
            if d["value"] != d["orig_value"] or d["locked"]
        ]
        if drop_mods:
            self.batch_set_drops(drop_mods)
        for s in self._staged_skills:
            if s["motion_rate_perm"] != s["orig_motion_rate_perm"] or s["cooldown_ms"] != s["orig_cooldown_ms"] or s["locked"]:
                self.set_skill_row(s)
        if any(self._staged_runtime_systems.get(k) for k in ("infinite_team_stamina", "free_chain_skill", "infinite_horse_stamina", "infinite_ultimate")):
            self.set_runtime_systems(self._staged_runtime_systems)
        return {"ok": True, "synced_attributes": res.get("applied_count", 0), "synced_drops": len(drop_mods)}

    # ------------------------------------------------------------------
    # v3.0 Shipping Runtime Subsystems & Live UDataTable Hot-Patching
    # ------------------------------------------------------------------
    def get_runtime_systems(self) -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "get_runtime_systems"}, timeout=1.2)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            live["gmdebug_ini_enabled"] = bool(self._staged_runtime_systems.get("gmdebug_ini_enabled", False))
            return live
        return {
            "ok": True,
            "mode": "offline_staging",
            "shipping_rva_active": False,
            "team_resources_found": False,
            "team_stamina": 100.0,
            "pursuit_cooldown": 0.0,
            "horse_stamina_found": False,
            "horse_stamina": 100.0,
            "horse_max_stamina": 100.0,
            "horse_flying_stamina": 100.0,
            "character_containers": 0,
            "ammo_depot_handlers": 0,
            "live_combat_datatables": 0,
            "attack_system_found": False,
            "patched_damage_info_rows": len(self._staged_dt_patches),
            "patched_damage_param_rows": len(self._staged_dt_patches),
            **self._staged_runtime_systems,
        }

    def set_runtime_systems(self, req: Dict[str, Any]) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"cmd": "set_runtime_systems"}
        for bkey in ("infinite_team_stamina", "free_chain_skill", "infinite_horse_stamina", "infinite_ultimate"):
            if bkey in req:
                bval = bool(req[bkey])
                self._staged_runtime_systems[bkey] = bval
                payload[bkey] = 1 if bval else 0
        for act_key in ("fill_ultimate_now", "monster_stun_all", "monster_1hp_all"):
            if req.get(act_key):
                payload[act_key] = 1
        if "gmdebug_ini_enabled" in req:
            gmd = bool(req["gmdebug_ini_enabled"])
            self._staged_runtime_systems["gmdebug_ini_enabled"] = gmd
            self.rpc_call({"cmd": "set_cvar", "name": "SP.Font.DebugHUD", "value": "1" if gmd else "0"}, timeout=0.4)
            self.rpc_call({"cmd": "set_cvar", "name": "SP.CharacterStates.DebugEnable", "value": "1" if gmd else "0"}, timeout=0.4)

        live = self.rpc_call(payload, timeout=1.5)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            live["gmdebug_ini_enabled"] = bool(self._staged_runtime_systems.get("gmdebug_ini_enabled", False))
            return live
        return {
            "ok": True,
            "mode": "offline_staging",
            **self._staged_runtime_systems,
            "ult_filled_entities": 1 if req.get("fill_ultimate_now") else 0,
            "monsters_stunned": 1 if req.get("monster_stun_all") else 0,
            "monsters_set_1hp": 1 if req.get("monster_1hp_all") else 0,
        }

    def list_live_datatables(self, table_name: str = "") -> Dict[str, Any]:
        live = self.rpc_call({"cmd": "list_live_datatables", "table_name": table_name}, timeout=2.0)
        if live and live.get("ok") and live.get("shipping_rva_active"):
            live["mode"] = "live_shipping_ram"
            return live
        return {
            "ok": True,
            "mode": "gamedb_preview",
            "shipping_rva_active": False,
            "tables": (live or {}).get("tables", []),
            "rows": [],
            "staged_patches": copy.deepcopy(self._staged_dt_patches),
        }

    def patch_live_datatable(self, req: Dict[str, Any]) -> Dict[str, Any]:
        if req.get("reset_all"):
            self._staged_dt_patches.clear()
            live_rst = self.rpc_call({"cmd": "reset_tables"}, timeout=1.5)
            return {
                "ok": True,
                "reset_all": True,
                "mode": "live_shipping_ram" if (live_rst and live_rst.get("ok")) else "gamedb_preview",
                "restored_live_datatables": (live_rst or {}).get("restored_live_datatables", 0),
            }

        net_idx = int(req.get("net_index", 0) or 0)
        if net_idx <= 0 and str(req.get("row_name", "")).isdigit():
            net_idx = int(req["row_name"])
        if net_idx > 0:
            cur_p = self._staged_dt_patches.setdefault(net_idx, {})
            for k in ("expect_hit_count", "break_block", "break_force", "body_part_force", "damage_scale_mult", "stun_hit", "stagger_value", "hit_permanent_liquid"):
                if k in req and req[k] is not None:
                    cur_p[k] = req[k]
        elif req.get("damage_scale_mult"):
            self._staged_dt_patches[-1] = {"damage_scale_mult": float(req["damage_scale_mult"])}

        payload: Dict[str, Any] = {"cmd": "patch_live_datatable"}
        for k in ("table_name", "row_name", "net_index", "expect_hit_count", "break_block", "break_force", "body_part_force", "is_charge", "damage_scale_mult", "stun_hit", "stagger_value", "hit_permanent_liquid"):
            if k in req and req[k] is not None:
                payload[k] = req[k]
        live = self.rpc_call(payload, timeout=2.0)
        if live and live.get("ok") and live.get("shipping_rva_active"):
            live["mode"] = "live_shipping_ram"
            return live
        return {
            "ok": True,
            "mode": "gamedb_preview",
            "shipping_rva_active": False,
            "patched_datatable_rows": 1 if net_idx > 0 else len(self._staged_dt_patches),
            "patched_damage_param_rows": 1 if net_idx > 0 else len(self._staged_dt_patches),
            "staged_patch": self._staged_dt_patches.get(net_idx, {}),
        }

    def reset(self, entity_id: int = 0, reset_all: bool = False) -> Dict[str, Any]:
        cmd = "reset_all" if reset_all else "reset_entity"
        if reset_all:
            self._staged_dt_patches.clear()
            for k in self._staged_runtime_systems:
                self._staged_runtime_systems[k] = False
        live = self.rpc_call({"cmd": cmd, "entity_id": int(entity_id)}, timeout=1.5)
        if reset_all:
            self.rpc_call({"cmd": "reset_tables"}, timeout=1.0)
            self.rpc_call({"cmd": "set_mechanics", "entity_id": int(entity_id), "reset_mechanics": 1}, timeout=1.0)
            self.rpc_call({"cmd": "mem_write", "clear_all_freezes": 1}, timeout=1.0)
        if live and live.get("ok"):
            live["mode"] = "live_bridge"
            return live
        self._init_default_staging()
        return {"ok": True, "mode": "offline_staging", "restored_entities": 1}
