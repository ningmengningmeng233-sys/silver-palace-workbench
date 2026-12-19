"""
Silver Palace (SPProject) Numerical Testing & Live Modification Platform v2.0 — HTTP Server
- Serves Clean Studio Web Numerical Workbench UI (/ -> web/index.html)
- Serves Rebuilt UDataToolClient Original Platform Protocol (/check_server_gm/, /execute_gm_command/, etc.)
- Serves Live Numerical Control API v2.0 (/api/v1/*):
  * 309 ESPAttributeType attributes + 4D aggregator + 60Hz lock
  * Speed & Time Dilation + Extended UE5 Movement Physics & Combat Mechanics (0 CD, 0 Cost, Force Crit, Super Armor, Invincible)
  * 16 Drop-Rate / Multi-Crit / Affix Weight Tables + 8 Core Skill Rows + 10,000-trial Monte-Carlo Simulator
  * Sub-millisecond A/B In-Memory Slot Switcher & Multi-Boss Side-by-Side Comparison Engine
  * Built-in Cheat-Engine-style Process Raw Memory Scanner & Freezer
  * 456 SP.* Console Variables, Presets, Snapshots Diff & Audit Trail
Zero third-party Python dependencies required (Python 3.12 stdlib).
"""
from __future__ import annotations
import os
import sys
import json
import time
import socket
import mimetypes
import argparse
import webbrowser
import urllib.request
from urllib.parse import urlparse, parse_qs
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from typing import Dict, Any, List, Optional


def resolve_platform_root() -> str:
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if os.path.isdir(os.path.join(exe_dir, "web")):
            return exe_dir
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass and os.path.isdir(os.path.join(meipass, "web")):
            return meipass
        return exe_dir
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PLATFORM_ROOT = resolve_platform_root()
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from storage import PlatformStorage
from bridge_client import BridgeController
from formula_engine import (
    aggregate_attribute,
    simulate_combat_damage,
    calculate_authentic_character_panel,
    optimize_character_build,
    compute_substat_diagnostics,
)
from ab_and_prob_engine import (
    TARGET_TEMPLATES,
    extract_plan_metrics_from_entity_state,
    compare_ab_plans,
    simulate_drop_and_crit_distribution,
)
from qr_svg import generate_qr_svg
from hotkey_manager import GlobalHotkeyManager
from engine_ini_tweaks import (
    get_engine_ini_status,
    apply_engine_ini_preset,
    unmount_engine_ini_tweaks,
)

WORKBENCH_VERSION = "3.5.0"

DROP_KEY_ALIASES = {
    "Elite_Legendary_Drop_Prob": "EliteMonster_CoreDrop_Prob",
    "NormalMob_Drop_Prob": "NormalMonster_ItemDrop_Prob",
    "OpenWorld_Chest_Legendary_Prob": "Chest_HighTier_Prob",
}

MULTIPLIER_DROP_KEYS = {
    "Global_DropRate_Multiplier",
    "Global_DropCount_Multiplier",
    "MultiCrit_Tier2_Multiplier",
    "MultiCrit_Tier3_Multiplier",
}


class PlatformContext:
    def __init__(
        self,
        platform_root: str = PLATFORM_ROOT,
        game_root: str = "",
        bridge_port: int = 18990,
        db_path: Optional[str] = None,
    ):
        self.platform_root = platform_root
        self.web_dir = os.path.join(platform_root, "web")
        self.schema_path = os.path.join(platform_root, "schema", "sp_game_schema.json")
        self.deep_schema_path = os.path.join(platform_root, "schema", "sp_deep_systems.json")
        self.gamedb_path = os.path.join(platform_root, "schema", "sp_authentic_gamedb.json")
        with open(self.schema_path, "r", encoding="utf-8") as f:
            self.schema: Dict[str, Any] = json.load(f)

        self.gamedb: Dict[str, Any] = {}
        if os.path.isfile(self.gamedb_path):
            try:
                with open(self.gamedb_path, "r", encoding="utf-8") as f:
                    self.gamedb = json.load(f)
            except Exception:
                self.gamedb = {}

        self.char_by_id: Dict[int, Dict[str, Any]] = {}
        self.char_by_fixed_id: Dict[int, Dict[str, Any]] = {}
        self.bgid_row_by_net_idx: Dict[int, Dict[str, Any]] = {}
        for c in self.gamedb.get("characters", []):
            cid = int(c["id"])
            self.char_by_id[cid] = c
            fid = int(c.get("fixed_attr_id", 0) or 0)
            if fid > 0 and (fid not in self.char_by_fixed_id or c.get("is_primary_playable")):
                self.char_by_fixed_id[fid] = c
            for ar in c.get("attack_info_rows", []):
                nidx = int(ar.get("net_index", 0) or 0)
                if nidx > 0:
                    self.bgid_row_by_net_idx[nidx] = ar

        self.monster_by_id: Dict[int, Dict[str, Any]] = {}
        for m in self.gamedb.get("bosses_and_monsters", []):
            for k_id in (m.get("archetype_id"), m.get("inherent_attr_id"), m.get("fight_attr_id")):
                if k_id:
                    self.monster_by_id.setdefault(int(k_id), m)

        self.attr_by_id: Dict[int, Dict[str, Any]] = {}
        self.attr_by_name: Dict[str, Dict[str, Any]] = {}
        for a in self.schema.get("attributes", []):
            self.attr_by_id[int(a["id"])] = a
            self.attr_by_name[a["name"].lower()] = a

        real_db = db_path or os.path.join(platform_root, "data", "sp_platform.db")
        self.storage = PlatformStorage(real_db)
        self.bridge = BridgeController(platform_root=platform_root, game_root=game_root, bridge_port=bridge_port)
        self.bind_host: str = "127.0.0.1"
        self.listen_port: int = 18080
        hk_saved = self.storage.get_setting("hotkeys_config", {}) or {}
        self.hotkeys = GlobalHotkeyManager(
            dispatcher=self.dispatch_hotkey_action,
            initial_enabled=bool(hk_saved.get("enabled", False)),
            initial_bindings=hk_saved.get("bindings"),
        )

    def _active_primary_entity_id(self) -> int:
        try:
            ents = self.bridge.list_entities().get("entities", [])
            if ents:
                primary = next((e for e in ents if e.get("is_local_player")), ents[0])
                return int(primary.get("id", 0) or 0)
        except Exception:
            pass
        return 0

    def dispatch_hotkey_action(self, action: str) -> Dict[str, Any]:
        ent_id = self._active_primary_entity_id()
        if action == "toggle_invincible":
            cur = self.bridge.get_mechanics(ent_id).get("mechanics", {})
            nxt = not bool(cur.get("invincible_mode", False))
            res = self.bridge.set_mechanics({
                "entity_id": ent_id,
                "invincible_mode": nxt,
                "super_armor_infinite": nxt,
                "lock": True,
            })
            msg = f"真无敌与霸体：{'已开启' if nxt else '已关闭'}"
            self.storage.log_audit("hotkey_toggle_invincible", f"entity_{ent_id}", {"enabled": nxt, "result": res})
            return {"ok": bool(res.get("ok", True)), "enabled": nxt, "message": msg}

        if action == "toggle_zero_cd":
            cur = self.bridge.get_mechanics(ent_id).get("mechanics", {})
            is_zero = float(cur.get("skill_cooldown_scale", 1.0)) <= 0.05
            nxt_zero = not is_zero
            res = self.bridge.set_mechanics({
                "entity_id": ent_id,
                "skill_cooldown_scale": 0.0 if nxt_zero else 1.0,
                "skill_cost_scale": 0.0 if nxt_zero else 1.0,
                "lock": True,
            })
            msg = f"技能零冷却 & 零消耗：{'已开启' if nxt_zero else '已恢复原值'}"
            self.storage.log_audit("hotkey_toggle_zero_cd", f"entity_{ent_id}", {"enabled": nxt_zero, "result": res})
            return {"ok": bool(res.get("ok", True)), "enabled": nxt_zero, "message": msg}

        if action == "toggle_bullet_time":
            st = self.bridge.get_status().get("live", {})
            cur_gtd = float(st.get("global_time_dilation", 1.0) or 1.0)
            to_slow = cur_gtd > 0.5
            target_gtd = 0.20 if to_slow else 1.0
            res = self.bridge.set_speed({
                "entity_id": ent_id,
                "global_time_dilation": target_gtd,
                "lock_global": 1 if to_slow else 0,
            })
            msg = "全局流速：已切至 0.20x 子弹时间" if to_slow else "全局流速：已恢复 1.00x 原速"
            self.storage.log_audit("hotkey_toggle_bullet_time", f"entity_{ent_id}", {"gtd": target_gtd, "result": res})
            return {"ok": bool(res.get("ok", True)), "gtd": target_gtd, "message": msg}

        if action == "swap_ab_slot":
            st = self.bridge.slot_status()
            active = str(st.get("active_slot") or "").upper()
            has_a = bool(st.get("slot_a_captured"))
            has_b = bool(st.get("slot_b_captured"))
            if not has_a and not has_b:
                return {"ok": False, "error": "no_ab_slot_captured", "message": "尚未记录 A/B 槽位，请先在工作台记录方案 A 或 B"}
            if active == "A" and has_b:
                nxt_slot = "B"
            elif active == "B" and has_a:
                nxt_slot = "A"
            else:
                nxt_slot = "B" if has_b else "A"
            res = self.bridge.slot_activate(nxt_slot)
            msg = f"A/B 瞬切：已激活方案槽 {nxt_slot}"
            self.storage.log_audit("hotkey_swap_ab_slot", f"Slot_{nxt_slot}", res)
            return {"ok": bool(res.get("ok", True)), "active_slot": nxt_slot, "message": msg}

        if action == "monster_stun_all":
            res = self.bridge.set_runtime_systems({"monster_stun_all": True})
            msg = "已向场内全部怪物下发一键满失衡晕眩"
            self.storage.log_audit("hotkey_monster_stun_all", "runtime_subsystems", res)
            return {"ok": bool(res.get("ok", True)), "message": msg}

        if action == "reset_defaults":
            res = self.bridge.reset_attributes(ent_id, reset_all=True)
            self.bridge.set_speed({"entity_id": ent_id, "global_time_dilation": 1.0, "lock_global": 0, "custom_time_dilation": 1.0, "lock_custom": 0})
            self.bridge.set_mechanics({"entity_id": ent_id, "invincible_mode": False, "super_armor_infinite": False, "skill_cooldown_scale": 1.0, "skill_cost_scale": 1.0, "lock": False})
            msg = "已一键还原全部数值、流速与锁定状态"
            self.storage.log_audit("hotkey_reset_defaults", f"entity_{ent_id}", res)
            return {"ok": True, "message": msg}

        return {"ok": False, "error": f"unknown_hotkey_action: {action}", "message": f"未知快捷键动作: {action}"}

    def enrich_entities_response(self, raw_res: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(raw_res, dict) or not isinstance(raw_res.get("entities"), list):
            return raw_res
        for ent in raw_res["entities"]:
            cid = int(ent.get("character_id", 0) or 0)
            inh_id = int(ent.get("inherent_attr_id", 0) or 0)
            fgt_id = int(ent.get("fight_attr_id", 0) or 0)

            ch = self.char_by_id.get(cid) or (self.char_by_fixed_id.get(inh_id) if inh_id > 0 else None)
            mon = None if ch else (self.monster_by_id.get(inh_id) or self.monster_by_id.get(fgt_id))
            if ch:
                ent["resolved_kind"] = "character"
                ent["resolved_id"] = int(ch["id"])
                ent["resolved_zh_name"] = ch.get("zh_name", "")
                ent["resolved_en_name"] = ch.get("en_name", "")
                ent["resolved_element"] = ch.get("element_zh", "")
                ent["resolved_role"] = ch.get("role_zh", "")
                prefix = "★ 当前主控角色" if ent.get("is_local_player") else "编队角色"
                ent["name"] = f"{prefix} · {ch.get('zh_name')} {ch.get('en_name')} (#{ch['id']} · {ch.get('element_zh')})"
            elif mon:
                ent["resolved_kind"] = "boss" if mon.get("is_boss") else "monster"
                ent["resolved_id"] = int(mon["archetype_id"])
                ent["resolved_zh_name"] = mon.get("zh_name", "")
                ent["resolved_en_name"] = mon.get("en_name", "")
                tier_lbl = "Boss" if mon.get("is_boss") else mon.get("tier", "Monster")
                ent["name"] = f"{mon.get('zh_name')} ({tier_lbl} #{mon['archetype_id']})"
        return raw_res

    def get_map_standing_points_for_name(self, map_name: str) -> List[str]:
        idx = self.gamedb.get("map_standing_index", {})
        key = (map_name or "SP_OW_Main").strip().rstrip("/").split("/")[-1]
        if key in idx and idx[key].get("standing_points"):
            return list(idx[key]["standing_points"][:12])
        for k, v in idx.items():
            if key.lower() in k.lower() and v.get("standing_points"):
                return list(v["standing_points"][:12])
        return [
            "-43080.000000,39860.000000,827.000000",
            "-15420.000000,24180.000000,1350.000000",
            "8650.000000,-12300.000000,920.000000",
        ]

    def get_live_datatables_merged(self, character_id: int = 1001, table_name: str = "") -> Dict[str, Any]:
        chars = self.gamedb.get("characters", [])
        ch = self.char_by_id.get(int(character_id)) or next((c for c in chars if c.get("attack_info_rows")), None)
        db_rows = list((ch or {}).get("attack_info_rows", []))
        target_dt = table_name or (db_rows[0]["dt_name"] if db_rows else "")

        live_res = self.bridge.list_live_datatables(target_dt)
        staged_patches: Dict[int, Dict[str, Any]] = live_res.get("staged_patches", {})
        global_mult = float(staged_patches.get(-1, {}).get("damage_scale_mult", 1.0) or 1.0)

        if live_res.get("shipping_rva_active") and live_res.get("rows"):
            out_rows = []
            for lr in live_res["rows"]:
                nidx = int(lr.get("net_index", 0) or 0)
                meta = self.bgid_row_by_net_idx.get(nidx, {})
                out_rows.append({
                    **lr,
                    "short_tag": meta.get("short_tag") or f"NetIndex_{lr.get('row_name')}",
                    "strike_type": meta.get("strike_type", ""),
                    "attack_type": meta.get("attack_type", ""),
                    "patched": nidx in staged_patches or (-1 in staged_patches),
                })
            return {
                "ok": True,
                "mode": "live_shipping_ram",
                "shipping_rva_active": True,
                "character_id": int((ch or {}).get("id", character_id)),
                "table_name": target_dt,
                "live_tables": live_res.get("tables", []),
                "rows": out_rows,
            }

        out_preview = []
        for ar in db_rows:
            nidx = int(ar.get("net_index", 0) or 0)
            p = staged_patches.get(nidx, {})
            row_mult = float(p.get("damage_scale_mult", global_mult) or 1.0)
            out_preview.append({
                "row_name": ar["row_name"],
                "net_index": nidx,
                "short_tag": ar.get("short_tag", ar["row_name"]),
                "dt_name": ar.get("dt_name", target_dt),
                "is_charge": bool(ar.get("is_charge", False)),
                "expect_hit_count": int(p.get("expect_hit_count", ar.get("expect_hit_count", 1))),
                "attack_type": ar.get("attack_type", ""),
                "strike_type": ar.get("strike_type", ""),
                "break_block": int(p.get("break_block", ar.get("break_block", 0))),
                "break_force": float(p.get("break_force", ar.get("break_force", 0.0))),
                "body_part_force": int(p.get("body_part_force", ar.get("body_part_force", 0))),
                "lv1_damage_scale": round(1.0 * row_mult, 4),
                "stun_hit": float(p.get("stun_hit", ar.get("break_force", 0.0))),
                "stagger_value": float(p.get("stagger_value", ar.get("break_force", 0.0))),
                "hit_permanent_liquid": float(p.get("hit_permanent_liquid", 5.0)),
                "patched": bool(p) or (abs(global_mult - 1.0) > 1e-4),
            })
        return {
            "ok": True,
            "mode": "gamedb_preview",
            "shipping_rva_active": False,
            "character_id": int((ch or {}).get("id", character_id)),
            "table_name": target_dt,
            "live_tables": live_res.get("tables", []),
            "rows": out_preview,
        }

    def is_real_fixed_10k_game(self) -> bool:
        st = self.bridge.get_status()
        if not st.get("bridge_online"):
            return False
        exe_path = str(st.get("live", {}).get("exe_path", "")).lower()
        if exe_path and "mock" not in exe_path:
            return True
        return False

    def scale_flat_for_active_target(self, attr_id: int, human_val: float) -> int:
        meta = self.attr_by_id.get(int(attr_id), {})
        if meta.get("value_kind") == "permyriad_rate" or int(attr_id) in (3, 4, 46, 47, 48, 269):
            return int(round(human_val))
        if self.is_real_fixed_10k_game() and abs(human_val) < 100000000:
            return int(round(human_val * 10000.0))
        return int(round(human_val))

    def load_deep_schema(self) -> Dict[str, Any]:
        if os.path.exists(self.deep_schema_path):
            try:
                with open(self.deep_schema_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def format_tables_for_ui(self, raw_tables: Dict[str, Any]) -> Dict[str, Any]:
        out_drops = []
        for r in raw_tables.get("drop_rates", []):
            k = r["key"]
            is_perm = bool(r.get("permyriad", False))
            raw_v = int(r.get("value", 0))
            orig_v = int(r.get("orig_value", raw_v))
            if k in MULTIPLIER_DROP_KEYS:
                unit = "x"
                ui_val = round(raw_v / 10000.0, 4)
                def_val = round(orig_v / 10000.0, 4)
            elif is_perm:
                unit = "%"
                ui_val = round(raw_v / 100.0, 3)
                def_val = round(orig_v / 100.0, 3)
            else:
                unit = "次" if "Count" in k else "权重"
                ui_val = raw_v
                def_val = orig_v
            out_drops.append({
                **r,
                "cn_name": r.get("label", k),
                "unit": unit,
                "value": ui_val,
                "default_value": def_val,
                "raw_permyriad": raw_v,
                "orig_raw_permyriad": orig_v,
            })

        out_skills = []
        for s in raw_tables.get("skill_rows", []):
            mp = int(s.get("motion_rate_perm", 10000))
            sp = int(s.get("stagger_rate_perm", 10000))
            ep = int(s.get("elem_accum_perm", 10000))
            out_skills.append({
                **s,
                "key": s.get("skill_id"),
                "cn_name": s.get("label", s.get("skill_id")),
                "motion_pct": round(mp / 100.0, 2),
                "stagger_pct": round(sp / 100.0, 2),
                "anomaly_pct": round(ep / 100.0, 2),
            })

        return {
            "ok": True,
            "mode": raw_tables.get("mode", "live_bridge"),
            "drop_rates": out_drops,
            "raw_drop_rates": raw_tables.get("drop_rates", []),
            "skill_rows": out_skills,
            "raw_skill_rows": raw_tables.get("skill_rows", []),
            "drop_telemetry": raw_tables.get("drop_telemetry", {}),
        }

    def convert_drop_ui_to_raw(self, key: str, body: Dict[str, Any]) -> tuple[str, int]:
        canon_key = DROP_KEY_ALIASES.get(key, key)
        if "raw_permyriad" in body:
            return canon_key, int(round(float(body["raw_permyriad"])))
        val = float(body.get("value", 0))
        if canon_key in MULTIPLIER_DROP_KEYS:
            return canon_key, int(round(val * 10000.0))
        if canon_key.endswith("_Prob"):
            return canon_key, int(round(val * 100.0))
        return canon_key, int(round(val))

    def execute_gm_instruction(self, command: str, source: str = "web_ui", server_name: str = "local_qa", user: str = "tester") -> Dict[str, Any]:
        cmd_str = (command or "").strip()
        if not cmd_str:
            return {"ok": False, "Type": "ExecuteGMCommand", "Success": False, "Message": "empty_command", "error": "empty_command"}

        bridge_res = self.bridge.rpc_call({"cmd": "exec_gm", "command": cmd_str}, timeout=0.8)
        effect: Dict[str, Any] = {"forwarded_to_bridge": bool(bridge_res and bridge_res.get("ok"))}

        parts = cmd_str.split()
        verb = parts[0].lower()
        flag_on = (len(parts) < 2) or (parts[1].lower() not in ("0", "off", "false"))
        if verb in ("setattr", "set_attr", "attr") and len(parts) >= 3:
            key = parts[1]
            val_raw = float(parts[2])
            lock_flag = 1 if (len(parts) >= 4 and parts[3].lower() in ("1", "lock", "true")) else (1 if self.is_real_fixed_10k_game() else -1)
            meta = self.attr_by_id.get(int(key)) if key.isdigit() else self.attr_by_name.get(key.lower())
            if meta:
                scaled_v = self.scale_flat_for_active_target(int(meta["id"]), val_raw)
                r = self.bridge.set_attribute({
                    "entity_id": 0,
                    "attr_id": meta["id"],
                    "op": "direct",
                    "value": scaled_v,
                    **({"locked": lock_flag} if lock_flag != -1 else {}),
                })
                effect["attribute_applied"] = r
        elif verb in ("setspeed", "timedilation", "slomo") and len(parts) >= 2:
            spd = float(parts[1])
            spd_req: Dict[str, Any] = {"global_time_dilation": spd}
            if self.is_real_fixed_10k_game():
                spd_req["lock_global"] = 1 if abs(spd - 1.0) > 0.001 else 0
            effect["speed_applied"] = self.bridge.set_speed(spd_req)
        elif verb == "walkspeed" and len(parts) >= 2:
            ws = float(parts[1])
            effect["walkspeed_applied"] = self.bridge.set_speed({"entity_id": 0, "max_walk_speed": ws, "lock_walk": 1})
        elif verb in ("setdrop", "droprate") and len(parts) >= 3:
            ck, rv = self.convert_drop_ui_to_raw(parts[1], {"value": float(parts[2])})
            effect["drop_applied"] = self.bridge.set_drop_param({"key": ck, "value": rv, "locked": 1})
        elif verb == "cvar" and len(parts) >= 3:
            cvar_res = self.bridge.rpc_call({"cmd": "set_cvar", "name": parts[1], "value": parts[2]}, timeout=0.8)
            effect["cvar_applied"] = cvar_res or {"staged": True, "name": parts[1], "value": parts[2]}
        elif verb in ("god", "player.invincible"):
            effect["mechanics_applied"] = self.bridge.set_mechanics({"entity_id": 0, "invincible_mode": 1 if flag_on else 0, "lock_mechanics": 1 if flag_on else 0})
        elif verb in ("superarmor", "player.superarmor"):
            effect["mechanics_applied"] = self.bridge.set_mechanics({"entity_id": 0, "super_armor_infinite": 1 if flag_on else 0, "lock_mechanics": 1 if flag_on else 0})
        elif verb in ("nocd", "player.infiniteweaponenergy"):
            scale_v = 0.0 if flag_on else 1.0
            effect["mechanics_applied"] = self.bridge.set_mechanics({"entity_id": 0, "skill_cooldown_scale": scale_v, "skill_cost_scale": scale_v, "lock_mechanics": 1 if flag_on else 0})
        elif verb in ("stamina_inf", "player.infinitestamina"):
            effect["runtime_applied"] = self.bridge.set_runtime_systems({"infinite_team_stamina": flag_on})
        elif verb in ("freechain", "player.infinitereactorenergy"):
            effect["runtime_applied"] = self.bridge.set_runtime_systems({"free_chain_skill": flag_on})
        elif verb == "horse_inf":
            effect["runtime_applied"] = self.bridge.set_runtime_systems({"infinite_horse_stamina": flag_on})
        elif verb in ("ult_full", "player.unlimitedultimate"):
            effect["runtime_applied"] = self.bridge.set_runtime_systems({"fill_ultimate_now": True, "infinite_ultimate": flag_on})
        elif verb == "monster_stun_max":
            effect["runtime_applied"] = self.bridge.set_runtime_systems({"monster_stun_all": True})
        elif verb == "monster_1hp":
            effect["runtime_applied"] = self.bridge.set_runtime_systems({"monster_1hp_all": True})

        resp_obj = {
            "ok": True,
            "code": 0,
            "status": "ok",
            "Type": "ExecuteGMCommand",
            "Success": True,
            "Message": f"Executed: {cmd_str}",
            "command": cmd_str,
            "server_name": server_name,
            "user": user,
            "effect": effect,
            "timestamp": time.time(),
        }
        log_id = self.storage.log_gm(source, server_name, user, cmd_str, "ok", resp_obj)
        resp_obj["log_id"] = log_id
        return resp_obj


def make_handler_class(ctx: PlatformContext):
    class PlatformHTTPHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args) -> None:
            pass

        def _send_json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            if not raw.strip():
                return {}
            try:
                obj = json.loads(raw)
                return obj if isinstance(obj, dict) else {}
            except Exception:
                qs = parse_qs(raw)
                return {k: v[0] if len(v) == 1 else v for k, v in qs.items()}

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Content-Length", "0")
            self.end_headers()

        # --------------------------------------------------------------
        # GET Routes
        # --------------------------------------------------------------
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            # 1. Rebuilt Original UDataToolClient & UVoxelToolClient GET Endpoints (100% UE5 UScriptStruct Parity)
            if path.rstrip("/") == "/check_server_gm":
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "gm_enabled": True,
                    "Type": "CheckServerGM",
                    "Success": True,
                    "Message": "SilverPalace DataTool Server Active",
                    "Detail": "SilverPalace DataTool Server Active",
                })
            if path.rstrip("/") == "/get_priority_server_name_by_package_version":
                pkg_ver = qs.get("package_version", ["1.0.1.0"])[0]
                pkg_env = qs.get("package_env", ["Release"])[0]
                sname = f"sp_qa_{pkg_env.lower()}_server"
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "Type": "GetPriorityServerNameByPackageVersion",
                    "Success": True,
                    "Message": "ok",
                    "ServerName": sname,
                    "server_name": sname,
                    "package_version": pkg_ver,
                    "package_env": pkg_env,
                })
            if path.rstrip("/") in ("/api/public/get_sp_map_standing_points", "/get_sp_map_standing_points"):
                map_name = qs.get("map_name", ["SP_OW_Main"])[0]
                pts = ctx.get_map_standing_points_for_name(map_name)
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "Type": "GetSPMapStandingPoints",
                    "Success": True,
                    "Message": "ok",
                    "map_name": map_name,
                    "StandingPoints": pts,
                    "points": pts,
                })
            if path.rstrip("/") == "/get_npc_data":
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "Type": "FindNpc",
                    "Success": True,
                    "Message": "ok",
                    "npc_data": [
                        {"npc_id": 1001, "npc_name": "雾宁 (Munin)", "npc_position": "-43080.0,39860.0,827.0", "not_move": False},
                        {"npc_id": 1501, "npc_name": "厄什栗 (Ashley)", "npc_position": "-15420.0,24180.0,1350.0", "not_move": False},
                        {"npc_id": 9001, "npc_name": "「灰姑娘」周本入口", "npc_position": "8650.0,-12300.0,920.0", "not_move": False},
                    ],
                })

            # 2. Platform Control API v3.0 GET Endpoints
            if path == "/api/v1/schema":
                deep = ctx.load_deep_schema()
                return self._send_json({"ok": True, "schema": {**ctx.schema, "deep_systems": deep}})

            if path == "/api/v1/deep_schema":
                return self._send_json({"ok": True, "deep_systems": ctx.load_deep_schema()})

            if path == "/api/v1/gamedb":
                return self._send_json({"ok": True, "gamedb": ctx.gamedb})

            if path == "/api/v1/runtime_systems":
                return self._send_json(ctx.bridge.get_runtime_systems())

            if path == "/api/v1/live_datatables":
                cid = int(qs.get("character_id", ["1001"])[0] or "1001")
                tname = str(qs.get("table_name", [""])[0] or "")
                return self._send_json(ctx.get_live_datatables_merged(character_id=cid, table_name=tname))

            if path == "/api/v1/status":
                st = ctx.bridge.get_status()
                live = st.get("live", {})
                if live.get("active_slot"):
                    st["active_ab_slot"] = live["active_slot"]
                hk_st = ctx.hotkeys.get_status()
                st["workbench_version"] = WORKBENCH_VERSION
                st["hotkeys_enabled"] = hk_st["enabled"]
                st["hotkeys_registered"] = hk_st["registered_count"]
                st["hotkey_last_event"] = hk_st["last_event"]
                st["bind_host"] = ctx.bind_host
                st["listen_port"] = ctx.listen_port
                st["is_lan_bound"] = (ctx.bind_host == "0.0.0.0")
                return self._send_json(st)

            if path == "/api/v1/network/qr":
                lan_ip = _get_lan_ip()
                port = int(ctx.listen_port or 18080)
                is_lan = (ctx.bind_host == "0.0.0.0")
                local_url = f"http://127.0.0.1:{port}"
                lan_url = f"http://{lan_ip}:{port}"
                remote_url = f"http://{lan_ip}:{port}/remote"
                return self._send_json({
                    "ok": True,
                    "lan_ip": lan_ip,
                    "port": port,
                    "bind_host": ctx.bind_host,
                    "is_lan_bound": is_lan,
                    "local_url": local_url,
                    "lan_url": lan_url,
                    "remote_url": remote_url,
                    "remote_qr_svg": generate_qr_svg(remote_url, size_px=220),
                    "lan_qr_svg": generate_qr_svg(lan_url, size_px=220),
                })

            if path == "/api/v1/hotkeys":
                return self._send_json(ctx.hotkeys.get_status())

            if path == "/api/v1/mem/watchlist":
                return self._send_json({"ok": True, "items": ctx.storage.list_mem_watchlist()})

            if path == "/api/v1/engine_ini/status":
                return self._send_json(get_engine_ini_status(ctx.bridge.saved_config_dir))

            if path == "/api/v1/entities":
                return self._send_json(ctx.enrich_entities_response(ctx.bridge.list_entities()))

            if path == "/api/v1/attributes":
                ent_id = int(qs.get("entity_id", ["0"])[0] or "0")
                return self._send_json(ctx.bridge.get_attributes(ent_id))

            if path == "/api/v1/mechanics":
                ent_id = int(qs.get("entity_id", ["0"])[0] or "0")
                res = ctx.bridge.get_mechanics(ent_id)
                m = res.get("mechanics", {})
                m["super_armor"] = bool(m.get("super_armor_infinite", False))
                m["god_mode"] = bool(m.get("invincible_mode", False))
                return self._send_json(res)

            if path == "/api/v1/tables":
                raw_t = ctx.bridge.get_tables()
                return self._send_json(ctx.format_tables_for_ui(raw_t))

            if path == "/api/v1/ab/status":
                return self._send_json(ctx.bridge.slot_status())

            if path == "/api/v1/mem/list":
                offset = int(qs.get("offset", ["0"])[0] or "0")
                limit = int(qs.get("limit", ["64"])[0] or "64")
                res = ctx.bridge.mem_list(offset=offset, limit=limit)
                res["total_candidates"] = res.get("candidate_count", 0)
                res["value_type"] = res.get("type", "int32")
                res["candidates"] = res.get("results", [])
                return self._send_json(res)

            if path == "/api/v1/presets":
                return self._send_json({"ok": True, "presets": ctx.storage.list_presets()})

            if path == "/api/v1/snapshots":
                if "id" in qs:
                    snap = ctx.storage.get_snapshot(int(qs["id"][0]))
                    return self._send_json({"ok": bool(snap), "snapshot": snap}, 200 if snap else 404)
                return self._send_json({"ok": True, "snapshots": ctx.storage.list_snapshots()})

            if path == "/api/v1/snapshots/diff":
                snap_id = int(qs.get("snapshot_id", ["0"])[0])
                ent_id = int(qs.get("entity_id", ["0"])[0])
                snap = ctx.storage.get_snapshot(snap_id)
                if not snap:
                    return self._send_json({"ok": False, "error": "snapshot_not_found"}, 404)
                cur = ctx.bridge.get_attributes(ent_id)
                snap_map = {int(a["id"]): a for a in snap["state"].get("attributes", [])}
                diffs = []
                for a in cur.get("attributes", []):
                    aid = int(a["id"])
                    old = snap_map.get(aid)
                    if old and int(old.get("current", 0)) != int(a.get("current", 0)):
                        meta = ctx.attr_by_id.get(aid, {})
                        diffs.append({
                            "attr_id": aid,
                            "name": meta.get("name", f"Attr_{aid}"),
                            "cn_name": meta.get("cn_name", ""),
                            "permyriad": bool(a.get("permyriad")),
                            "snapshot_value": old.get("current"),
                            "current_value": a.get("current"),
                            "delta": int(a.get("current", 0)) - int(old.get("current", 0)),
                        })
                return self._send_json({"ok": True, "snapshot_name": snap["name"], "diff_count": len(diffs), "diffs": diffs})

            if path == "/api/v1/gm/history":
                return self._send_json({"ok": True, "logs": ctx.storage.list_gm_logs(100)})

            if path == "/api/v1/audit":
                return self._send_json({"ok": True, "logs": ctx.storage.list_audit_logs(100)})

            # 3. Static Web UI Files (including mobile touch remote /remote)
            if path in ("/", "/index.html"):
                rel = "index.html"
            elif path in ("/remote", "/remote/", "/remote.html"):
                rel = "remote.html"
            else:
                rel = path.lstrip("/")
            full_path = os.path.normpath(os.path.join(ctx.web_dir, rel))
            if not full_path.startswith(os.path.normpath(ctx.web_dir)) or not os.path.isfile(full_path):
                return self._send_json({"ok": False, "error": "not_found", "path": path}, 404)

            ctype, _ = mimetypes.guess_type(full_path)
            if full_path.endswith(".js"):
                ctype = "application/javascript; charset=utf-8"
            elif full_path.endswith(".css"):
                ctype = "text/css; charset=utf-8"
            elif full_path.endswith(".html"):
                ctype = "text/html; charset=utf-8"
            with open(full_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(content)

        # --------------------------------------------------------------
        # POST Routes
        # --------------------------------------------------------------
        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            body = self._read_json_body()

            # 1. Rebuilt Original UDataToolClient & UVoxelToolClient POST Endpoints
            if path.rstrip("/") == "/check_server_gm":
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "gm_enabled": True,
                    "Type": "CheckServerGM",
                    "Success": True,
                    "Message": "SilverPalace DataTool Server Active",
                    "Detail": "SilverPalace DataTool Server Active",
                })

            if path.rstrip("/") == "/execute_gm_command":
                server_name = str(body.get("server_name") or body.get("ServerName") or "local_qa")
                user = str(body.get("user") or body.get("User") or "datatool_client")
                gm_cmd = str(body.get("gm_command") or body.get("GMCommand") or "")
                res = ctx.execute_gm_instruction(gm_cmd, source="UDataToolClient", server_name=server_name, user=user)
                return self._send_json(res)

            if path.rstrip("/") == "/create_account_and_execute_gm_command":
                server_name = str(body.get("server_name") or body.get("ServerName") or "local_qa")
                account = str(body.get("account") or body.get("Account") or f"qa_{int(time.time())}")
                cmd_list = body.get("command_list") or body.get("CommandList") or []
                if isinstance(cmd_list, str):
                    cmd_list = [c.strip() for c in cmd_list.split(";") if c.strip()]
                results = []
                for c in cmd_list:
                    results.append(ctx.execute_gm_instruction(str(c), source="UDataToolClient_CreateAccount", server_name=server_name, user=account))
                return self._send_json({
                    "code": 0,
                    "status": "ok",
                    "ok": True,
                    "Type": "CreateAccountAndExecuteGMCommand",
                    "Success": True,
                    "Message": f"Executed {len(results)} commands",
                    "server_name": server_name,
                    "account": account,
                    "executed_count": len(results),
                    "results": results,
                })

            if path.rstrip("/") == "/get_priority_server_name_by_package_version":
                pkg_ver = str(body.get("package_version") or body.get("PackageVersion") or "1.0.1.0")
                pkg_env = str(body.get("package_env") or body.get("PackageEnv") or "Release")
                sname = f"sp_qa_{pkg_env.lower()}_server"
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "Type": "GetPriorityServerNameByPackageVersion",
                    "Success": True,
                    "Message": "ok",
                    "ServerName": sname,
                    "server_name": sname,
                    "package_version": pkg_ver,
                    "package_env": pkg_env,
                })

            if path.rstrip("/") in ("/api/public/get_sp_map_standing_points", "/get_sp_map_standing_points"):
                map_name = str(body.get("map_name") or body.get("MapName") or "SP_OW_Main")
                pts = ctx.get_map_standing_points_for_name(map_name)
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "Type": "GetSPMapStandingPoints",
                    "Success": True,
                    "Message": "ok",
                    "map_name": map_name,
                    "StandingPoints": pts,
                    "points": pts,
                })

            if path.rstrip("/") == "/d/path_finding":
                start_pt = str(body.get("start") or "-43080.0,39860.0,827.0")
                end_pt = str(body.get("end") or "-15420.0,24180.0,1350.0")
                return self._send_json({
                    "code": 0, "status": "ok", "ok": True,
                    "Type": "FindPath",
                    "Success": True,
                    "Message": "ok",
                    "path_points": [start_pt, end_pt],
                })

            # 2. Process & Bridge Control Endpoints
            if path == "/api/v1/process/scan":
                return self._send_json(ctx.bridge.scan_processes())

            if path == "/api/v1/process/attach":
                target = str(body.get("target") or "auto")
                prefer_ext = bool(body.get("prefer_external", False))
                auto_sync = bool(body.get("auto_sync_staged", True))
                res = ctx.bridge.inject_process(target, prefer_external=prefer_ext, auto_sync_staged=auto_sync)
                ctx.storage.log_audit("process_attach", target, res)
                return self._send_json(res)

            if path == "/api/v1/process/detach":
                target = str(body.get("target") or "auto")
                res = ctx.bridge.eject_process(target)
                ctx.storage.log_audit("process_detach", target, res)
                return self._send_json(res)

            if path == "/api/v1/process/auto_watch":
                enabled = bool(body.get("enabled", True))
                res = ctx.bridge.set_auto_watch(enabled)
                ctx.storage.log_audit("set_auto_watch", str(enabled), res)
                return self._send_json(res)

            if path == "/api/v1/process/launch_launcher":
                res = ctx.bridge.launch_official_launcher(enable_auto_watch=bool(body.get("enable_auto_watch", True)))
                ctx.storage.log_audit("launch_official_launcher", "Launcher.exe", res)
                return self._send_json(res)

            if path == "/api/v1/process/rescan":
                res = ctx.bridge.rpc_call({"cmd": "rescan"}, timeout=8.0) or {"ok": False, "error": "bridge_offline"}
                return self._send_json(res)

            if path == "/api/v1/process/launch_mock":
                pure_scan = bool(body.get("pure_heap_scan", False))
                res = ctx.bridge.launch_mock_host(pure_heap_scan=pure_scan, auto_inject=True)
                ctx.storage.log_audit("launch_mock_host", "sp_mock_game_host.exe", res)
                return self._send_json(res)

            if path == "/api/v1/process/stop_mock":
                res = ctx.bridge.stop_mock_host()
                ctx.storage.log_audit("stop_mock_host", "sp_mock_game_host.exe", res)
                return self._send_json(res)

            if path == "/api/v1/process/launch_game":
                res = ctx.bridge.launch_real_game(
                    windowed=bool(body.get("windowed", True)),
                    extra_args=str(body.get("extra_args", "")),
                    auto_inject=bool(body.get("auto_inject", True)),
                )
                ctx.storage.log_audit("launch_real_game", "SilverPalaceClient", res)
                return self._send_json(res)

            if path == "/api/v1/process/sync_staged":
                ent_id = int(body.get("entity_id", 0))
                res = ctx.bridge.sync_staged_to_live(ent_id)
                ctx.storage.log_audit("sync_staged", f"entity_{ent_id}", res)
                return self._send_json(res)

            # 3. DataServer INI Non-Destructive Mount/Unmount
            if path == "/api/v1/dataserver/mount_ini":
                host_hdr = self.headers.get("Host", "127.0.0.1:18080")
                url = str(body.get("server_url") or f"http://{host_hdr}")
                res = ctx.bridge.mount_dataserver_ini(url)
                ctx.storage.log_audit("mount_dataserver_ini", url, res)
                return self._send_json(res)

            if path == "/api/v1/dataserver/unmount_ini":
                res = ctx.bridge.unmount_dataserver_ini()
                ctx.storage.log_audit("unmount_dataserver_ini", "Game.ini", res)
                return self._send_json(res)

            if path == "/api/v1/config/game_root":
                auto_det = bool(body.get("auto_detect", False))
                raw_root = "" if auto_det else str(body.get("game_root", "")).strip()
                res = ctx.bridge.set_game_root(raw_root, persist=True)
                ctx.storage.log_audit("set_game_root", res.get("game_root", ""), res)
                return self._send_json(res)

            # 4. Attributes, Speed & Mechanics Modification
            if path == "/api/v1/attributes/set":
                res = ctx.bridge.set_attribute(body)
                aid = int(body.get("attr_id", 0))
                meta = ctx.attr_by_id.get(aid, {})
                ctx.storage.log_audit("set_attribute", meta.get("name", f"Attr_{aid}"), {"request": body, "result": res})
                return self._send_json(res)

            if path == "/api/v1/attributes/batch":
                ent_id = int(body.get("entity_id", 0))
                items = body.get("items", [])
                res = ctx.bridge.batch_set(ent_id, items)
                ctx.storage.log_audit("batch_set_attributes", f"entity_{ent_id}", {"count": len(items), "result": res})
                return self._send_json(res)

            if path == "/api/v1/attributes/category_scale":
                ent_id = int(body.get("entity_id", 0))
                category = str(body.get("category", "damage"))
                mode = str(body.get("scale_mode", "multiply"))
                factor = float(body.get("factor", 2.0))
                lock_flag = 1 if body.get("locked", False) else -1

                cur_state = ctx.bridge.get_attributes(ent_id)
                cur_map = {int(a["id"]): a for a in cur_state.get("attributes", [])}
                batch_items = []
                for aid, meta in ctx.attr_by_id.items():
                    if aid in (0, 308):
                        continue
                    if category != "all" and meta.get("category") != category:
                        continue
                    cur_item = cur_map.get(aid)
                    if not cur_item:
                        continue
                    cur_v = int(cur_item.get("current", 0))
                    if mode == "multiply":
                        base_v = cur_v if cur_v != 0 else (10000 if cur_item.get("permyriad") else 100)
                        new_v = int(round(base_v * factor))
                    elif mode == "add_permyriad":
                        new_v = cur_v + int(round(factor))
                    else:
                        new_v = int(round(factor))
                    item_req = {"attr_id": aid, "op": "direct", "value": new_v}
                    if lock_flag != -1:
                        item_req["locked"] = lock_flag
                    batch_items.append(item_req)

                res = ctx.bridge.batch_set(ent_id, batch_items)
                ctx.storage.log_audit("category_scale", category, {"mode": mode, "factor": factor, "applied": res})
                return self._send_json({"ok": True, "category": category, **res})

            if path == "/api/v1/attributes/reset":
                ent_id = int(body.get("entity_id", 0))
                reset_all = bool(body.get("reset_all", False))
                res = ctx.bridge.reset(ent_id, reset_all=reset_all)
                ctx.storage.log_audit("reset_attributes", "all" if reset_all else f"entity_{ent_id}", res)
                return self._send_json(res)

            if path == "/api/v1/speed/set":
                req = dict(body)
                lock_ratios = req.pop("lock_ratios", None)
                if "move_speed_ratio" in req:
                    req["move_ratio_attr_id"] = 96
                if "attack_speed_ratio" in req:
                    req["atk_ratio_attr_id"] = 172
                res = ctx.bridge.set_speed(req)
                if lock_ratios is not None:
                    ratio_locks = []
                    lf = 1 if lock_ratios else 0
                    if "move_speed_ratio" in req:
                        ratio_locks.append({"attr_id": 96, "op": "direct", "value": int(req["move_speed_ratio"]), "locked": lf})
                    if "attack_speed_ratio" in req:
                        ratio_locks.append({"attr_id": 172, "op": "direct", "value": int(req["attack_speed_ratio"]), "locked": lf})
                    if ratio_locks:
                        ctx.bridge.batch_set(int(req.get("entity_id", 0)), ratio_locks)
                ctx.storage.log_audit("set_speed", f"entity_{req.get('entity_id', 0)}", {"request": req, "result": res})
                return self._send_json(res)

            if path == "/api/v1/mechanics/set":
                req = dict(body)
                if "god_mode" in req and "invincible_mode" not in req:
                    req["invincible_mode"] = 1 if req["god_mode"] else 0
                res = ctx.bridge.set_mechanics(req)
                if res.get("mechanics"):
                    res["mechanics"]["super_armor"] = bool(res["mechanics"].get("super_armor_infinite", False))
                    res["mechanics"]["god_mode"] = bool(res["mechanics"].get("invincible_mode", False))
                ctx.storage.log_audit("set_mechanics", f"entity_{req.get('entity_id', 0)}", {"request": req})
                return self._send_json(res)

            # 5. Drop-Rate, Multi-Crit & Skill Tables + Monte-Carlo Simulator
            if path == "/api/v1/tables/drop_set":
                raw_key = str(body.get("key", ""))
                canon_key, raw_perm = ctx.convert_drop_ui_to_raw(raw_key, body)
                req = {"key": canon_key, "value": raw_perm}
                if "id" in body:
                    req["id"] = int(body["id"])
                if "locked" in body:
                    req["locked"] = 1 if body["locked"] else 0
                res = ctx.bridge.set_drop_param(req)
                ctx.storage.log_audit("set_drop_param", canon_key, {"ui_request": body, "raw_permyriad": raw_perm, "result": res})
                return self._send_json(res)

            if path == "/api/v1/tables/drop_batch":
                raw_items = []
                for it in body.get("items", []):
                    ck, rp = ctx.convert_drop_ui_to_raw(str(it.get("key", "")), it)
                    entry = {"key": ck, "value": rp}
                    if "id" in it:
                        entry["id"] = int(it["id"])
                    if "locked" in it:
                        entry["locked"] = 1 if it["locked"] else 0
                    raw_items.append(entry)
                res = ctx.bridge.batch_set_drops(raw_items)
                ctx.storage.log_audit("batch_set_drops", f"{len(raw_items)}_items", res)
                return self._send_json(res)

            if path == "/api/v1/tables/skill_set":
                req: Dict[str, Any] = {}
                if "row_index" in body:
                    req["index"] = int(body["row_index"]) + 1
                elif "index" in body:
                    req["index"] = int(body["index"])
                if "skill_id" in body and str(body["skill_id"]).startswith("Skill_"):
                    req["skill_id"] = str(body["skill_id"])

                if "motion_rate_perm" in body:
                    req["motion_rate_perm"] = int(body["motion_rate_perm"])
                elif "motion_pct" in body:
                    req["motion_rate_perm"] = int(round(float(body["motion_pct"]) * 100.0))

                if "stagger_rate_perm" in body:
                    req["stagger_rate_perm"] = int(body["stagger_rate_perm"])
                elif "stagger_pct" in body:
                    req["stagger_rate_perm"] = int(round(float(body["stagger_pct"]) * 100.0))

                if "elem_accum_perm" in body:
                    req["elem_accum_perm"] = int(body["elem_accum_perm"])
                elif "anomaly_pct" in body:
                    req["elem_accum_perm"] = int(round(float(body["anomaly_pct"]) * 100.0))

                for k in ("cooldown_ms", "energy_cost", "hit_count"):
                    if k in body:
                        req[k] = int(round(float(body[k])))
                if "locked" in body:
                    req["locked"] = 1 if body["locked"] else 0

                res = ctx.bridge.set_skill_row(req)
                ctx.storage.log_audit("set_skill_row", str(req.get("skill_id") or req.get("index")), {"request": req})
                return self._send_json(res)

            if path == "/api/v1/tables/reset":
                res = ctx.bridge.reset_tables()
                ctx.storage.log_audit("reset_tables", "all_tables", res)
                return self._send_json(res)

            if path == "/api/v1/prob/simulate":
                sim_res = simulate_drop_and_crit_distribution(body)
                return self._send_json({"ok": True, "simulation": sim_res, **sim_res})

            # 6. A/B Slot Capture, Sub-Millisecond Activation & Side-by-Side Comparison
            if path == "/api/v1/ab/capture":
                slot = str(body.get("slot", "A")).upper()
                label = str(body.get("label", ""))
                ent_id = int(body.get("entity_id", 0))
                res = ctx.bridge.slot_capture(slot=slot, label=label, entity_id=ent_id)
                ctx.storage.log_audit("ab_slot_capture", f"Slot_{slot}", res)
                return self._send_json(res)

            if path == "/api/v1/ab/activate":
                slot = str(body.get("slot", "A")).upper()
                ent_id = int(body.get("entity_id", 0))
                res = ctx.bridge.slot_activate(slot=slot, entity_id=ent_id)
                ctx.storage.log_audit("ab_slot_activate", f"Slot_{slot}", res)
                return self._send_json(res)

            if path == "/api/v1/ab/compare":
                ent_id = int(body.get("entity_id", 0))
                target_preset = str(body.get("target_preset") or body.get("boss_id") or "boss_ashley_lv90")
                if target_preset not in TARGET_TEMPLATES:
                    target_preset = "boss_ashley_lv90"

                cur_bundle = ctx.bridge.capture_full_state_bundle(ent_id)
                bundle_a = ctx.bridge.get_captured_slot_bundle("A") or cur_bundle
                bundle_b = ctx.bridge.get_captured_slot_bundle("B") or cur_bundle

                state_a = {
                    **bundle_a["attributes_state"],
                    "mechanics": bundle_a["mechanics_state"].get("mechanics", {}),
                    "plan_name": bundle_a.get("label", "基线方案 A"),
                }
                state_b = {
                    **bundle_b["attributes_state"],
                    "mechanics": bundle_b["mechanics_state"].get("mechanics", {}),
                    "plan_name": bundle_b.get("label", "测试方案 B"),
                }

                plan_a = body.get("plan_a") or extract_plan_metrics_from_entity_state(state_a, bundle_a["tables_state"])
                plan_b = body.get("plan_b") or extract_plan_metrics_from_entity_state(state_b, bundle_b["tables_state"])
                report = compare_ab_plans(plan_a, plan_b, target_preset=target_preset)
                return self._send_json(report)

            # 7. Raw Process Memory Value Scanner & Freezer
            if path == "/api/v1/mem/scan_first":
                res = ctx.bridge.mem_scan_first(body)
                res["total_candidates"] = res.get("candidate_count", 0)
                res["value_type"] = res.get("type", body.get("value_type", "int32"))
                res["candidates"] = res.get("results", [])
                return self._send_json(res)

            if path == "/api/v1/mem/scan_next":
                res = ctx.bridge.mem_scan_next(body)
                res["total_candidates"] = res.get("candidate_count", 0)
                res["value_type"] = res.get("type", body.get("value_type", "int32"))
                res["candidates"] = res.get("results", [])
                return self._send_json(res)

            if path == "/api/v1/mem/write":
                res = ctx.bridge.mem_write(body)
                ctx.storage.log_audit("mem_write", str(body.get("address", "clear_freezes")), res)
                return self._send_json(res)

            # 8. Formula Lab & Aggregator Simulator
            if path == "/api/v1/formula/aggregate":
                return self._send_json({"ok": True, **aggregate_attribute(**body)})

            if path == "/api/v1/formula/simulate":
                sim = simulate_combat_damage(body)
                applied = None
                if body.get("apply_to_entity"):
                    ent_id = int(body.get("entity_id", 0))
                    is_real = ctx.is_real_fixed_10k_game()
                    lock_opt = {"locked": 1} if is_real else {}
                    push_items = [
                        {"attr_id": 7,   "op": "direct", "value": ctx.scale_flat_for_active_target(7, float(body.get("atk", 2400))), **lock_opt},
                        {"attr_id": 101, "op": "direct", "value": int(round(float(body.get("crit_chance_pct", 25)) * 100)), **lock_opt},
                        {"attr_id": 102, "op": "direct", "value": int(round(float(body.get("crit_damage_pct", 150)) * 100)), **lock_opt},
                        {"attr_id": 105, "op": "direct", "value": int(round(float(body.get("ignore_def_pct", 0)) * 100)), **lock_opt},
                        {"attr_id": 123, "op": "direct", "value": int(round(float(body.get("damage_add_rate_pct", 0)) * 100)), **lock_opt},
                        {"attr_id": 274, "op": "direct", "value": int(round(float(body.get("skill_multi_rate_pct", 100)) * 100)), **lock_opt},
                        {"attr_id": 280, "op": "direct", "value": int(round(float(body.get("damage_extra_rate_pct", 0)) * 100)), **lock_opt},
                        {"attr_id": 159, "op": "direct", "value": int(round(float(body.get("final_damage_rate_pct", 0)) * 100)), **lock_opt},
                        {"attr_id": 161, "op": "direct", "value": ctx.scale_flat_for_active_target(161, float(body.get("final_damage_flat", 0))), **lock_opt},
                        {"attr_id": 172, "op": "direct", "value": int(round(float(body.get("attack_speed_pct", 100)) * 100)), **lock_opt},
                    ]
                    applied = ctx.bridge.batch_set(ent_id, push_items)
                    ctd_v = float(body.get("custom_time_dilation", 1.0))
                    gtd_v = float(body.get("global_time_dilation", 1.0))
                    spd_push: Dict[str, Any] = {
                        "entity_id": ent_id,
                        "custom_time_dilation": ctd_v,
                        "global_time_dilation": gtd_v,
                    }
                    if is_real:
                        spd_push["lock_custom"] = 1 if abs(ctd_v - 1.0) > 0.001 else 0
                        spd_push["lock_global"] = 1 if abs(gtd_v - 1.0) > 0.001 else 0
                    ctx.bridge.set_speed(spd_push)
                return self._send_json({"ok": True, "simulation": sim, "applied": applied})

            # 9. Presets & Snapshots
            if path == "/api/v1/presets":
                name = str(body.get("name", "")).strip()
                if not name:
                    return self._send_json({"ok": False, "error": "missing_preset_name"}, 400)
                category = str(body.get("category", "custom"))
                desc = str(body.get("description", ""))
                payload = body.get("payload")
                if not payload and body.get("capture_current"):
                    ent_id = int(body.get("entity_id", 0))
                    cur = ctx.bridge.get_attributes(ent_id)
                    items = [
                        {
                            "attr_id": int(a["id"]),
                            "op": "direct",
                            "value": int(a["current"]),
                            "locked": 1 if a.get("locked") else 0,
                        }
                        for a in cur.get("attributes", [])
                        if int(a.get("current", 0)) != int(a.get("orig_current", a.get("init", 0))) or a.get("locked")
                    ]
                    payload = {
                        "speed": {
                            "global_time_dilation": cur.get("global_time_dilation", 1.0),
                            "lock_global": 1 if cur.get("lock_global_time_dilation") else 0,
                            "custom_time_dilation": cur.get("custom_time_dilation", 1.0),
                            "lock_custom": 1 if cur.get("lock_custom_time_dilation") else 0,
                            "max_walk_speed": cur.get("max_walk_speed", 600.0),
                            "lock_walk": 1 if cur.get("lock_max_walk_speed") else 0,
                        },
                        "items": items,
                    }
                saved = ctx.storage.save_preset(name, category, desc, payload or {"speed": {}, "items": []})
                ctx.storage.log_audit("save_preset", name, {"id": saved["id"]})
                return self._send_json({"ok": True, "preset": saved})

            if path == "/api/v1/presets/apply":
                pid = int(body.get("preset_id", 0))
                ent_id = int(body.get("entity_id", 0))
                preset = ctx.storage.get_preset(pid)
                if not preset:
                    return self._send_json({"ok": False, "error": "preset_not_found"}, 404)
                pl = preset["payload"]
                spd_res = None
                if pl.get("speed"):
                    spd_res = ctx.bridge.set_speed({"entity_id": ent_id, **pl["speed"]})
                attr_res = None
                if pl.get("items"):
                    items_to_apply = []
                    scale_builtin = bool(preset.get("is_builtin") and ctx.is_real_fixed_10k_game())
                    for raw_it in pl["items"]:
                        it_copy = dict(raw_it)
                        if scale_builtin and "attr_id" in it_copy and "value" in it_copy:
                            it_copy["value"] = ctx.scale_flat_for_active_target(int(it_copy["attr_id"]), float(it_copy["value"]))
                        items_to_apply.append(it_copy)
                    attr_res = ctx.bridge.batch_set(ent_id, items_to_apply)
                ctx.storage.log_audit("apply_preset", preset["name"], {"entity_id": ent_id, "speed": spd_res, "attrs": attr_res})
                return self._send_json({"ok": True, "preset": preset["name"], "speed_result": spd_res, "attr_result": attr_res})

            if path == "/api/v1/presets/import":
                raw_list = body.get("presets") if isinstance(body, dict) else body
                if not isinstance(raw_list, list):
                    return self._send_json({"ok": False, "error": "invalid_presets_payload"}, 400)
                res = ctx.storage.import_presets(raw_list)
                ctx.storage.log_audit("import_presets", f"{len(raw_list)}_items", res)
                return self._send_json(res)

            if path == "/api/v1/snapshots":
                ent_id = int(body.get("entity_id", 0))
                cur = ctx.bridge.get_attributes(ent_id)
                name = str(body.get("name") or f"快照_{time.strftime('%H:%M:%S')}")
                note = str(body.get("note", ""))
                snap = ctx.storage.save_snapshot(name, str(cur.get("entity_name", f"Entity_{ent_id}")), note, cur)
                return self._send_json({"ok": True, "snapshot": snap})

            if path == "/api/v1/snapshots/restore":
                snap_id = int(body.get("snapshot_id", 0) or 0)
                ent_id = int(body.get("entity_id", 0) or 0)
                restore_locks = bool(body.get("restore_locks", True))
                snap = ctx.storage.get_snapshot(snap_id)
                if not snap:
                    return self._send_json({"ok": False, "error": "snapshot_not_found"}, 404)
                st_data = snap.get("state") or {}
                attrs = st_data.get("attributes", [])
                items = [
                    {
                        "attr_id": int(a["id"]),
                        "op": "direct",
                        "value": int(a.get("current", 0)),
                        "locked": (1 if a.get("locked") else 0) if restore_locks else 0,
                    }
                    for a in attrs
                    if "id" in a
                ]
                batch_res = ctx.bridge.batch_set(ent_id, items) if items else {"ok": True, "count": 0}
                spd_res = None
                if "global_time_dilation" in st_data or "custom_time_dilation" in st_data or "max_walk_speed" in st_data:
                    spd_payload: Dict[str, Any] = {"entity_id": ent_id}
                    if "global_time_dilation" in st_data:
                        spd_payload["global_time_dilation"] = float(st_data["global_time_dilation"])
                        spd_payload["lock_global"] = 1 if st_data.get("lock_global_time_dilation") else 0
                    if "custom_time_dilation" in st_data:
                        spd_payload["custom_time_dilation"] = float(st_data["custom_time_dilation"])
                        spd_payload["lock_custom"] = 1 if st_data.get("lock_custom_time_dilation") else 0
                    if "max_walk_speed" in st_data:
                        spd_payload["max_walk_speed"] = float(st_data["max_walk_speed"])
                        spd_payload["lock_walk"] = 1 if st_data.get("lock_max_walk_speed") else 0
                    spd_res = ctx.bridge.set_speed(spd_payload)
                ctx.storage.log_audit("restore_snapshot", snap["name"], {"snapshot_id": snap_id, "entity_id": ent_id, "restored_attrs": len(items)})
                return self._send_json({
                    "ok": True,
                    "snapshot_name": snap["name"],
                    "restored_attrs": len(items),
                    "attr_result": batch_res,
                    "speed_result": spd_res,
                })

            if path == "/api/v1/mem/watchlist":
                try:
                    item = ctx.storage.upsert_mem_watch_item(
                        address=str(body.get("address") or ""),
                        label=str(body.get("label") or ""),
                        value_type=str(body.get("value_type") or body.get("type") or "int32"),
                        last_value=str(body.get("last_value") if body.get("last_value") is not None else body.get("value", "")),
                        locked=bool(body.get("locked", False)),
                        note=str(body.get("note") or ""),
                    )
                except ValueError as ve:
                    return self._send_json({"ok": False, "error": str(ve)}, 400)
                write_res = None
                if body.get("apply_now") and str(item.get("last_value", "")).strip() != "":
                    raw_v = item["last_value"]
                    val_num: Any = float(raw_v) if item["value_type"] in ("float", "double") else int(float(raw_v))
                    write_res = ctx.bridge.mem_write(item["address"], item["value_type"], val_num, freeze=item["locked"])
                ctx.storage.log_audit("watchlist_upsert", item["address"], {"label": item["label"], "locked": item["locked"]})
                return self._send_json({"ok": True, "item": item, "write_result": write_res})

            if path == "/api/v1/mem/watchlist/import":
                raw_items = body.get("items") if isinstance(body, dict) else body
                if not isinstance(raw_items, list):
                    return self._send_json({"ok": False, "error": "invalid_watchlist_payload"}, 400)
                res = ctx.storage.import_mem_watchlist(raw_items)
                ctx.storage.log_audit("watchlist_import", f"{len(raw_items)}_items", res)
                return self._send_json(res)

            if path == "/api/v1/mem/watchlist/apply":
                addr = str(body.get("address") or "").strip()
                vtype = str(body.get("value_type") or "int32").strip().lower()
                raw_v = body.get("value")
                freeze = bool(body.get("locked", body.get("freeze", False)))
                if not addr or raw_v is None or str(raw_v).strip() == "":
                    return self._send_json({"ok": False, "error": "missing_address_or_value"}, 400)
                val_num = float(raw_v) if vtype in ("float", "double") else int(float(raw_v))
                res = ctx.bridge.mem_write(addr, vtype, val_num, freeze=freeze)
                item = ctx.storage.upsert_mem_watch_item(
                    address=addr,
                    label=str(body.get("label") or ""),
                    value_type=vtype,
                    last_value=str(raw_v),
                    locked=freeze,
                    note=str(body.get("note") or ""),
                )
                ctx.storage.log_audit("watchlist_apply", addr, {"value": raw_v, "freeze": freeze, "result": res})
                return self._send_json({"ok": bool(res.get("ok", True)), "item": item, "write_result": res})

            if path == "/api/v1/hotkeys":
                enabled_arg = body.get("enabled") if "enabled" in body else None
                bindings_arg = body.get("bindings") if "bindings" in body else None
                st = ctx.hotkeys.configure(enabled=enabled_arg, bindings=bindings_arg)
                ctx.storage.set_setting("hotkeys_config", {
                    "enabled": st["enabled"],
                    "bindings": [{"action": b["action"], "combo": b["combo"], "enabled": b["enabled"]} for b in st["bindings"]],
                })
                ctx.storage.log_audit("configure_hotkeys", "global_hotkeys", {"enabled": st["enabled"], "registered": st["registered_count"]})
                return self._send_json(st)

            if path == "/api/v1/hotkeys/trigger":
                act = str(body.get("action") or "").strip()
                if not act:
                    return self._send_json({"ok": False, "error": "missing_action"}, 400)
                res = ctx.hotkeys.trigger_action(act, source=str(body.get("source") or "ui"))
                return self._send_json(res)

            if path == "/api/v1/engine_ini/apply":
                pid = str(body.get("preset_id") or "").strip()
                res = apply_engine_ini_preset(ctx.bridge.saved_config_dir, pid)
                ctx.storage.log_audit("engine_ini_apply", pid, res)
                return self._send_json(res, 200 if res.get("ok") else 400)

            if path == "/api/v1/engine_ini/unmount":
                res = unmount_engine_ini_tweaks(ctx.bridge.saved_config_dir)
                ctx.storage.log_audit("engine_ini_unmount", "Engine.ini", res)
                return self._send_json(res)

            # 10. GM & CVar Console
            if path == "/api/v1/gm/exec":
                cmd_str = str(body.get("command", ""))
                res = ctx.execute_gm_instruction(cmd_str, source="workbench_console")
                return self._send_json(res)

            if path == "/api/v1/cvar/set":
                cname = str(body.get("name", "")).strip()
                cval = str(body.get("value", "")).strip()
                if not cname:
                    return self._send_json({"ok": False, "error": "missing_cvar_name"}, 400)
                live = ctx.bridge.rpc_call({"cmd": "set_cvar", "name": cname, "value": cval}, timeout=0.8)
                ctx.storage.log_audit("set_cvar", cname, {"value": cval, "bridge": live})
                return self._send_json({"ok": True, "name": cname, "value": cval, "bridge": live})

            # 11. v3.0 Source-Driven Runtime Subsystems, Live UDataTable Patcher & Character Progression Calc
            if path == "/api/v1/runtime_systems/set":
                res = ctx.bridge.set_runtime_systems(body)
                ctx.storage.log_audit("set_runtime_systems", "runtime_subsystems", {"request": body, "result": res})
                return self._send_json(res)

            if path == "/api/v1/live_datatables/patch":
                cid = int(body.get("character_id", 1001) or 1001)
                tname = str(body.get("table_name", "") or "")
                if not tname and cid in ctx.char_by_id:
                    arows = ctx.char_by_id[cid].get("attack_info_rows", [])
                    if arows:
                        tname = arows[0].get("dt_name", "")
                req_patch = {**body, "table_name": tname}
                res = ctx.bridge.patch_live_datatable(req_patch)
                ctx.storage.log_audit("patch_live_datatable", tname or f"char_{cid}", {"request": req_patch, "result": res})
                return self._send_json(res)

            if path == "/api/v1/character_calc":
                panel = calculate_authentic_character_panel(ctx.gamedb, body)
                applied = None
                if body.get("apply_to_entity"):
                    ent_id = int(body.get("entity_id", 0) or 0)
                    is_real = ctx.is_real_fixed_10k_game()
                    lock_opt = {"locked": 1} if is_real else {"locked": 1}
                    push_items = [
                        {"attr_id": 1,   "op": "direct", "value": ctx.scale_flat_for_active_target(1, float(panel["maxhp"])), **lock_opt},
                        {"attr_id": 2,   "op": "direct", "value": ctx.scale_flat_for_active_target(2, float(panel["maxhp"])), **lock_opt},
                        {"attr_id": 6,   "op": "direct", "value": ctx.scale_flat_for_active_target(6, float(panel["char_level"])), **lock_opt},
                        {"attr_id": 7,   "op": "direct", "value": ctx.scale_flat_for_active_target(7, float(panel["atk"])), **lock_opt},
                        {"attr_id": 29,  "op": "direct", "value": ctx.scale_flat_for_active_target(29, float(panel["def"])), **lock_opt},
                        {"attr_id": 101, "op": "direct", "value": int(panel["crit_chance_perm"]), **lock_opt},
                        {"attr_id": 102, "op": "direct", "value": int(panel["crit_dmg_perm"]), **lock_opt},
                        {"attr_id": 123, "op": "direct", "value": int(panel["dmg_add_perm"]), **lock_opt},
                        {"attr_id": 190, "op": "direct", "value": ctx.scale_flat_for_active_target(190, float(panel["permanent_liquid_max"])), **lock_opt},
                        {"attr_id": 189, "op": "direct", "value": ctx.scale_flat_for_active_target(189, float(panel["permanent_liquid_max"])), **lock_opt},
                    ]
                    applied = ctx.bridge.batch_set(ent_id, push_items)
                    ctx.storage.log_audit("apply_character_calc", panel["character_name"], {"panel": panel, "applied": applied})
                return self._send_json({
                    "ok": True,
                    "panel": panel,
                    "diagnostics": compute_substat_diagnostics(panel),
                    "applied_to_entity": bool(body.get("apply_to_entity")),
                    "applied": applied,
                })

            if path == "/api/v1/character_optimize":
                res = optimize_character_build(ctx.gamedb, body)
                return self._send_json(res, 200 if res.get("ok") else 400)

            return self._send_json({"ok": False, "error": "unknown_endpoint", "path": path}, 404)

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            if parsed.path == "/api/v1/presets" and "id" in qs:
                ok = ctx.storage.delete_preset(int(qs["id"][0]))
                return self._send_json({"ok": ok})
            if parsed.path == "/api/v1/snapshots" and "id" in qs:
                ok = ctx.storage.delete_snapshot(int(qs["id"][0]))
                return self._send_json({"ok": ok})
            if parsed.path == "/api/v1/mem/watchlist" and "id" in qs:
                ok = ctx.storage.delete_mem_watch_item(int(qs["id"][0]))
                return self._send_json({"ok": ok})
            return self._send_json({"ok": False, "error": "unknown_delete_endpoint"}, 404)

    return PlatformHTTPHandler


class ExclusiveThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = (os.name != "nt")


def create_http_server(
    host: str = "127.0.0.1",
    port: int = 18080,
    bridge_port: int = 18990,
    db_path: Optional[str] = None,
    game_root: str = "",
) -> tuple[ThreadingHTTPServer, PlatformContext]:
    ctx = PlatformContext(game_root=game_root, bridge_port=bridge_port, db_path=db_path)
    ctx.bind_host = host
    ctx.listen_port = port
    handler_cls = make_handler_class(ctx)
    srv = ExclusiveThreadingHTTPServer((host, port), handler_cls)
    return srv, ctx


def _probe_existing_workbench(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe_sock:
            probe_sock.settimeout(0.08)
            if probe_sock.connect_ex(("127.0.0.1", port)) != 0:
                return False
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/api/v1/status", timeout=0.6) as resp:
            if resp.status == 200:
                obj = json.loads(resp.read().decode("utf-8", errors="ignore"))
                return isinstance(obj, dict) and "dataserver_ini" in obj and "auto_watch_enabled" in obj
    except Exception:
        pass
    return False


def _is_virtual_or_loopback_ip(ip: str) -> bool:
    return (
        not ip
        or ip.startswith("127.")
        or ip.startswith("169.254.")
        or ip.startswith("198.18.")
        or ip.startswith("198.19.")
        or ip.startswith("0.")
    )


def _get_lan_ip() -> str:
    """Resolve real Wi-Fi/Ethernet LAN IPv4 while skipping Clash/VPN TUN (198.18.x.x) and loopback."""
    candidates: List[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = str(info[4][0])
            if not _is_virtual_or_loopback_ip(ip) and ip not in candidates:
                candidates.append(ip)
    except Exception:
        pass

    # Prefer RFC1918 physical LAN subnets: 192.168.x.x > 10.x.x.x > 172.16-31.x.x
    for prefix in ("192.168.", "10."):
        for ip in candidates:
            if ip.startswith(prefix):
                return ip
    for ip in candidates:
        parts = ip.split(".")
        if len(parts) == 4 and parts[0] == "172" and 16 <= int(parts[1]) <= 31:
            return ip
    if candidates:
        return candidates[0]

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = str(s.getsockname()[0])
            if not _is_virtual_or_loopback_ip(ip):
                return ip
    except Exception:
        pass
    return "127.0.0.1"


def main() -> None:
    if os.name == "nt":
        try:
            os.system("chcp 65001 >nul 2>&1")
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            if hasattr(sys.stderr, "reconfigure"):
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    is_frozen = bool(getattr(sys, "frozen", False))
    parser = argparse.ArgumentParser(description=f"Silver Palace Numerical Testing & Live Modification Platform v{WORKBENCH_VERSION}")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--lan", action="store_true", help="Bind 0.0.0.0 so LAN teammates can open the workbench remotely")
    parser.add_argument("--port", type=int, default=int(os.environ.get("SP_PLATFORM_PORT", "18080")))
    parser.add_argument("--bridge-port", type=int, default=int(os.environ.get("SP_BRIDGE_PORT", "18990")))
    parser.add_argument("--game-root", default=os.environ.get("SP_GAME_ROOT", ""), help="Optional custom Silver Palace directory")
    parser.add_argument("--open-browser", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--auto-mock", action="store_true", help="Automatically start 1:1 mock sandbox target if game is not running")
    parser.add_argument("--no-auto-watch", action="store_true", help="Disable background auto-detection & attachment for SilverPalaceClient-Win64-Shipping.exe")
    args = parser.parse_args()

    bind_host = "0.0.0.0" if args.lan else args.host
    should_open_browser = (args.open_browser or is_frozen) and (not args.no_browser)

    # If the workbench is already running on the target port (e.g. teammate double-clicked exe twice), just open browser!
    if _probe_existing_workbench(args.port):
        existing_url = f"http://127.0.0.1:{args.port}"
        print(f"[INFO] 检测到白银之城数值测试工作台已在运行: {existing_url}")
        if should_open_browser:
            webbrowser.open(existing_url)
        return

    chosen_port = args.port
    chosen_bridge_port = args.bridge_port
    srv = None
    ctx = None
    for offset in range(0, 16):
        try:
            srv, ctx = create_http_server(
                host=bind_host,
                port=chosen_port + offset,
                bridge_port=chosen_bridge_port + offset,
                game_root=args.game_root,
            )
            chosen_port += offset
            chosen_bridge_port += offset
            break
        except OSError:
            if offset == 15:
                raise

    assert srv is not None and ctx is not None
    if not args.no_auto_watch:
        ctx.bridge.set_auto_watch(True)

    local_url = f"http://127.0.0.1:{chosen_port}"
    print("=" * 78)
    print("  白银之城 (Silver Palace) 数值测试与实时调参工作台 v3.5 增强版")
    print("-" * 78)
    print(f"  本机工作台地址 : {local_url}")
    if bind_host == "0.0.0.0":
        lan_ip = _get_lan_ip()
        print(f"  局域网工作台   : http://{lan_ip}:{chosen_port}  (同网段电脑/平板直接访问)")
        print(f"  手机触控遥控页 : http://{lan_ip}:{chosen_port}/remote  (网页顶栏可一键扫码)")
    print(f"  游戏目录定位   : {ctx.bridge.game_root} ({'已就绪' if os.path.exists(ctx.bridge.shipping_exe) or os.path.exists(ctx.bridge.launcher_client_exe) else '启动游戏后将自动识别路径'})")
    print(f"  DataTool 接口  : {local_url}/execute_gm_command/  (100% 兼容 UDataToolClient)")
    print(f"  进程内存桥端口 : 127.0.0.1:{chosen_bridge_port} (双模引擎: 实机外部60Hz内存直连 + 进程内DLL)")
    print(f"  自动侦测挂载   : {'已开启 (检测到主客户端后 1.5s 内自动直连)' if not args.no_auto_watch else '已关闭'}")
    print("=" * 78, flush=True)

    if args.auto_mock and not ctx.bridge.is_bridge_online():
        procs = ctx.bridge.scan_processes().get("processes", [])
        if not any(p.get("role") in ("game_engine", "bootstrapper", "sandbox") for p in procs):
            mres = ctx.bridge.launch_mock_host(auto_inject=True)
            print(f"  [Sandbox] 已自动拉起 1:1 数值演练靶机 (PID={mres.get('pid')}, Bridge={mres.get('bridge_online')})")

    if should_open_browser:
        webbrowser.open(local_url)

    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[INFO] 正在关闭测试平台...")
    finally:
        ctx.hotkeys.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
