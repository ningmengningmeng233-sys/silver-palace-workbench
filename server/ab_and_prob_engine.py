"""
Silver Palace (SPProject) A/B Numerical Plan Comparison & Monte-Carlo Drop/Crit Engine
Pure Python 3.12 standard library implementation (zero third-party dependencies).

Provides:
1. TARGET_TEMPLATES & extract_plan_metrics_from_entity_state(entity_state, tables_state=None)
2. compare_ab_plans(plan_a, plan_b, target_preset="boss_ashley_lv90")
3. simulate_drop_and_crit_distribution(config)
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

PERMYRIAD = 10000.0
DEF_CONSTANT_DEFAULT = 1000.0
FPS_BASELINE = 60.0

# ============================================================================
# 1. Built-in Target Templates
# ============================================================================
TARGET_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "dummy_lv90": {
        "name": "90级标准无限血木桩 (#9999004 Candleman_muzhyuang)",
        "hp": 5000000,
        "def": 1200,
        "res_pct": 0,
        "dmg_sub_pct": 0,
        "stun_max": 1000,
    },
    "boss_ashley_lv90": {
        "name": "「灰姑娘」厄什栗·五阶段周本 (#9001 Cinderella)",
        "hp": 12500000,
        "def": 1800,
        "res_pct": 20,
        "dmg_sub_pct": 10,
        "stun_max": 2400,
    },
    "boss_memento_lv95": {
        "name": "生与死 Vita et Mors·高难终局 (#70101 MementoMori)",
        "hp": 24000000,
        "def": 2400,
        "res_pct": 30,
        "dmg_sub_pct": 15,
        "stun_max": 3200,
    },
    "boss_rex_lv90": {
        "name": "雷可司·督察 Boss (#71001 Rex | Superintendent)",
        "hp": 14800000,
        "def": 1950,
        "res_pct": 25,
        "dmg_sub_pct": 10,
        "stun_max": 2600,
    },
    "boss_agilulf_lv90": {
        "name": "勋章骑士·阿季卢尔福双形态 (#77001 Medallion Knight)",
        "hp": 16200000,
        "def": 2100,
        "res_pct": 25,
        "dmg_sub_pct": 12,
        "stun_max": 2800,
    },
    "boss_redback_lv85": {
        "name": "安全部领队「赤背蛛」 (#72001 Redback Spider)",
        "hp": 9600000,
        "def": 1650,
        "res_pct": 15,
        "dmg_sub_pct": 8,
        "stun_max": 2000,
    },
    "boss_soulless_lv90": {
        "name": "无魂勋爵·二阶段 (#76002 Soulless Lord)",
        "hp": 15400000,
        "def": 2000,
        "res_pct": 20,
        "dmg_sub_pct": 10,
        "stun_max": 2500,
    },
    "elite_knight_lv85": {
        "name": "驻扎骑士·重甲精英 (#34001 Garrison Knight)",
        "hp": 1800000,
        "def": 1600,
        "res_pct": 15,
        "dmg_sub_pct": 5,
        "stun_max": 800,
    },
}

DEFAULT_AFFIX_WEIGHTS: Dict[str, float] = {
    "crit": 100.0,
    "atk_multi": 150.0,
    "speed": 80.0,
    "element": 120.0,
    "def_hp": 550.0,
}

DEFAULT_SKILL_ROTATION: List[Dict[str, Any]] = [
    {
        "id": "Skill_1001_Basic",
        "name": "普攻五连段",
        "type": "basic",
        "motion_pct": 420.0,
        "hits": 5,
        "cd_sec": 0.0,
        "stagger": 100.0,
        "energy_cost": 0,
        "frames_60fps": 120.0,
    },
    {
        "id": "Skill_1002_Charged",
        "name": "蓄力重击",
        "type": "charged",
        "motion_pct": 245.0,
        "hits": 2,
        "cd_sec": 1.5,
        "stagger": 185.0,
        "energy_cost": 20,
        "frames_60fps": 45.0,
    },
    {
        "id": "Skill_1004_SelfSkill",
        "name": "主动战技",
        "type": "self_skill",
        "motion_pct": 360.0,
        "hits": 3,
        "cd_sec": 8.0,
        "stagger": 220.0,
        "energy_cost": 35,
        "frames_60fps": 42.0,
    },
    {
        "id": "Skill_1005_Chain",
        "name": "连携技",
        "type": "chain",
        "motion_pct": 410.0,
        "hits": 4,
        "cd_sec": 12.0,
        "stagger": 260.0,
        "energy_cost": 0,
        "frames_60fps": 36.0,
    },
    {
        "id": "Skill_1007_Ultimate",
        "name": "终结技大招",
        "type": "ultimate",
        "motion_pct": 880.0,
        "hits": 6,
        "cd_sec": 20.0,
        "stagger": 450.0,
        "energy_cost": 100,
        "frames_60fps": 75.0,
    },
]

# ============================================================================
# 2. Schema Metadata Loader (sp_game_schema.json)
# ============================================================================
def _resolve_platform_root() -> str:
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if os.path.isdir(os.path.join(exe_dir, "schema")):
            return exe_dir
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass and os.path.isdir(os.path.join(meipass, "schema")):
            return meipass
        return exe_dir
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SCHEMA_PATH = os.path.join(_resolve_platform_root(), "schema", "sp_game_schema.json")

_ATTR_BY_ID: Dict[int, Dict[str, Any]] = {}
_ATTR_BY_NAME: Dict[str, Dict[str, Any]] = {}


def _load_schema_once() -> None:
    if _ATTR_BY_ID:
        return
    if os.path.isfile(_SCHEMA_PATH):
        try:
            with open(_SCHEMA_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            for item in data.get("attributes", []):
                aid = int(item["id"])
                _ATTR_BY_ID[aid] = item
                _ATTR_BY_NAME[str(item["name"]).lower()] = item
        except Exception:
            pass


_load_schema_once()

# Canonical baseline values in sp_game_schema.json ID space
_CANONICAL_ATTR_DEFAULTS: Dict[int, Tuple[int, bool]] = {
    1: (25000, False),    # MAXHP
    2: (25000, False),    # HP
    6: (80, False),       # Level
    7: (2400, False),     # ATK
    29: (950, False),     # DEF
    96: (10000, True),    # MoveSpeedRatio (100%)
    97: (10000, True),    # TurnAroundSpeedRatio (100%)
    98: (10000, True),    # WorldLevelMagnification (100%)
    101: (2500, True),    # ATK_CriticalChance (25.0%)
    102: (15000, True),   # ATK_CriticalDamage (150.0%)
    172: (10000, True),   # AttackSpeedRatio (100%)
    192: (10000, True),   # ShieldEffectScale (100%)
    221: (10000, True),   # Ultimate_Spec_TimeDilation (100%)
    258: (10000, True),   # Counterattack_Multiplier (100%)
    269: (10000, False),  # HorseStaminaCostModifier
    274: (10000, True),   # ATK_BasicAttack_Multi_Rate (100%)
    275: (10000, True),   # ATK_ChargedAttack_Multi_Rate (100%)
    276: (10000, True),   # ATK_SelfSkill_Multi_Rate (100%)
    277: (10000, True),   # ATK_Execution_Multi_Rate (100%)
    278: (10000, True),   # ATK_Ultimate_Multi_Rate (100%)
    279: (10000, True),   # ATK_ChainSkill_Multi_Rate (100%)
}

# Legacy bridge_client / sp_mock_game_host shifted index translation table
_LEGACY_TO_SCHEMA_ID_MAP: Tuple[Tuple[int, int], ...] = (
    (94, 96),    # MoveSpeedRatio
    (95, 97),    # TurnAroundSpeedRatio
    (96, 98),    # WorldLevelMagnification
    (99, 101),   # ATK_CriticalChance
    (100, 102),  # ATK_CriticalDamage
    (103, 105),  # ATK_IgnoreTargetDefence
    (121, 123),  # ATK_Damage_Add_Rate
    (122, 124),  # DEF_Damage_Sub_Rate
    (153, 159),  # ATK_FinalDamage_Add_Rate
    (155, 161),  # ATK_FinalDamage_Add_Value
    (164, 172),  # AttackSpeedRatio
    (171, 180),  # SHIELD
    (172, 181),  # SHIELD_SINGLE (only if 172 wasn't AttackSpeed)
    (188, 199),  # ATK_BodyPartBreak_Add_Rate
    (189, 200),  # ATK_Stun_Add_Rate
    (193, 204),  # ATK_Stun_Dam_Add_Rate
    (213, 221),  # Ultimate_Spec_TimeDilation
    (245, 248),  # ATK_Stagger_Add_Rate
    (276, 274),  # ATK_BasicAttack_Multi_Rate
    (277, 275),  # ATK_ChargedAttack_Multi_Rate
    (278, 276),  # ATK_SelfSkill_Multi_Rate
    (279, 277),  # ATK_Execution_Multi_Rate
    (280, 278),  # ATK_Ultimate_Multi_Rate
    (281, 279),  # ATK_ChainSkill_Multi_Rate
    (282, 280),  # ATK_Damage_Extra_Rate
)


def _is_permyriad_attr(aid: int, explicit_flag: Optional[bool] = None) -> bool:
    meta = _ATTR_BY_ID.get(aid)
    if meta is not None:
        return meta.get("value_kind") == "permyriad_rate"
    if explicit_flag is not None:
        return bool(explicit_flag)
    return _CANONICAL_ATTR_DEFAULTS.get(aid, (0, False))[1]


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        f = float(val)
        return f if math.isfinite(f) else default
    except (TypeError, ValueError):
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None:
        return default
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return default


def _compute_deltas(val_a: float, val_b: float) -> Tuple[float, float]:
    abs_d = val_b - val_a
    if abs(val_a) < 1e-12:
        pct_d = 0.0 if abs(val_b) < 1e-12 else (100.0 if val_b > 0 else -100.0)
    else:
        pct_d = (abs_d / abs(val_a)) * 100.0
    if not math.isfinite(abs_d):
        abs_d = 0.0
    if not math.isfinite(pct_d):
        pct_d = 0.0
    return round(abs_d, 4), round(pct_d, 2)


# ============================================================================
# 3. Entity / Bridge / Table State Normalization Helper
# ============================================================================
def _detect_legacy_bridge_dump(raw_entries: Dict[int, Dict[str, Any]]) -> bool:
    if len(raw_entries) < 250:
        return False
    c101 = _safe_int(raw_entries.get(101, {}).get("current", 0))
    c102 = _safe_int(raw_entries.get(102, {}).get("current", 0))
    c172 = _safe_int(raw_entries.get(172, {}).get("current", 0))
    c274 = _safe_int(raw_entries.get(274, {}).get("current", 0))
    c100 = _safe_int(raw_entries.get(100, {}).get("current", 0))
    c164 = _safe_int(raw_entries.get(164, {}).get("current", 0))
    c281 = _safe_int(raw_entries.get(281, {}).get("current", 0))
    return (
        c101 == 0
        and c102 == 0
        and c172 == 0
        and c274 == 0
        and c100 >= 10000
        and c164 >= 500
        and c281 >= 10000
    )


def _parse_bridge_drop_table_rows(
    rows: List[Dict[str, Any]],
    drop_out: Dict[str, Any],
    affix_out: Dict[str, float],
    multi_crit_out: Dict[str, float],
    extra_drop_rows_out: Dict[str, Dict[str, Any]],
) -> None:
    """
    Parses `get_tables()['drop_rates']` list of 16 FSPDropRateRowLayout rows
    (Global_DropRate_Multiplier, Boss_Legendary_Drop_Prob, MultiCrit_Tier2_Prob, etc.).
    """
    for row in rows:
        if not isinstance(row, dict):
            continue
        key = str(row.get("key", "")).strip()
        key_l = key.lower()
        rid = _safe_int(row.get("id"), 0)
        val = _safe_float(row.get("value", row.get("current", 0.0)), 0.0)
        is_perm = bool(row.get("permyriad", True))

        if key_l == "global_droprate_multiplier" or rid == 1:
            drop_out["global_drop_mult"] = (val / PERMYRIAD) if is_perm else val
        elif key_l == "global_dropcount_multiplier" or rid == 2:
            drop_out["drop_count_mult"] = (val / PERMYRIAD) if is_perm else val
        elif key_l == "boss_legendary_drop_prob" or rid == 5:
            drop_out["legendary_prob_pct"] = (val / 100.0) if is_perm else val
        elif key_l == "boss_epic_drop_prob" or rid == 6:
            drop_out["epic_prob_pct"] = (val / 100.0) if is_perm else val
        elif key_l == "boss_rare_drop_prob" or rid == 7:
            drop_out["rare_prob_pct"] = (val / 100.0) if is_perm else val
        elif key_l == "boss_pity_guarantee_count" or rid == 8:
            drop_out["pity_count"] = max(0, int(round(val)))
        elif key_l == "affix_critsubstat_weight" or rid == 10:
            affix_out["crit"] = max(0.0, val)
        elif key_l == "affix_atkmulti_weight" or rid == 11:
            affix_out["atk_multi"] = max(0.0, val)
        elif key_l == "affix_defhp_weight" or rid == 12:
            affix_out["def_hp"] = max(0.0, val)
        elif key_l == "multicrit_tier2_prob" or rid == 13:
            multi_crit_out["tier2_super_crit_pct"] = (val / 100.0) if is_perm else val
        elif key_l == "multicrit_tier2_multiplier" or rid == 14:
            multi_crit_out["tier2_crit_mult"] = (val / PERMYRIAD) if is_perm else val
        elif key_l == "multicrit_tier3_prob" or rid == 15:
            multi_crit_out["tier3_ultra_crit_pct"] = (val / 100.0) if is_perm else val
        elif key_l == "multicrit_tier3_multiplier" or rid == 16:
            multi_crit_out["tier3_crit_mult"] = (val / PERMYRIAD) if is_perm else val
        elif key:
            extra_drop_rows_out[key] = {
                "label": str(row.get("label", key)),
                "permyriad": is_perm,
                "value": val,
            }


def _infer_skill_type(raw_type: str, skill_id: str, label: str) -> str:
    combined = f"{raw_type} {skill_id} {label}".lower()
    if "ult" in combined or "终结" in combined or "大招" in combined:
        return "ultimate"
    if "chain" in combined or "连携" in combined:
        return "chain"
    if "charg" in combined or "蓄力" in combined:
        return "charged"
    if "exec" in combined or "处决" in combined:
        return "execution"
    if "strafe" in combined or "扫射" in combined or "射击" in combined:
        return "strafe"
    if "counter" in combined or "弹反" in combined or "防反" in combined:
        return "counter"
    if "basic" in combined or "normal" in combined or "普攻" in combined:
        return "basic"
    return "self_skill"


def extract_plan_metrics_from_entity_state(
    entity_state: Dict[str, Any],
    tables_state: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Converts live/offline bridge `get_attributes` + `get_mechanics` + `get_tables`
    (or snapshot / preset / high-level override dictionaries) into normalized
    combat, survivability, speed/frame, stagger, skill-rotation, and drop parameters.
    """
    src = dict(entity_state or {})
    if (
        not tables_state
        and all(k in src for k in ("combat", "speed", "mechanics", "drop_rates", "skill_rows", "attr_values"))
        and "attributes" not in src
        and "items" not in src
        and "overrides" not in src
    ):
        norm_copy = dict(src)
        if isinstance(src.get("attr_values"), dict):
            norm_copy["attr_values"] = {int(k): float(v) for k, v in src["attr_values"].items()}
        return norm_copy

    if isinstance(src.get("state"), dict) and "attributes" not in src:
        inner = dict(src["state"])
        inner.setdefault("plan_name", src.get("name", inner.get("entity_name", "Plan")))
        src = inner
    if isinstance(src.get("payload"), dict) and "attributes" not in src and "items" not in src:
        inner = dict(src["payload"])
        inner.setdefault("plan_name", src.get("name", "Preset Plan"))
        src = inner

    tbl = dict(tables_state or {})
    if isinstance(src.get("tables"), dict):
        merged_tbl = dict(src["tables"])
        merged_tbl.update(tbl)
        tbl = merged_tbl

    plan_name = str(
        src.get("plan_name")
        or src.get("name")
        or src.get("label")
        or src.get("entity_name")
        or "未命名方案"
    )

    # Start with canonical schema defaults for core attributes
    attr_values: Dict[int, float] = {
        aid: float(val) for aid, (val, _) in _CANONICAL_ATTR_DEFAULTS.items()
    }
    explicit_aids: set[int] = set()
    if isinstance(src.get("attr_values"), dict):
        for k, v in src["attr_values"].items():
            if str(k).isdigit():
                aid_i = int(k)
                attr_values[aid_i] = _safe_float(v, 0.0)
                explicit_aids.add(aid_i)

    # Parse attributes list / dict or preset items
    raw_attrs = src.get("attributes")
    raw_entries: Dict[int, Dict[str, Any]] = {}
    if isinstance(raw_attrs, list):
        for item in raw_attrs:
            if not isinstance(item, dict):
                continue
            aid_val = item.get("id", item.get("attr_id"))
            if aid_val is None and item.get("name"):
                meta = _ATTR_BY_NAME.get(str(item["name"]).lower())
                if meta:
                    aid_val = meta["id"]
            if aid_val is None:
                continue
            aid = _safe_int(aid_val, -1)
            if aid <= 0:
                continue
            raw_entries[aid] = item
    elif isinstance(raw_attrs, dict):
        for k, v in raw_attrs.items():
            if str(k).isdigit():
                aid = int(k)
            else:
                meta = _ATTR_BY_NAME.get(str(k).lower())
                aid = int(meta["id"]) if meta else -1
            if aid <= 0:
                continue
            raw_entries[aid] = v if isinstance(v, dict) else {"id": aid, "current": v}

    preset_items = src.get("items")
    if isinstance(preset_items, list):
        for item in preset_items:
            if not isinstance(item, dict):
                continue
            aid = _safe_int(item.get("attr_id", item.get("id")), -1)
            if aid > 0:
                raw_entries[aid] = {
                    "id": aid,
                    "current": item.get("value", item.get("current", 0)),
                }

    if _detect_legacy_bridge_dump(raw_entries):
        translated: Dict[int, Dict[str, Any]] = {}
        legacy_sources = {old_id for old_id, _ in _LEGACY_TO_SCHEMA_ID_MAP}
        for aid, entry in raw_entries.items():
            if aid not in legacy_sources:
                translated[aid] = entry
        for old_id, new_id in _LEGACY_TO_SCHEMA_ID_MAP:
            if old_id in raw_entries:
                val = _safe_float(raw_entries[old_id].get("current", raw_entries[old_id].get("value", 0)))
                if old_id == 172 and new_id == 181 and val == 10000:
                    continue
                translated[new_id] = {"id": new_id, "current": val}
        raw_entries = translated

    is_full_dump = len(raw_entries) >= 250
    is_real_fixed_10k = (
        _safe_float(raw_entries.get(1, {}).get("max", 0)) >= 100000000000.0
        or _safe_float(raw_entries.get(6, {}).get("orig_current", raw_entries.get(6, {}).get("init", 0))) >= 10000.0
    )
    for aid, entry in raw_entries.items():
        cur_v = _safe_float(
            entry.get("current", entry.get("value", entry.get("computed_value", entry.get("init", 0.0))))
        )
        if is_full_dump and cur_v == 0.0 and aid in (96, 97, 98, 172, 192, 221, 258, 274, 275, 276, 277, 278, 279):
            if not entry.get("staged_modified") and not entry.get("locked"):
                continue
        if is_real_fixed_10k and not _is_permyriad_attr(aid, entry.get("permyriad")):
            max_v = _safe_float(entry.get("max", 0))
            orig_v = _safe_float(entry.get("orig_current", 0))
            if not (0 < max_v <= 100000 and abs(orig_v) < 1000):
                cur_v = cur_v / 10000.0
        elif is_real_fixed_10k and aid == 102 and 0 <= cur_v < 10000:
            # In real SPProject #102 ATK_CriticalDamage stores bonus crit damage (e.g. 5300 = +53% => 153% total)
            cur_v = 10000.0 + cur_v
        attr_values[aid] = cur_v
        explicit_aids.add(aid)

    # Merge mechanics from get_mechanics() output, tables_state, and entity_state
    mech_src: Dict[str, Any] = {}
    if isinstance(tbl.get("mechanics"), dict):
        mech_src.update(tbl["mechanics"])
    if isinstance(src.get("mechanics"), dict):
        inner_m = src["mechanics"]
        if isinstance(inner_m.get("mechanics"), dict):
            mech_src.update(inner_m["mechanics"])
        else:
            mech_src.update(inner_m)

    spd_src: Dict[str, Any] = {}
    if isinstance(src.get("speed"), dict):
        spd_src.update(src["speed"])

    ovr: Dict[str, Any] = {}
    for sub_key in ("combat", "speed", "overrides"):
        if isinstance(src.get(sub_key), dict):
            ovr.update(src[sub_key])
    ovr.update(src)

    def _apply_flat_override(keys: Tuple[str, ...], aid: int) -> None:
        for k in keys:
            if k in ovr and ovr[k] is not None:
                attr_values[aid] = _safe_float(ovr[k])
                explicit_aids.add(aid)
                return

    def _apply_pct_override(keys: Tuple[str, ...], aid: int, clear_legacy_aid: Optional[int] = None) -> None:
        for k in keys:
            if k in ovr and ovr[k] is not None:
                attr_values[aid] = _safe_float(ovr[k]) * 100.0
                if clear_legacy_aid is not None:
                    attr_values[clear_legacy_aid] = 0.0
                explicit_aids.add(aid)
                return

    _apply_flat_override(("max_hp", "maxhp"), 1)
    _apply_flat_override(("hp",), 2)
    _apply_flat_override(("level",), 6)
    _apply_flat_override(("atk",), 7)
    _apply_flat_override(("def", "defense"), 29)
    _apply_pct_override(("move_speed_ratio_pct", "move_speed_pct"), 96)
    _apply_pct_override(("crit_chance_pct",), 101)
    _apply_pct_override(("crit_damage_pct",), 102)
    _apply_pct_override(("ignore_def_pct",), 105)
    _apply_pct_override(("damage_add_rate_pct",), 123, clear_legacy_aid=27)
    _apply_pct_override(("def_damage_sub_pct",), 124)
    _apply_pct_override(("final_damage_rate_pct",), 159)
    _apply_flat_override(("final_damage_flat",), 161)
    _apply_pct_override(("attack_speed_pct",), 172)
    _apply_flat_override(("shield", "total_shield_base"), 180)
    _apply_pct_override(("shield_add_rate_pct",), 186)
    _apply_pct_override(("shield_effect_scale_pct",), 192)
    _apply_pct_override(("stun_add_rate_pct",), 200)
    _apply_pct_override(("stun_vuln_pct",), 204)
    _apply_pct_override(("stagger_add_rate_pct",), 248)
    _apply_pct_override(("skill_multi_rate_pct", "basic_multi_rate_pct"), 274)
    _apply_pct_override(("charged_multi_rate_pct",), 275)
    _apply_pct_override(("self_skill_multi_rate_pct",), 276)
    _apply_pct_override(("execution_multi_rate_pct",), 277)
    _apply_pct_override(("ultimate_multi_rate_pct",), 278)
    _apply_pct_override(("chain_multi_rate_pct",), 279)
    _apply_pct_override(("damage_extra_rate_pct",), 280)
    _apply_pct_override(("def_damage_less_pct",), 294)

    # Parse Drop Rates & Multi-Crit Table (supports both Bridge `get_tables` row list and high-level dict!)
    drop_parsed: Dict[str, Any] = {}
    affix_w: Dict[str, float] = dict(DEFAULT_AFFIX_WEIGHTS)
    table_multi_crit: Dict[str, float] = {}
    extra_drop_rows: Dict[str, Dict[str, Any]] = {}

    for cand in (
        tbl.get("drop_rates"),
        tbl.get("drop_table"),
        tbl.get("loot"),
        mech_src.get("drop_rates"),
        src.get("drop_rates"),
        src.get("drop_table"),
    ):
        if isinstance(cand, list):
            _parse_bridge_drop_table_rows(cand, drop_parsed, affix_w, table_multi_crit, extra_drop_rows)
        elif isinstance(cand, dict):
            drop_parsed.update(cand)
            if isinstance(cand.get("affix_weights"), dict):
                for ak, av in cand["affix_weights"].items():
                    affix_w[str(ak)] = max(0.0, _safe_float(av, 0.0))

    for dk in (
        "global_drop_mult",
        "drop_count_mult",
        "legendary_prob_pct",
        "epic_prob_pct",
        "rare_prob_pct",
        "pity_count",
        "soft_pity_start",
    ):
        if dk in ovr and ovr[dk] is not None:
            drop_parsed[dk] = ovr[dk]
    if isinstance(ovr.get("affix_weights"), dict):
        for ak, av in ovr["affix_weights"].items():
            affix_w[str(ak)] = max(0.0, _safe_float(av, 0.0))

    drop_rates = {
        "global_drop_mult": max(0.0, _safe_float(drop_parsed.get("global_drop_mult"), 1.0)),
        "drop_count_mult": max(0.01, _safe_float(drop_parsed.get("drop_count_mult"), 1.0)),
        "legendary_prob_pct": max(0.0, min(100.0, _safe_float(drop_parsed.get("legendary_prob_pct"), 5.0))),
        "epic_prob_pct": max(0.0, min(100.0, _safe_float(drop_parsed.get("epic_prob_pct"), 25.0))),
        "rare_prob_pct": max(0.0, min(100.0, _safe_float(drop_parsed.get("rare_prob_pct"), 70.0))),
        "pity_count": max(0, _safe_int(drop_parsed.get("pity_count"), 20)),
        "soft_pity_start": max(0, _safe_int(drop_parsed.get("soft_pity_start"), 15)),
        "affix_weights": affix_w,
        "extra_rows": extra_drop_rows,
    }

    # Extract speed & physics & deep mechanics parameters
    global_time_dilation = max(
        0.01,
        _safe_float(
            ovr.get("global_time_dilation", spd_src.get("global_time_dilation", mech_src.get("global_time_dilation"))),
            1.0,
        ),
    )
    custom_time_dilation = max(
        0.01,
        _safe_float(
            ovr.get("custom_time_dilation", spd_src.get("custom_time_dilation", mech_src.get("custom_time_dilation"))),
            1.0,
        ),
    )
    max_walk_speed = max(
        0.0,
        _safe_float(
            ovr.get(
                "max_walk_speed",
                spd_src.get("max_walk_speed", mech_src.get("max_walk_speed", mech_src.get("MaxWalkSpeed"))),
            ),
            600.0,
        ),
    )
    base_hits_per_sec = max(
        0.1,
        _safe_float(ovr.get("base_hits_per_sec", spd_src.get("base_hits_per_sec")), 2.0),
    )
    base_attack_frames_60fps = max(
        1.0,
        _safe_float(
            ovr.get("base_attack_frames_60fps", spd_src.get("base_attack_frames_60fps")),
            FPS_BASELINE / base_hits_per_sec,
        ),
    )

    no_cooldown = bool(
        ovr.get("no_cooldown", mech_src.get("no_cooldown", mech_src.get("zero_cooldown", False)))
    )
    raw_cd_scale = _safe_float(
        ovr.get(
            "skill_cooldown_scale",
            ovr.get(
                "SkillCooldownScale",
                spd_src.get(
                    "skill_cooldown_scale",
                    mech_src.get("skill_cooldown_scale", mech_src.get("SkillCooldownScale", 1.0)),
                ),
            ),
        ),
        1.0,
    )
    if raw_cd_scale > 500.0:
        raw_cd_scale = raw_cd_scale / PERMYRIAD
    skill_cooldown_scale = 0.0 if no_cooldown else max(0.0, raw_cd_scale)
    cooldown_reduction_pct = max(
        0.0,
        min(
            100.0,
            _safe_float(ovr.get("cooldown_reduction_pct", mech_src.get("cooldown_reduction_pct")), 0.0),
        ),
    )

    skill_cost_scale = max(
        0.0,
        _safe_float(
            ovr.get(
                "skill_cost_scale",
                ovr.get(
                    "energy_cost_scale",
                    mech_src.get("skill_cost_scale", mech_src.get("SkillCostScale", mech_src.get("energy_cost_scale"))),
                ),
            ),
            1.0,
        ),
    )
    crit_force_mode = max(
        0,
        min(
            3,
            _safe_int(ovr.get("crit_force_mode", mech_src.get("crit_force_mode", mech_src.get("CritForceMode"))), 0),
        ),
    )
    damage_cap_limit = max(
        0,
        _safe_int(
            ovr.get("damage_cap_limit", mech_src.get("damage_cap_limit", mech_src.get("DamageCapLimit"))),
            0,
        ),
    )
    super_armor_infinite = bool(
        ovr.get("super_armor_infinite", mech_src.get("super_armor_infinite", mech_src.get("SuperArmorInfinite", False)))
    )
    invincible_mode = bool(
        ovr.get("invincible_mode", mech_src.get("invincible_mode", mech_src.get("InvincibleMode", False)))
    )
    gravity_scale = _safe_float(ovr.get("gravity_scale", mech_src.get("gravity_scale", mech_src.get("GravityScale"))), 1.0)
    jump_z_velocity = _safe_float(ovr.get("jump_z_velocity", mech_src.get("jump_z_velocity", mech_src.get("JumpZVelocity"))), 480.0)

    stagger_efficiency_scale = max(
        0.01,
        _safe_float(ovr.get("stagger_efficiency_scale", mech_src.get("stagger_efficiency_scale", mech_src.get("StaggerScale"))), 1.0),
    )
    shield_scale = max(
        0.0,
        _safe_float(ovr.get("shield_scale", mech_src.get("shield_scale", mech_src.get("ShieldScale"))), 1.0),
    )
    global_damage_scale = max(
        0.0,
        _safe_float(ovr.get("global_damage_scale", mech_src.get("global_damage_scale", mech_src.get("GlobalDamageScale"))), 1.0),
    )

    tier2_super_crit_pct = max(
        0.0,
        _safe_float(
            ovr.get("tier2_super_crit_pct", mech_src.get("tier2_super_crit_pct", table_multi_crit.get("tier2_super_crit_pct"))),
            0.0,
        ),
    )
    tier3_ultra_crit_pct = max(
        0.0,
        _safe_float(
            ovr.get("tier3_ultra_crit_pct", mech_src.get("tier3_ultra_crit_pct", table_multi_crit.get("tier3_ultra_crit_pct"))),
            0.0,
        ),
    )
    tier2_crit_mult_override = _safe_float(
        ovr.get("tier2_crit_mult", mech_src.get("tier2_crit_mult", table_multi_crit.get("tier2_crit_mult"))),
        0.0,
    )
    tier3_crit_mult_override = _safe_float(
        ovr.get("tier3_crit_mult", mech_src.get("tier3_crit_mult", table_multi_crit.get("tier3_crit_mult"))),
        0.0,
    )

    # Aggregate element/weapon additive damage bonus
    elem_add_ids = (125, 127, 129, 131, 133, 135, 137, 139, 141, 143, 145, 147)
    best_elem_add_pct = max((attr_values.get(i, 0.0) / 100.0 for i in elem_add_ids), default=0.0)
    elem_extra_ids = (281, 282, 283, 284, 285, 286, 287)
    best_elem_extra_pct = max((attr_values.get(i, 0.0) / 100.0 for i in elem_extra_ids), default=0.0)

    if "element_spec_pct" in ovr and ovr["element_spec_pct"] is not None:
        element_spec_pct = _safe_float(ovr["element_spec_pct"], 0.0)
    else:
        spec_vals = [attr_values.get(i, 0.0) for i in range(8, 27)] + [attr_values.get(265, 0.0)]
        max_spec = max(spec_vals, default=0.0)
        element_spec_pct = (max_spec / 100.0) + best_elem_add_pct

    skill_bonuses_by_type: Dict[str, Dict[str, float]] = {
        "basic": {
            "multi_pct": max(1.0, attr_values.get(274, 10000.0) / 100.0),
            "add_pct": (attr_values.get(109, 0.0) + attr_values.get(149, 0.0)) / 100.0,
            "add_flat": attr_values.get(110, 0.0),
            "extra_pct": attr_values.get(288, 0.0) / 100.0,
        },
        "charged": {
            "multi_pct": max(1.0, attr_values.get(275, 10000.0) / 100.0),
            "add_pct": (attr_values.get(111, 0.0) + attr_values.get(151, 0.0)) / 100.0,
            "add_flat": attr_values.get(112, 0.0),
            "extra_pct": attr_values.get(289, 0.0) / 100.0,
        },
        "strafe": {
            "multi_pct": max(1.0, attr_values.get(274, 10000.0) / 100.0),
            "add_pct": (attr_values.get(113, 0.0) + attr_values.get(153, 0.0)) / 100.0,
            "add_flat": attr_values.get(114, 0.0),
            "extra_pct": attr_values.get(288, 0.0) / 100.0,
        },
        "self_skill": {
            "multi_pct": max(1.0, attr_values.get(276, 10000.0) / 100.0),
            "add_pct": (attr_values.get(121, 0.0) + attr_values.get(165, 0.0)) / 100.0,
            "add_flat": attr_values.get(122, 0.0),
            "extra_pct": attr_values.get(290, 0.0) / 100.0,
        },
        "execution": {
            "multi_pct": max(1.0, attr_values.get(277, 10000.0) / 100.0),
            "add_pct": (attr_values.get(115, 0.0) + attr_values.get(155, 0.0)) / 100.0,
            "add_flat": attr_values.get(116, 0.0),
            "extra_pct": attr_values.get(291, 0.0) / 100.0,
        },
        "ultimate": {
            "multi_pct": max(1.0, attr_values.get(278, 10000.0) / 100.0),
            "add_pct": (attr_values.get(117, 0.0) + attr_values.get(157, 0.0)) / 100.0,
            "add_flat": attr_values.get(118, 0.0),
            "extra_pct": attr_values.get(292, 0.0) / 100.0,
        },
        "chain": {
            "multi_pct": max(1.0, attr_values.get(279, 10000.0) / 100.0),
            "add_pct": (attr_values.get(119, 0.0) + attr_values.get(163, 0.0)) / 100.0,
            "add_flat": attr_values.get(120, 0.0),
            "extra_pct": attr_values.get(293, 0.0) / 100.0,
        },
        "counter": {
            "multi_pct": max(1.0, attr_values.get(258, 10000.0) / 100.0),
            "add_pct": attr_values.get(252, 0.0) / 100.0,
            "add_flat": 0.0,
            "extra_pct": 0.0,
        },
    }

    # Normalize Skill Rows (supports both Bridge `get_tables()['skill_rows']` FSPSkillDataRowLayout and high-level rows)
    raw_skills = (
        src.get("skill_rows")
        or tbl.get("skill_rows")
        or tbl.get("skills")
        or tbl.get("skill_table")
    )
    skill_rows: List[Dict[str, Any]] = []
    if isinstance(raw_skills, list) and len(raw_skills) > 0:
        for idx, r in enumerate(raw_skills):
            if not isinstance(r, dict):
                continue
            sid = str(r.get("skill_id", r.get("id", f"skill_{idx + 1}")))
            sname = str(r.get("name", r.get("label", sid)))
            stype = _infer_skill_type(str(r.get("type", r.get("skill_type", ""))), sid, sname)

            if "motion_rate_perm" in r and r["motion_rate_perm"] is not None:
                m_pct = max(0.0, _safe_float(r["motion_rate_perm"]) / 100.0)
            else:
                m_pct = _safe_float(
                    r.get("motion_pct", r.get("damage_ratio_pct", r.get("ratio_pct", r.get("multiplier_pct", 200.0)))),
                    200.0,
                )
                if r.get("permyriad") and m_pct > 1000.0:
                    m_pct = m_pct / 100.0

            hits = max(1, _safe_int(r.get("hit_count", r.get("hits", 1)), 1))

            if "cooldown_ms" in r and r["cooldown_ms"] is not None:
                cd_sec = max(0.0, _safe_float(r["cooldown_ms"]) / 1000.0)
            else:
                cd_sec = max(0.0, _safe_float(r.get("cd_sec", r.get("cooldown", r.get("cooldown_sec", 0.0))), 0.0))

            if "stagger_rate_perm" in r and r["stagger_rate_perm"] is not None:
                stagger_v = max(0.0, _safe_float(r["stagger_rate_perm"]) / 100.0)
            else:
                stagger_v = max(0.0, _safe_float(r.get("stagger", r.get("stun_value", r.get("stagger_value", 80.0))), 80.0))

            energy_cost = max(0, _safe_int(r.get("energy_cost", 0), 0))
            default_frames = 120.0 if stype == "basic" else (75.0 if stype == "ultimate" else 42.0)
            frames_v = max(
                6.0,
                _safe_float(r.get("frames_60fps", r.get("cast_frames", r.get("duration_frames", default_frames))), default_frames),
            )
            skill_rows.append(
                {
                    "id": sid,
                    "name": sname,
                    "type": stype,
                    "motion_pct": m_pct,
                    "hits": hits,
                    "cd_sec": cd_sec,
                    "stagger": stagger_v,
                    "energy_cost": energy_cost,
                    "frames_60fps": frames_v,
                }
            )
    else:
        skill_rows = [dict(r) for r in DEFAULT_SKILL_ROTATION]

    base_skill_cd_sec = _safe_float(ovr.get("base_skill_cd_sec"), -1.0)
    if base_skill_cd_sec < 0.0:
        active_cds = [r["cd_sec"] for r in skill_rows if r["type"] == "self_skill" and r["cd_sec"] > 0.0]
        if not active_cds:
            active_cds = [r["cd_sec"] for r in skill_rows if r["cd_sec"] > 0.0]
        base_skill_cd_sec = active_cds[0] if active_cds else 10.0

    # Derive reference basic single-hit motion_pct if basic skill row was customized in get_tables
    ref_motion_pct = _safe_float(ovr.get("skill_motion_pct"), -1.0)
    if ref_motion_pct <= 0.0:
        basic_rows = [r for r in skill_rows if r["type"] == "basic" and r["id"] == "Skill_1001_Basic"]
        if basic_rows and "skill_rows" in (src if "skill_rows" in src else tbl):
            # In Bridge get_tables, Skill_1001_Basic default motion_rate_perm=10000 (100.0% reference)
            ref_motion_pct = max(1.0, basic_rows[0]["motion_pct"])
        else:
            ref_motion_pct = 100.0

    combat = {
        "max_hp": max(1.0, attr_values.get(1, 25000.0)),
        "hp": max(0.0, attr_values.get(2, attr_values.get(1, 25000.0))),
        "level": max(1, _safe_int(attr_values.get(6, 80), 80)),
        "atk": max(0.0, attr_values.get(7, 2400.0)),
        "def": max(0.0, attr_values.get(29, 950.0)),
        "skill_motion_pct": ref_motion_pct,
        "skill_multi_rate_pct": max(1.0, attr_values.get(274, 10000.0) / 100.0),
        "damage_add_rate_pct": (attr_values.get(123, 0.0) + attr_values.get(27, 0.0)) / 100.0,
        "element_spec_pct": element_spec_pct,
        "damage_extra_rate_pct": (attr_values.get(280, 0.0) / 100.0) + best_elem_extra_pct,
        "final_damage_rate_pct": attr_values.get(159, 0.0) / 100.0,
        "final_damage_flat": attr_values.get(161, 0.0),
        "crit_chance_pct": max(0.0, attr_values.get(101, 2500.0) / 100.0),
        "crit_damage_pct": max(100.0, attr_values.get(102, 15000.0) / 100.0),
        "tier2_super_crit_pct": tier2_super_crit_pct,
        "tier3_ultra_crit_pct": tier3_ultra_crit_pct,
        "tier2_crit_mult_override": tier2_crit_mult_override,
        "tier3_crit_mult_override": tier3_crit_mult_override,
        "ignore_def_pct": max(0.0, min(100.0, attr_values.get(105, 0.0) / 100.0)),
        "total_shield_base": max(
            0.0,
            attr_values.get(180, 0.0) + attr_values.get(181, 0.0) + attr_values.get(182, 0.0),
        ),
        "shield_add_rate_pct": attr_values.get(186, 0.0) / 100.0,
        "shield_effect_scale_pct": max(0.0, attr_values.get(192, 10000.0) / 100.0),
        "def_damage_sub_pct": min(95.0, attr_values.get(124, 0.0) / 100.0),
        "def_damage_less_pct": min(95.0, attr_values.get(294, 0.0) / 100.0),
        "def_final_sub_pct": min(95.0, attr_values.get(160, 0.0) / 100.0),
        "stun_add_rate_pct": attr_values.get(200, 0.0) / 100.0,
        "stun_vuln_pct": attr_values.get(204, 0.0) / 100.0,
        "stagger_add_rate_pct": attr_values.get(248, 0.0) / 100.0,
        "def_constant": max(100.0, _safe_float(ovr.get("def_constant"), DEF_CONSTANT_DEFAULT)),
        "base_stagger_per_hit": max(1.0, _safe_float(ovr.get("base_stagger_per_hit"), 25.0)),
        "skill_bonuses_by_type": skill_bonuses_by_type,
    }

    speed = {
        "global_time_dilation": global_time_dilation,
        "custom_time_dilation": custom_time_dilation,
        "max_walk_speed": max_walk_speed,
        "move_speed_ratio_pct": max(1.0, attr_values.get(96, 10000.0) / 100.0),
        "attack_speed_pct": max(5.0, attr_values.get(172, 10000.0) / 100.0),
        "base_hits_per_sec": base_hits_per_sec,
        "base_attack_frames_60fps": base_attack_frames_60fps,
        "base_skill_cd_sec": base_skill_cd_sec,
        "skill_cooldown_scale": skill_cooldown_scale,
        "cooldown_reduction_pct": cooldown_reduction_pct,
        "ult_time_dilation_pct": max(1.0, attr_values.get(221, 10000.0) / 100.0),
    }

    mechanics = {
        "skill_cooldown_scale": skill_cooldown_scale,
        "skill_cost_scale": skill_cost_scale,
        "no_cooldown": no_cooldown,
        "crit_force_mode": crit_force_mode,
        "damage_cap_limit": damage_cap_limit,
        "super_armor_infinite": super_armor_infinite,
        "invincible_mode": invincible_mode,
        "gravity_scale": gravity_scale,
        "jump_z_velocity": jump_z_velocity,
        "stagger_efficiency_scale": stagger_efficiency_scale,
        "shield_scale": shield_scale,
        "global_damage_scale": global_damage_scale,
        "tier2_super_crit_pct": tier2_super_crit_pct,
        "tier3_ultra_crit_pct": tier3_ultra_crit_pct,
    }

    return {
        "plan_name": plan_name,
        "combat": combat,
        "speed": speed,
        "mechanics": mechanics,
        "drop_rates": drop_rates,
        "skill_rows": skill_rows,
        "attr_values": attr_values,
        "explicit_attr_ids": sorted(explicit_aids),
    }


# ============================================================================
# 4. Exact Renewal-Pity & Affix Probability Core (Shared by A/B & Monte-Carlo)
# ============================================================================
def _build_pity_hazard_and_pmf(
    p_base: float,
    pity_count: int,
    soft_pity_start: int,
) -> Tuple[List[float], List[float], List[float], float]:
    """
    Builds 1-indexed roll hazard rates P_leg(k), exact first-hit PMF f(k),
    cumulative CDF F(k), and exact expected rolls per Legendary E[Rolls].
    """
    p_b = min(1.0, max(0.0, p_base))
    if p_b <= 0.0 and pity_count <= 0:
        return [], [], [], 0.0

    if p_b >= 1.0 or pity_count == 1:
        return [1.0], [1.0], [1.0], 1.0

    if pity_count > 0:
        max_rolls = pity_count
    else:
        max_rolls = min(5000, max(60, int(math.ceil(26.0 / max(1e-5, p_b)))))

    hazards: List[float] = []
    pmf: List[float] = []
    cdf: List[float] = []
    survival = 1.0
    cum = 0.0
    expected_rolls = 0.0

    has_soft = (pity_count > 0) and (0 < soft_pity_start < pity_count)
    soft_span = float(pity_count - soft_pity_start + 1) if has_soft else 1.0

    for k in range(1, max_rolls + 1):
        if pity_count > 0 and k >= pity_count:
            h = 1.0
        elif has_soft and k >= soft_pity_start:
            step_ratio = (k - soft_pity_start + 1) / soft_span
            h = min(1.0, p_b + (1.0 - p_b) * step_ratio * 0.55)
        else:
            h = p_b

        f_k = survival * h
        survival *= (1.0 - h)
        cum += f_k
        expected_rolls += k * f_k

        hazards.append(h)
        pmf.append(f_k)
        cdf.append(min(1.0, cum))
        if survival <= 1e-13:
            break

    if survival > 1e-13 and p_b > 0.0:
        tail_mean = max_rolls + (1.0 / p_b)
        expected_rolls += survival * tail_mean
        pmf[-1] += survival
        cdf[-1] = 1.0
    elif cdf:
        cdf[-1] = 1.0

    return hazards, pmf, cdf, expected_rolls


def _compute_exact_affix_probabilities(affix_weights: Dict[str, Any], slots: int = 4) -> Dict[str, float]:
    """
    Computes exact probabilities of rolling Double-Crit (CritRate + CritDmg)
    and God-Roll (CritRate + CritDmg + ATK_Multi) when drawing `slots` distinct
    sub-affixes without replacement from the weighted affix pool.
    """
    w = {str(k): max(0.0, _safe_float(v, 0.0)) for k, v in (affix_weights or {}).items()}
    pool: List[Tuple[str, float]] = []

    if "crit_rate" in w or "crit_dmg" in w:
        pool.append(("crit_rate", w.get("crit_rate", 0.0)))
        pool.append(("crit_dmg", w.get("crit_dmg", 0.0)))
    else:
        cw = w.get("crit", 0.0)
        pool.append(("crit_rate", cw * 0.5))
        pool.append(("crit_dmg", cw * 0.5))

    pool.append(("atk_multi", w.get("atk_multi", 0.0)))
    pool.append(("speed", w.get("speed", 0.0)))
    pool.append(("element", w.get("element", 0.0)))

    if "def" in w or "hp" in w:
        pool.append(("def", w.get("def", 0.0)))
        pool.append(("hp", w.get("hp", 0.0)))
    else:
        dhw = w.get("def_hp", 0.0)
        pool.append(("def", dhw * 0.5))
        pool.append(("hp", dhw * 0.5))

    known_keys = {"crit", "crit_rate", "crit_dmg", "atk_multi", "speed", "element", "def_hp", "def", "hp"}
    for extra_k, extra_v in w.items():
        if extra_k not in known_keys and extra_v > 0.0:
            pool.append((extra_k, extra_v))

    active = [(name, wt) for name, wt in pool if wt > 0.0]
    total_w = sum(wt for _, wt in active)
    if total_w <= 0.0:
        return {"double_crit_prob": 0.0, "god_roll_prob": 0.0}

    n_active = len(active)
    draw_k = min(slots, n_active)
    names = [nm for nm, _ in active]
    weights = [wt for _, wt in active]

    idx_cr = names.index("crit_rate") if "crit_rate" in names else -1
    idx_cd = names.index("crit_dmg") if "crit_dmg" in names else -1
    idx_am = names.index("atk_multi") if "atk_multi" in names else -1

    if idx_cr < 0 or idx_cd < 0:
        return {"double_crit_prob": 0.0, "god_roll_prob": 0.0}

    cr_bit = 1 << idx_cr
    cd_bit = 1 << idx_cd
    dc_mask = cr_bit | cd_bit
    god_mask = (dc_mask | (1 << idx_am)) if idx_am >= 0 else -1

    double_crit_prob = 0.0
    god_roll_prob = 0.0

    def _dfs(depth: int, used_mask: int, rem_weight: float, path_prob: float) -> None:
        nonlocal double_crit_prob, god_roll_prob
        if depth == draw_k or rem_weight <= 1e-12:
            if (used_mask & dc_mask) == dc_mask:
                double_crit_prob += path_prob
                if god_mask != -1 and (used_mask & god_mask) == god_mask:
                    god_roll_prob += path_prob
            return
        for i in range(n_active):
            bit = 1 << i
            if not (used_mask & bit):
                wi = weights[i]
                _dfs(depth + 1, used_mask | bit, rem_weight - wi, path_prob * (wi / rem_weight))

    _dfs(0, 0, total_w, 1.0)
    return {
        "double_crit_prob": min(1.0, max(0.0, double_crit_prob)),
        "god_roll_prob": min(1.0, max(0.0, god_roll_prob)),
    }


def _resolve_hit_tier_distribution(
    crit_chance_pct: float,
    crit_damage_pct: float,
    tier2_super_crit_pct: float = 0.0,
    tier3_ultra_crit_pct: float = 0.0,
    tier2_crit_mult_override: float = 0.0,
    tier3_crit_mult_override: float = 0.0,
    crit_force_mode: int = 0,
    allow_overflow_conversion: bool = True,
) -> Dict[str, float]:
    """
    Computes hit-tier probabilities (Normal, Tier-1 Crit, Tier-2 Super Crit, Tier-3 Ultra Crit)
    and average critical damage multiplier, honoring ESPCritForceMode (0..3).
    """
    c_raw = max(0.0, crit_chance_pct)
    t2_raw = max(0.0, tier2_super_crit_pct)
    t3_raw = max(0.0, tier3_ultra_crit_pct)

    if allow_overflow_conversion and c_raw > 100.0:
        if c_raw > 200.0:
            t3_raw += (c_raw - 200.0)
            t2_raw += 100.0
        else:
            t2_raw += (c_raw - 100.0)

    if crit_force_mode == 2:  # ForceNoCrit
        p0, p1, p2, p3 = 1.0, 0.0, 0.0, 0.0
    elif crit_force_mode == 3:  # ForceSuperCrit
        p3 = min(1.0, max(0.15, t3_raw / 100.0))
        p2 = max(0.0, 1.0 - p3)
        p1, p0 = 0.0, 0.0
    elif crit_force_mode == 1:  # ForceCrit (100% at least Tier-1 Crit)
        p3 = min(1.0, t3_raw / 100.0)
        p2 = min(1.0 - p3, t2_raw / 100.0)
        p1 = max(0.0, 1.0 - p2 - p3)
        p0 = 0.0
    else:  # Normal (0)
        p3 = min(1.0, t3_raw / 100.0)
        p2 = min(1.0 - p3, t2_raw / 100.0)
        p1 = min(1.0 - p3 - p2, min(100.0, c_raw) / 100.0)
        p0 = max(0.0, 1.0 - p1 - p2 - p3)

    crit_mult = max(1.0, crit_damage_pct / 100.0)
    bonus = crit_mult - 1.0
    m0 = 1.0
    m1 = crit_mult
    m2 = tier2_crit_mult_override if tier2_crit_mult_override >= 1.0 else (1.0 + 2.0 * bonus)
    m3 = tier3_crit_mult_override if tier3_crit_mult_override >= 1.0 else (1.0 + 3.0 * bonus)

    avg_mult = p0 * m0 + p1 * m1 + p2 * m2 + p3 * m3
    return {
        "p0": p0,
        "p1": p1,
        "p2": p2,
        "p3": p3,
        "m0": m0,
        "m1": m1,
        "m2": m2,
        "m3": m3,
        "normal_hit_pct": round(p0 * 100.0, 2),
        "tier1_crit_pct": round(p1 * 100.0, 2),
        "tier2_super_crit_pct": round(p2 * 100.0, 2),
        "tier3_ultra_crit_pct": round(p3 * 100.0, 2),
        "average_crit_multiplier": round(avg_mult, 4),
    }


# ============================================================================
# 5. Single Plan Evaluation & A/B Comparison Engine
# ============================================================================
def _evaluate_single_plan(norm: Dict[str, Any], target: Dict[str, Any]) -> Dict[str, Any]:
    c = norm["combat"]
    s = norm["speed"]
    m = norm["mechanics"]
    d = norm["drop_rates"]
    skills = norm["skill_rows"]

    target_hp = max(1.0, _safe_float(target.get("hp"), 12500000.0))
    target_def = max(0.0, _safe_float(target.get("def"), 1800.0))
    target_res_pct = max(-200.0, min(95.0, _safe_float(target.get("res_pct"), 20.0)))
    target_dmg_sub_pct = max(-200.0, min(95.0, _safe_float(target.get("dmg_sub_pct"), 10.0)))
    target_stun_max = max(1.0, _safe_float(target.get("stun_max"), 2400.0))

    # --- Mitigation & Shared Zones ---
    def_const = c["def_constant"]
    eff_target_def = target_def * (1.0 - c["ignore_def_pct"] / 100.0)
    z_def = def_const / (def_const + eff_target_def)
    z_res = (1.0 - target_res_pct / 100.0) * (1.0 - target_dmg_sub_pct / 100.0)
    z_stun = max(0.0, 1.0 + c["stun_vuln_pct"] / 100.0)
    z_final = max(0.0, 1.0 + c["final_damage_rate_pct"] / 100.0) * m["global_damage_scale"]

    crit_info = _resolve_hit_tier_distribution(
        crit_chance_pct=c["crit_chance_pct"],
        crit_damage_pct=c["crit_damage_pct"],
        tier2_super_crit_pct=c["tier2_super_crit_pct"],
        tier3_ultra_crit_pct=c["tier3_ultra_crit_pct"],
        tier2_crit_mult_override=c["tier2_crit_mult_override"],
        tier3_crit_mult_override=c["tier3_crit_mult_override"],
        crit_force_mode=m["crit_force_mode"],
        allow_overflow_conversion=True,
    )
    expected_super_crit_mult = (
        crit_info["p0"] * crit_info["m0"]
        + crit_info["p1"] * crit_info["m1"]
        + crit_info["p2"] * crit_info["m2"]
        + crit_info["p3"] * crit_info["m3"]
    )

    dmg_cap = float(m["damage_cap_limit"]) if m["damage_cap_limit"] > 0 else 0.0

    def _cap_hit(v: float, hits: int = 1) -> float:
        if dmg_cap > 0.0:
            return min(v, dmg_cap * max(1, hits))
        return v

    # --- Single Reference Hit ---
    basic_bonus = c["skill_bonuses_by_type"]["basic"]
    z_motion = c["skill_motion_pct"] / 100.0
    z_skill_multi = c["skill_multi_rate_pct"] / 100.0
    z_add = max(0.0, 1.0 + (c["damage_add_rate_pct"] + c["element_spec_pct"] + basic_bonus["add_pct"]) / 100.0)
    z_extra = max(0.0, 1.0 + (c["damage_extra_rate_pct"] + basic_bonus["extra_pct"]) / 100.0)
    flat_hit = c["final_damage_flat"] + basic_bonus["add_flat"]

    core_before_crit = c["atk"] * z_motion * z_skill_multi * z_add * z_extra * z_final * z_def * z_res * z_stun
    non_crit_damage = _cap_hit(max(0.0, core_before_crit + flat_hit), 1)
    crit_damage = _cap_hit(max(0.0, core_before_crit * crit_info["m1"] + flat_hit), 1)
    super_crit_expected_damage = (
        crit_info["p0"] * _cap_hit(max(0.0, core_before_crit * crit_info["m0"] + flat_hit), 1)
        + crit_info["p1"] * _cap_hit(max(0.0, core_before_crit * crit_info["m1"] + flat_hit), 1)
        + crit_info["p2"] * _cap_hit(max(0.0, core_before_crit * crit_info["m2"] + flat_hit), 1)
        + crit_info["p3"] * _cap_hit(max(0.0, core_before_crit * crit_info["m3"] + flat_hit), 1)
    )

    # --- Speed & 60fps Frame Timing ---
    action_speed_factor = max(0.05, (s["attack_speed_pct"] / 100.0) * s["custom_time_dilation"])
    game_time_aps = s["base_hits_per_sec"] * action_speed_factor
    effective_aps = game_time_aps * s["global_time_dilation"]
    basic_attack_frames_60fps = max(1.0, s["base_attack_frames_60fps"] / action_speed_factor)
    cd_scale_eff = s["skill_cooldown_scale"] * max(0.0, 1.0 - s["cooldown_reduction_pct"] / 100.0)
    actual_skill_cd_sec = max(0.0, s["base_skill_cd_sec"] * cd_scale_eff)
    move_speed_cms = s["max_walk_speed"] * (s["move_speed_ratio_pct"] / 100.0) * s["custom_time_dilation"]

    # --- Burst Rotation Damage & Cooldown-Amortized DPS ---
    basic_sustained_dps = super_crit_expected_damage * game_time_aps
    burst_rotation_damage = 0.0
    cooldown_net_dps_bonus = 0.0
    cooldown_net_stagger_bonus = 0.0

    stagger_mult = (
        max(0.0, 1.0 + (c["stagger_add_rate_pct"] + c["stun_add_rate_pct"]) / 100.0)
        * m["stagger_efficiency_scale"]
    )
    basic_stagger_per_sec = c["base_stagger_per_hit"] * game_time_aps * stagger_mult

    # Zero-cost skills slightly shorten ultimate charge wait when skill_cost_scale < 1.0
    cost_freq_boost = 1.0 + max(0.0, (1.0 - min(1.0, m["skill_cost_scale"])) * 0.25)

    for sk in skills:
        stype = sk["type"]
        sb = c["skill_bonuses_by_type"].get(stype, basic_bonus)
        sk_motion = sk["motion_pct"] / 100.0
        sk_multi = sb["multi_pct"] / 100.0
        sk_add = max(0.0, 1.0 + (c["damage_add_rate_pct"] + c["element_spec_pct"] + sb["add_pct"]) / 100.0)
        sk_extra = max(0.0, 1.0 + (c["damage_extra_rate_pct"] + sb["extra_pct"]) / 100.0)
        sk_flat = (c["final_damage_flat"] + sb["add_flat"]) * sk["hits"]

        sk_core = c["atk"] * sk_motion * sk_multi * sk_add * sk_extra * z_final * z_def * z_res * z_stun
        sk_expected_dmg = _cap_hit(max(0.0, sk_core * expected_super_crit_mult + sk_flat), sk["hits"])
        burst_rotation_damage += sk_expected_dmg

        if sk["cd_sec"] > 0.0:
            cast_sec = (sk["frames_60fps"] / FPS_BASELINE) / action_speed_factor
            cd_after_cost = (sk["cd_sec"] * cd_scale_eff) / (cost_freq_boost if sk.get("energy_cost", 0) > 0 else 1.0)
            eff_interval = max(cast_sec, cd_after_cost)
            net_dmg = max(0.0, sk_expected_dmg - basic_sustained_dps * cast_sec)
            cooldown_net_dps_bonus += net_dmg / max(0.05, eff_interval)

            sk_stagger = sk["stagger"] * stagger_mult
            net_stg = max(0.0, sk_stagger - basic_stagger_per_sec * cast_sec)
            cooldown_net_stagger_bonus += net_stg / max(0.05, eff_interval)

    game_time_dps = basic_sustained_dps + cooldown_net_dps_bonus
    real_time_dps = game_time_dps * s["global_time_dilation"]

    ttk_seconds = (target_hp / game_time_dps) if game_time_dps > 1e-6 else 999999.0
    real_time_ttk_seconds = (target_hp / real_time_dps) if real_time_dps > 1e-6 else 999999.0

    # --- Survivability & EHP ---
    max_hp = c["max_hp"]
    total_shield = (
        c["total_shield_base"]
        * max(0.0, 1.0 + c["shield_add_rate_pct"] / 100.0)
        * (c["shield_effect_scale_pct"] / 100.0)
        * m["shield_scale"]
    )
    def_mitigation_ratio = c["def"] / (def_const + c["def"]) if (def_const + c["def"]) > 0 else 0.0
    def_mitigation_pct = 100.0 if m["invincible_mode"] else (def_mitigation_ratio * 100.0)

    if m["invincible_mode"]:
        effective_hp = 999999999.0
    else:
        incoming_factor = (
            (def_const / (def_const + c["def"]))
            * max(0.05, 1.0 - c["def_damage_sub_pct"] / 100.0)
            * max(0.05, 1.0 - c["def_damage_less_pct"] / 100.0)
            * max(0.05, 1.0 - c["def_final_sub_pct"] / 100.0)
        )
        effective_hp = (max_hp + total_shield) / max(1e-6, incoming_factor)

    # --- Stagger & Time-To-Stun ---
    stagger_per_sec = basic_stagger_per_sec + cooldown_net_stagger_bonus
    time_to_stun_sec = (target_stun_max / stagger_per_sec) if stagger_per_sec > 1e-6 else 999999.0

    # --- Drop & Loot Economy ---
    p_base = min(1.0, max(0.0, (d["legendary_prob_pct"] / 100.0) * d["global_drop_mult"]))
    _, _, roll_cdf, expected_rolls = _build_pity_hazard_and_pmf(
        p_base=p_base,
        pity_count=d["pity_count"],
        soft_pity_start=d["soft_pity_start"],
    )
    drop_cnt_mult = max(0.01, d["drop_count_mult"])

    if expected_rolls > 0.0:
        consolidated_roll_prob = 1.0 / expected_rolls
        n_fl = int(drop_cnt_mult)
        frac = drop_cnt_mult - n_fl
        no_leg_n = (1.0 - consolidated_roll_prob) ** n_fl
        no_leg_kill = (1.0 - frac) * no_leg_n + frac * no_leg_n * (1.0 - consolidated_roll_prob)
        effective_legendary_rate_pct = (1.0 - no_leg_kill) * 100.0
        expected_kills_per_legendary = expected_rolls / drop_cnt_mult

        p90_rolls = len(roll_cdf)
        for idx_r, cdf_v in enumerate(roll_cdf):
            if cdf_v >= 0.90 - 1e-12:
                p90_rolls = idx_r + 1
                break
        p90_kills_for_legendary = float(max(1, int(math.ceil(p90_rolls / drop_cnt_mult))))
    else:
        effective_legendary_rate_pct = 0.0
        expected_kills_per_legendary = 999999.0
        p90_kills_for_legendary = 999999.0

    affix_probs = _compute_exact_affix_probabilities(d["affix_weights"], slots=4)
    double_crit_god_roll_pct = affix_probs["double_crit_prob"] * 100.0
    triple_god_roll_pct = affix_probs["god_roll_prob"] * 100.0

    offense = {
        "non_crit_damage": round(non_crit_damage, 2),
        "crit_damage": round(crit_damage, 2),
        "super_crit_expected_damage": round(super_crit_expected_damage, 2),
        "burst_rotation_damage": round(burst_rotation_damage, 2),
        "basic_sustained_dps": round(basic_sustained_dps, 2),
        "game_time_dps": round(game_time_dps, 2),
        "real_time_dps": round(real_time_dps, 2),
        "ttk_seconds": round(ttk_seconds, 2),
        "real_time_ttk_seconds": round(real_time_ttk_seconds, 2),
    }
    survivability = {
        "max_hp": round(max_hp, 2),
        "total_shield": round(total_shield, 2),
        "def_mitigation_pct": round(def_mitigation_pct, 2),
        "effective_hp": round(effective_hp, 2),
    }
    speed_and_frames = {
        "effective_aps": round(effective_aps, 3),
        "game_time_aps": round(game_time_aps, 3),
        "basic_attack_frames_60fps": round(basic_attack_frames_60fps, 2),
        "actual_skill_cd_sec": round(actual_skill_cd_sec, 2),
        "move_speed_cms": round(move_speed_cms, 2),
    }
    stagger_and_stun = {
        "stagger_per_sec": round(stagger_per_sec, 2),
        "time_to_stun_sec": round(time_to_stun_sec, 2),
    }
    drop_and_loot = {
        "effective_legendary_rate_pct": round(effective_legendary_rate_pct, 2),
        "expected_kills_per_legendary": round(expected_kills_per_legendary, 2),
        "p90_kills_for_legendary": round(p90_kills_for_legendary, 2),
        "double_crit_god_roll_pct": round(double_crit_god_roll_pct, 2),
        "double_crit_plus_multi_pct": round(triple_god_roll_pct, 2),
    }

    flat_metrics = {
        **offense,
        **survivability,
        **speed_and_frames,
        **stagger_and_stun,
        **drop_and_loot,
    }

    return {
        "plan_name": norm["plan_name"],
        "offense": offense,
        "survivability": survivability,
        "speed_and_frames": speed_and_frames,
        "stagger_and_stun": stagger_and_stun,
        "drop_and_loot": drop_and_loot,
        "metrics": flat_metrics,
    }


_METRIC_SPECS: Dict[str, List[Tuple[str, str, str, str]]] = {
    "offense": [
        ("non_crit_damage", "未暴击单段伤害", "", "higher"),
        ("crit_damage", "暴击单段伤害", "", "higher"),
        ("super_crit_expected_damage", "含二阶/三阶超暴期望单段伤害", "", "higher"),
        ("burst_rotation_damage", "技能完整一套循环总伤害", "", "higher"),
        ("game_time_dps", "游戏内有效 DPS", "/s", "higher"),
        ("real_time_dps", "现实流速 DPS", "/s", "higher"),
        ("ttk_seconds", "击杀目标所需时间 TTK (游戏内)", "s", "lower"),
        ("real_time_ttk_seconds", "击杀目标所需时间 TTK (现实流速)", "s", "lower"),
    ],
    "survivability": [
        ("max_hp", "最大生命值 MAXHP", "", "higher"),
        ("total_shield", "护盾总量", "", "higher"),
        ("def_mitigation_pct", "防御减伤率", "%", "higher"),
        ("effective_hp", "有效生命值 EHP", "", "higher"),
    ],
    "speed_and_frames": [
        ("effective_aps", "有效每秒攻击次数 APS", "/s", "higher"),
        ("basic_attack_frames_60fps", "普攻单段动作帧数 (@60fps)", "帧", "lower"),
        ("actual_skill_cd_sec", "技能实际冷却秒数 (含CD缩放)", "s", "lower"),
        ("move_speed_cms", "移动速度", "cm/s", "higher"),
    ],
    "stagger_and_stun": [
        ("stagger_per_sec", "每秒削韧效率", "/s", "higher"),
        ("time_to_stun_sec", "打满 Boss 失衡槽所需时间", "s", "lower"),
    ],
    "drop_and_loot": [
        ("effective_legendary_rate_pct", "金色传说单次综合爆率", "%", "higher"),
        ("expected_kills_per_legendary", "期望出金击杀次数 E[Kills]", "次", "lower"),
        ("p90_kills_for_legendary", "90% 玩家出金所需次数 P90", "次", "lower"),
        ("double_crit_god_roll_pct", "双暴极品词条命中率", "%", "higher"),
    ],
}


def _format_attr_value(aid: int, raw_v: float) -> str:
    if _is_permyriad_attr(aid):
        return f"{raw_v / 100.0:.2f}%"
    if abs(raw_v - round(raw_v)) < 1e-6:
        return f"{int(round(raw_v)):,}"
    return f"{raw_v:,.2f}"


_CRIT_FORCE_LABELS = {
    0: "正常概率 (Normal)",
    1: "强制必暴 (ForceCrit)",
    2: "强制白字 (ForceNoCrit)",
    3: "强制超暴 (ForceSuperCrit)",
}


def _build_changed_parameters(norm_a: Dict[str, Any], norm_b: Dict[str, Any]) -> List[Dict[str, Any]]:
    changes: List[Dict[str, Any]] = []

    # 1. Attribute differences
    all_aids = sorted(set(norm_a["attr_values"].keys()) | set(norm_b["attr_values"].keys()))
    for aid in all_aids:
        if aid in (0, 308):
            continue
        va = norm_a["attr_values"].get(aid, 0.0)
        vb = norm_b["attr_values"].get(aid, 0.0)
        if abs(vb - va) > 1e-6:
            meta = _ATTR_BY_ID.get(aid, {})
            name = meta.get("name", f"Attr_{aid}")
            cn_name = meta.get("cn_name", name)
            abs_d, pct_d = _compute_deltas(va, vb)
            sign = "+" if pct_d > 0 else ""
            changes.append(
                {
                    "category": "attribute",
                    "key": f"attr_{aid}",
                    "attr_id": aid,
                    "name": name,
                    "cn_name": cn_name,
                    "a_raw": va,
                    "b_raw": vb,
                    "a_formatted": _format_attr_value(aid, va),
                    "b_formatted": _format_attr_value(aid, vb),
                    "abs_delta": abs_d,
                    "pct_delta": pct_d,
                    "delta_formatted": f"{sign}{pct_d:.2f}%",
                }
            )

    # 2. Speed & Deep Mechanics differences
    speed_mech_specs = [
        ("speed", "global_time_dilation", "GlobalTimeDilation", "全局时间膨胀倍率", "x"),
        ("speed", "custom_time_dilation", "CustomTimeDilation", "角色独立动作流速", "x"),
        ("speed", "max_walk_speed", "MaxWalkSpeed", "基础移动速度上限", " cm/s"),
        ("speed", "skill_cooldown_scale", "SkillCooldownScale", "技能冷却缩放系数", "x"),
        ("speed", "cooldown_reduction_pct", "CooldownReduction", "额外冷却缩减率", "%"),
        ("speed", "base_hits_per_sec", "BaseHitsPerSec", "基准每秒攻击段数", "/s"),
        ("mechanics", "skill_cost_scale", "SkillCostScale", "技能能量消耗倍率", "x"),
        ("mechanics", "gravity_scale", "GravityScale", "重力缩放倍率", "x"),
        ("mechanics", "jump_z_velocity", "JumpZVelocity", "跳跃初速度", " cm/s"),
        ("mechanics", "stagger_efficiency_scale", "StaggerEfficiencyScale", "机制削韧倍率", "x"),
        ("mechanics", "shield_scale", "ShieldScale", "机制护盾倍率", "x"),
        ("mechanics", "global_damage_scale", "GlobalDamageScale", "全局独立伤害倍率", "x"),
        ("mechanics", "tier2_super_crit_pct", "Tier2SuperCritChance", "二阶超暴触发率", "%"),
        ("mechanics", "tier3_ultra_crit_pct", "Tier3UltraCritChance", "三阶超暴触发率", "%"),
    ]
    for sec, field, en_name, cn_name, suffix in speed_mech_specs:
        va = _safe_float(norm_a[sec].get(field), 0.0)
        vb = _safe_float(norm_b[sec].get(field), 0.0)
        if abs(vb - va) > 1e-6:
            abs_d, pct_d = _compute_deltas(va, vb)
            sign = "+" if pct_d > 0 else ""
            changes.append(
                {
                    "category": sec,
                    "key": field,
                    "attr_id": None,
                    "name": en_name,
                    "cn_name": cn_name,
                    "a_raw": va,
                    "b_raw": vb,
                    "a_formatted": f"{va:.2f}{suffix}",
                    "b_formatted": f"{vb:.2f}{suffix}",
                    "abs_delta": abs_d,
                    "pct_delta": pct_d,
                    "delta_formatted": f"{sign}{pct_d:.2f}%",
                }
            )

    # Boolean / Enum mechanics differences
    cfm_a = int(norm_a["mechanics"].get("crit_force_mode", 0))
    cfm_b = int(norm_b["mechanics"].get("crit_force_mode", 0))
    if cfm_a != cfm_b:
        changes.append(
            {
                "category": "mechanics",
                "key": "crit_force_mode",
                "attr_id": None,
                "name": "CritForceMode",
                "cn_name": "暴击强制判定模式",
                "a_raw": cfm_a,
                "b_raw": cfm_b,
                "a_formatted": _CRIT_FORCE_LABELS.get(cfm_a, str(cfm_a)),
                "b_formatted": _CRIT_FORCE_LABELS.get(cfm_b, str(cfm_b)),
                "abs_delta": float(cfm_b - cfm_a),
                "pct_delta": 100.0,
                "delta_formatted": "模式切换",
            }
        )

    cap_a = int(norm_a["mechanics"].get("damage_cap_limit", 0))
    cap_b = int(norm_b["mechanics"].get("damage_cap_limit", 0))
    if cap_a != cap_b:
        abs_d, pct_d = _compute_deltas(float(cap_a), float(cap_b))
        sign = "+" if pct_d > 0 else ""
        changes.append(
            {
                "category": "mechanics",
                "key": "damage_cap_limit",
                "attr_id": None,
                "name": "DamageCapLimit",
                "cn_name": "单段伤害上限",
                "a_raw": cap_a,
                "b_raw": cap_b,
                "a_formatted": "无上限" if cap_a <= 0 else f"{cap_a:,}",
                "b_formatted": "无上限" if cap_b <= 0 else f"{cap_b:,}",
                "abs_delta": abs_d,
                "pct_delta": pct_d,
                "delta_formatted": f"{sign}{pct_d:.2f}%",
            }
        )

    for bool_key, en_n, cn_n in (
        ("invincible_mode", "InvincibleMode", "无敌免伤模式"),
        ("super_armor_infinite", "SuperArmorInfinite", "无限霸体防打断"),
    ):
        ba = bool(norm_a["mechanics"].get(bool_key, False))
        bb = bool(norm_b["mechanics"].get(bool_key, False))
        if ba != bb:
            changes.append(
                {
                    "category": "mechanics",
                    "key": bool_key,
                    "attr_id": None,
                    "name": en_n,
                    "cn_name": cn_n,
                    "a_raw": int(ba),
                    "b_raw": int(bb),
                    "a_formatted": "开启" if ba else "关闭",
                    "b_formatted": "开启" if bb else "关闭",
                    "abs_delta": float(int(bb) - int(ba)),
                    "pct_delta": 100.0 if bb else -100.0,
                    "delta_formatted": "开启" if bb else "关闭",
                }
            )

    # 3. Drop & Affix Weight differences
    drop_specs = [
        ("global_drop_mult", "GlobalDropMult", "全局爆率总倍率", "x"),
        ("drop_count_mult", "DropCountMult", "单次掉落数量倍率", "x"),
        ("legendary_prob_pct", "LegendaryProb", "Boss 金色传说基础爆率", "%"),
        ("epic_prob_pct", "EpicProb", "Boss 紫色史诗基础爆率", "%"),
        ("rare_prob_pct", "RareProb", "Boss 蓝色稀有基础爆率", "%"),
        ("pity_count", "HardPityCount", "稀有掉落硬保底次数", "次"),
        ("soft_pity_start", "SoftPityStart", "软保底起始次数", "次"),
    ]
    for field, en_name, cn_name, suffix in drop_specs:
        va = _safe_float(norm_a["drop_rates"].get(field), 0.0)
        vb = _safe_float(norm_b["drop_rates"].get(field), 0.0)
        if abs(vb - va) > 1e-6:
            abs_d, pct_d = _compute_deltas(va, vb)
            sign = "+" if pct_d > 0 else ""
            fmt_a = f"{int(round(va))}{suffix}" if suffix == "次" else f"{va:.2f}{suffix}"
            fmt_b = f"{int(round(vb))}{suffix}" if suffix == "次" else f"{vb:.2f}{suffix}"
            changes.append(
                {
                    "category": "drop_rates",
                    "key": field,
                    "attr_id": None,
                    "name": en_name,
                    "cn_name": cn_name,
                    "a_raw": va,
                    "b_raw": vb,
                    "a_formatted": fmt_a,
                    "b_formatted": fmt_b,
                    "abs_delta": abs_d,
                    "pct_delta": pct_d,
                    "delta_formatted": f"{sign}{pct_d:.2f}%",
                }
            )

    aw_a = norm_a["drop_rates"].get("affix_weights", {})
    aw_b = norm_b["drop_rates"].get("affix_weights", {})
    for wk in sorted(set(aw_a.keys()) | set(aw_b.keys())):
        va = _safe_float(aw_a.get(wk), 0.0)
        vb = _safe_float(aw_b.get(wk), 0.0)
        if abs(vb - va) > 1e-6:
            abs_d, pct_d = _compute_deltas(va, vb)
            sign = "+" if pct_d > 0 else ""
            changes.append(
                {
                    "category": "drop_rates",
                    "key": f"affix_weight_{wk}",
                    "attr_id": None,
                    "name": f"AffixWeight.{wk}",
                    "cn_name": f"词条权重 [{wk}]",
                    "a_raw": va,
                    "b_raw": vb,
                    "a_formatted": f"{va:.0f}",
                    "b_formatted": f"{vb:.0f}",
                    "abs_delta": abs_d,
                    "pct_delta": pct_d,
                    "delta_formatted": f"{sign}{pct_d:.2f}%",
                }
            )

    ex_a = norm_a["drop_rates"].get("extra_rows", {})
    ex_b = norm_b["drop_rates"].get("extra_rows", {})
    for ek in sorted(set(ex_a.keys()) | set(ex_b.keys())):
        if ek in ex_a and ek in ex_b:
            va = _safe_float(ex_a[ek].get("value"), 0.0)
            vb = _safe_float(ex_b[ek].get("value"), 0.0)
            if abs(vb - va) > 1e-6:
                is_p = bool(ex_a[ek].get("permyriad", True))
                abs_d, pct_d = _compute_deltas(va, vb)
                sign = "+" if pct_d > 0 else ""
                changes.append(
                    {
                        "category": "drop_rates",
                        "key": ek,
                        "attr_id": None,
                        "name": ek,
                        "cn_name": str(ex_a[ek].get("label", ek)),
                        "a_raw": va,
                        "b_raw": vb,
                        "a_formatted": f"{va / 100.0:.2f}%" if is_p else f"{va:,.0f}",
                        "b_formatted": f"{vb / 100.0:.2f}%" if is_p else f"{vb:,.0f}",
                        "abs_delta": abs_d,
                        "pct_delta": pct_d,
                        "delta_formatted": f"{sign}{pct_d:.2f}%",
                    }
                )

    # 4. Skill Row differences
    sk_map_a = {r["id"]: r for r in norm_a["skill_rows"]}
    sk_map_b = {r["id"]: r for r in norm_b["skill_rows"]}
    for sid in sorted(set(sk_map_a.keys()) | set(sk_map_b.keys())):
        ra = sk_map_a.get(sid)
        rb = sk_map_b.get(sid)
        if ra and rb:
            for sf, label_cn, unit in (
                ("motion_pct", "动作倍率", "%"),
                ("cd_sec", "基础冷却", "s"),
                ("stagger", "削韧倍率", ""),
                ("energy_cost", "能量消耗", ""),
                ("hits", "命中段数", "段"),
                ("frames_60fps", "动作帧数", "帧"),
            ):
                va = _safe_float(ra.get(sf), 0.0)
                vb = _safe_float(rb.get(sf), 0.0)
                if abs(vb - va) > 1e-6:
                    abs_d, pct_d = _compute_deltas(va, vb)
                    sign = "+" if pct_d > 0 else ""
                    changes.append(
                        {
                            "category": "skill_rows",
                            "key": f"{sid}.{sf}",
                            "attr_id": None,
                            "name": f"{ra['name']}.{sf}",
                            "cn_name": f"{ra['name']} · {label_cn}",
                            "a_raw": va,
                            "b_raw": vb,
                            "a_formatted": f"{va:.1f}{unit}",
                            "b_formatted": f"{vb:.1f}{unit}",
                            "abs_delta": abs_d,
                            "pct_delta": pct_d,
                            "delta_formatted": f"{sign}{pct_d:.2f}%",
                        }
                    )

    return changes


def compare_ab_plans(
    plan_a: Dict[str, Any],
    plan_b: Dict[str, Any],
    target_preset: str = "boss_ashley_lv90",
) -> Dict[str, Any]:
    """
    Compares two character/system numerical states (Plan A vs Plan B) against a target preset.
    Computes Offense, Survivability, Speed & 60fps Frames, Stagger & Stun, Drop & Loot Economy,
    exact absolute deltas (B - A), percentage deltas ((B - A) / A * 100%), and changed_parameters.
    """
    if isinstance(target_preset, dict):
        preset_key = str(target_preset.get("id", "custom_target"))
        target = dict(TARGET_TEMPLATES["boss_ashley_lv90"])
        target.update(target_preset)
    else:
        preset_key = str(target_preset or "boss_ashley_lv90")
        if preset_key not in TARGET_TEMPLATES:
            preset_key = "boss_ashley_lv90"
        target = dict(TARGET_TEMPLATES[preset_key])

    for p in (plan_a, plan_b):
        if isinstance(p, dict) and isinstance(p.get("target_override"), dict):
            target.update(p["target_override"])

    tables_a = plan_a.get("tables_state") if isinstance(plan_a, dict) else None
    tables_b = plan_b.get("tables_state") if isinstance(plan_b, dict) else None

    norm_a = extract_plan_metrics_from_entity_state(plan_a or {}, tables_a)
    norm_b = extract_plan_metrics_from_entity_state(plan_b or {}, tables_b)
    if norm_a["plan_name"] == "未命名方案":
        norm_a["plan_name"] = "方案 A (基准 Baseline)"
    if norm_b["plan_name"] == "未命名方案":
        norm_b["plan_name"] = "方案 B (实验 Modified)"

    eval_a = _evaluate_single_plan(norm_a, target)
    eval_b = _evaluate_single_plan(norm_b, target)

    comparison: Dict[str, List[Dict[str, Any]]] = {}
    deltas: Dict[str, Dict[str, float]] = {}

    for cat_key, specs in _METRIC_SPECS.items():
        cat_rows: List[Dict[str, Any]] = []
        for m_key, label_cn, unit, direction in specs:
            va = float(eval_a["metrics"][m_key])
            vb = float(eval_b["metrics"][m_key])
            abs_d, pct_d = _compute_deltas(va, vb)
            if abs(abs_d) < 1e-9:
                improved = False
            elif direction == "higher":
                improved = vb > va
            else:
                improved = vb < va

            row = {
                "key": m_key,
                "label": label_cn,
                "unit": unit,
                "plan_a": va,
                "plan_b": vb,
                "abs_delta": round(abs_d, 3),
                "pct_delta": pct_d,
                "better_when": direction,
                "improved": improved,
            }
            cat_rows.append(row)
            deltas[m_key] = {
                "a": va,
                "b": vb,
                "abs_delta": round(abs_d, 3),
                "pct_delta": pct_d,
            }
        comparison[cat_key] = cat_rows

    changed_parameters = _build_changed_parameters(norm_a, norm_b)

    return {
        "ok": True,
        "target_preset": preset_key,
        "target": target,
        "available_targets": TARGET_TEMPLATES,
        "plan_a": eval_a,
        "plan_b": eval_b,
        "comparison": comparison,
        "deltas": deltas,
        "changed_parameters": changed_parameters,
        "summary": {
            "changed_count": len(changed_parameters),
            "dps_pct_delta": deltas["game_time_dps"]["pct_delta"],
            "real_dps_pct_delta": deltas["real_time_dps"]["pct_delta"],
            "ttk_pct_delta": deltas["ttk_seconds"]["pct_delta"],
            "ehp_pct_delta": deltas["effective_hp"]["pct_delta"],
            "stun_time_pct_delta": deltas["time_to_stun_sec"]["pct_delta"],
            "legendary_rate_pct_delta": deltas["effective_legendary_rate_pct"]["pct_delta"],
        },
    }


# ============================================================================
# 6. Fast Seedable Monte-Carlo Simulator (Drop / Pity / Affix / Multi-Tier Crit)
# ============================================================================
_BUCKET_LABELS: Tuple[str, ...] = (
    "1-5次",
    "6-10次",
    "11-15次",
    "16-19次",
    "20次保底",
    ">20次",
)


def _bucket_index_for_kills(k: int) -> int:
    if k <= 5:
        return 0
    if k <= 10:
        return 1
    if k <= 15:
        return 2
    if k <= 19:
        return 3
    if k == 20:
        return 4
    return 5


def _quantile_from_sorted(sorted_vals: List[int], q: float) -> float:
    if not sorted_vals:
        return 0.0
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(n - 1, lo + 1)
    frac = pos - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def _run_core_drop_and_crit_sim(cfg: Dict[str, Any]) -> Dict[str, Any]:
    # Also accept live bridge `drop_rates` list if passed inside config!
    parsed_from_rows: Dict[str, Any] = {}
    affix_weights = dict(DEFAULT_AFFIX_WEIGHTS)
    mc_from_rows: Dict[str, float] = {}
    if isinstance(cfg.get("drop_rates"), list):
        _parse_bridge_drop_table_rows(cfg["drop_rates"], parsed_from_rows, affix_weights, mc_from_rows, {})

    global_drop_mult = max(0.0, _safe_float(cfg.get("global_drop_mult", parsed_from_rows.get("global_drop_mult")), 1.0))
    drop_count_mult = max(0.05, _safe_float(cfg.get("drop_count_mult", parsed_from_rows.get("drop_count_mult")), 1.0))
    legendary_prob_pct = max(0.0, min(100.0, _safe_float(cfg.get("legendary_prob_pct", parsed_from_rows.get("legendary_prob_pct")), 5.0)))
    epic_prob_pct = max(0.0, min(100.0, _safe_float(cfg.get("epic_prob_pct", parsed_from_rows.get("epic_prob_pct")), 25.0)))
    rare_prob_pct = max(0.0, min(100.0, _safe_float(cfg.get("rare_prob_pct", parsed_from_rows.get("rare_prob_pct")), 70.0)))

    pity_count = max(0, _safe_int(cfg.get("pity_count", parsed_from_rows.get("pity_count")), 20))
    soft_pity_start = max(0, _safe_int(cfg.get("soft_pity_start"), 15))

    if isinstance(cfg.get("affix_weights"), dict):
        for k, v in cfg["affix_weights"].items():
            affix_weights[str(k)] = max(0.0, _safe_float(v, 0.0))

    crit_chance_pct = max(0.0, _safe_float(cfg.get("crit_chance_pct"), 25.0))
    crit_damage_pct = max(100.0, _safe_float(cfg.get("crit_damage_pct"), 150.0))
    tier2_super_crit_pct = max(
        0.0,
        _safe_float(cfg.get("tier2_super_crit_pct", mc_from_rows.get("tier2_super_crit_pct")), 10.0),
    )
    tier3_ultra_crit_pct = max(
        0.0,
        _safe_float(cfg.get("tier3_ultra_crit_pct", mc_from_rows.get("tier3_ultra_crit_pct")), 2.0),
    )
    tier2_crit_mult = _safe_float(cfg.get("tier2_crit_mult", mc_from_rows.get("tier2_crit_mult")), 0.0)
    tier3_crit_mult = _safe_float(cfg.get("tier3_crit_mult", mc_from_rows.get("tier3_crit_mult")), 0.0)

    trials = max(100, min(20000, _safe_int(cfg.get("trials"), 5000)))
    kills_per_session = max(1, min(1000, _safe_int(cfg.get("kills_per_session"), 50)))

    seed_raw = cfg.get("seed", 20261214)
    rng = random.Random(int(seed_raw)) if seed_raw is not None else random.Random()

    # --- 1. Exact Theoretical Pity & Drop Model ---
    p_base = min(1.0, max(0.0, (legendary_prob_pct / 100.0) * global_drop_mult))
    _, roll_pmf, roll_cdf, expected_rolls = _build_pity_hazard_and_pmf(
        p_base=p_base,
        pity_count=pity_count,
        soft_pity_start=soft_pity_start,
    )

    w_epic = max(0.0, epic_prob_pct * global_drop_mult)
    w_rare = max(0.0, rare_prob_pct)
    q_epic_given_non_leg = (w_epic / (w_epic + w_rare)) if (w_epic + w_rare) > 1e-12 else 0.0

    affix_probs = _compute_exact_affix_probabilities(affix_weights, slots=4)
    p_double_crit = affix_probs["double_crit_prob"]
    p_god_roll = affix_probs["god_roll_prob"]

    d_int = int(drop_count_mult)
    d_frac = drop_count_mult - d_int
    is_exact_int_drops = (abs(d_frac) < 1e-9 and d_int >= 1)

    if expected_rolls > 0.0:
        theo_leg_roll_rate = 1.0 / expected_rolls
        theo_epic_roll_rate = (1.0 - theo_leg_roll_rate) * q_epic_given_non_leg
        theo_rare_roll_rate = (1.0 - theo_leg_roll_rate) * (1.0 - q_epic_given_non_leg)

        theo_bucket_probs = [0.0] * 6
        if is_exact_int_drops:
            for idx_r, pr in enumerate(roll_pmf):
                roll_num = idx_r + 1
                kill_num = (roll_num + d_int - 1) // d_int
                theo_bucket_probs[_bucket_index_for_kills(kill_num)] += pr
        else:
            for idx_r, pr in enumerate(roll_pmf):
                roll_num = idx_r + 1
                kill_num = max(1, int(round(roll_num / drop_count_mult)))
                theo_bucket_probs[_bucket_index_for_kills(kill_num)] += pr
    else:
        theo_leg_roll_rate = 0.0
        theo_epic_roll_rate = q_epic_given_non_leg
        theo_rare_roll_rate = 1.0 - q_epic_given_non_leg
        theo_bucket_probs = [0.0] * 6

    # --- 2. Fast Deterministic Renewal Monte-Carlo Simulation ---
    first_leg_kills: List[int] = []
    bucket_counts = [0] * 6
    total_rolls_sim = 0
    total_leg_sim = 0
    total_epic_sim = 0
    total_rare_sim = 0
    total_double_crit_sim = 0
    total_god_roll_sim = 0

    if expected_rolls > 0.0 and roll_cdf:
        pop_rolls = list(range(1, len(roll_cdf) + 1))
        choices_fn = rng.choices
        rand_fn = rng.random

        est_legs_per_session = max(2.0, (kills_per_session * drop_count_mult) / max(1.0, expected_rolls) + 3.0)
        pool_size = int(trials * est_legs_per_session) + 512
        wait_pool = choices_fn(pop_rolls, cum_weights=roll_cdf, k=pool_size)
        pool_len = len(wait_pool)
        cursor = 0

        if is_exact_int_drops:
            session_rolls_fixed = kills_per_session * d_int
            total_rolls_sim = trials * session_rolls_fixed
            for _ in range(trials):
                if cursor >= pool_len:
                    wait_pool = choices_fn(pop_rolls, cum_weights=roll_cdf, k=max(2048, trials))
                    pool_len = len(wait_pool)
                    cursor = 0
                t1 = wait_pool[cursor]
                cursor += 1

                fk = t1 if d_int == 1 else ((t1 + d_int - 1) // d_int)
                first_leg_kills.append(fk)
                bucket_counts[_bucket_index_for_kills(fk)] += 1

                acc = t1
                legs = 0
                while acc <= session_rolls_fixed:
                    legs += 1
                    if cursor >= pool_len:
                        wait_pool = choices_fn(pop_rolls, cum_weights=roll_cdf, k=max(2048, trials))
                        pool_len = len(wait_pool)
                        cursor = 0
                    acc += wait_pool[cursor]
                    cursor += 1
                total_leg_sim += legs
        else:
            for _ in range(trials):
                if cursor >= pool_len:
                    wait_pool = choices_fn(pop_rolls, cum_weights=roll_cdf, k=max(2048, trials))
                    pool_len = len(wait_pool)
                    cursor = 0
                t1 = wait_pool[cursor]
                cursor += 1

                rolls_accum = 0
                k_count = 0
                while rolls_accum < t1:
                    k_count += 1
                    rolls_accum += d_int + (1 if rand_fn() < d_frac else 0)
                first_leg_kills.append(k_count)
                bucket_counts[_bucket_index_for_kills(k_count)] += 1

                if k_count <= kills_per_session:
                    rem_kills = kills_per_session - k_count
                    sess_rolls = rolls_accum + rem_kills * d_int + sum(
                        1 for _ in range(rem_kills) if rand_fn() < d_frac
                    )
                else:
                    sess_rolls = kills_per_session * d_int + sum(
                        1 for _ in range(kills_per_session) if rand_fn() < d_frac
                    )
                total_rolls_sim += sess_rolls

                acc = t1
                legs = 0
                while acc <= sess_rolls:
                    legs += 1
                    if cursor >= pool_len:
                        wait_pool = choices_fn(pop_rolls, cum_weights=roll_cdf, k=max(2048, trials))
                        pool_len = len(wait_pool)
                        cursor = 0
                    acc += wait_pool[cursor]
                    cursor += 1
                total_leg_sim += legs

        for _ in range(total_leg_sim):
            u = rand_fn()
            if u < p_god_roll:
                total_god_roll_sim += 1
                total_double_crit_sim += 1
            elif u < p_double_crit:
                total_double_crit_sim += 1

        non_leg_rolls = max(0, total_rolls_sim - total_leg_sim)
        if non_leg_rolls > 0:
            if q_epic_given_non_leg <= 0.0:
                total_epic_sim = 0
            elif q_epic_given_non_leg >= 1.0:
                total_epic_sim = non_leg_rolls
            elif non_leg_rolls <= 2000:
                total_epic_sim = sum(1 for _ in range(non_leg_rolls) if rand_fn() < q_epic_given_non_leg)
            else:
                mu = non_leg_rolls * q_epic_given_non_leg
                sigma = math.sqrt(non_leg_rolls * q_epic_given_non_leg * (1.0 - q_epic_given_non_leg))
                sampled_epic = int(round(rng.gauss(mu, sigma)))
                total_epic_sim = max(0, min(non_leg_rolls, sampled_epic))
            total_rare_sim = non_leg_rolls - total_epic_sim
    else:
        total_rolls_sim = int(round(trials * kills_per_session * drop_count_mult))
        total_epic_sim = int(round(total_rolls_sim * q_epic_given_non_leg))
        total_rare_sim = max(0, total_rolls_sim - total_epic_sim)

    denom_rolls = max(1, total_rolls_sim)
    emp_leg_pct = (total_leg_sim / denom_rolls) * 100.0
    emp_epic_pct = (total_epic_sim / denom_rolls) * 100.0
    emp_rare_pct = (total_rare_sim / denom_rolls) * 100.0

    if first_leg_kills:
        sorted_fk = sorted(first_leg_kills)
        mean_kills = round(statistics.fmean(sorted_fk), 2)
        p50_kills = _quantile_from_sorted(sorted_fk, 0.50)
        p90_kills = _quantile_from_sorted(sorted_fk, 0.90)
        p99_kills = _quantile_from_sorted(sorted_fk, 0.99)
        reachable = True
    else:
        mean_kills = 0.0
        p50_kills = 0.0
        p90_kills = 0.0
        p99_kills = 0.0
        reachable = False

    buckets_list: List[Dict[str, Any]] = []
    buckets_by_label: Dict[str, float] = {}
    for b_idx, b_label in enumerate(_BUCKET_LABELS):
        cnt = bucket_counts[b_idx]
        emp_b_pct = round((cnt / trials) * 100.0, 2) if reachable else 0.0
        theo_b_pct = round(theo_bucket_probs[b_idx] * 100.0, 2)
        buckets_list.append(
            {
                "bucket": b_label,
                "label": b_label,
                "count": cnt,
                "empirical_pct": emp_b_pct,
                "theoretical_pct": theo_b_pct,
            }
        )
        buckets_by_label[b_label] = emp_b_pct

    # --- 3. Multi-Tier Hit Crit Monte-Carlo & Exact Distribution ---
    theo_crit = _resolve_hit_tier_distribution(
        crit_chance_pct=crit_chance_pct,
        crit_damage_pct=crit_damage_pct,
        tier2_super_crit_pct=tier2_super_crit_pct,
        tier3_ultra_crit_pct=tier3_ultra_crit_pct,
        tier2_crit_mult_override=tier2_crit_mult,
        tier3_crit_mult_override=tier3_crit_mult,
        allow_overflow_conversion=True,
    )
    hit_samples = min(20000, max(4000, trials * 2))
    c0 = theo_crit["p0"]
    c1 = c0 + theo_crit["p1"]
    c2 = c1 + theo_crit["p2"]
    hit_counts = Counter(rng.choices((0, 1, 2, 3), cum_weights=(c0, c1, c2, 1.0), k=hit_samples))

    emp_p0 = hit_counts[0] / hit_samples
    emp_p1 = hit_counts[1] / hit_samples
    emp_p2 = hit_counts[2] / hit_samples
    emp_p3 = hit_counts[3] / hit_samples
    emp_avg_crit_mult = (
        emp_p0 * theo_crit["m0"]
        + emp_p1 * theo_crit["m1"]
        + emp_p2 * theo_crit["m2"]
        + emp_p3 * theo_crit["m3"]
    )

    exp_rolls_per_session = kills_per_session * drop_count_mult

    return {
        "inputs": {
            "global_drop_mult": global_drop_mult,
            "drop_count_mult": drop_count_mult,
            "legendary_prob_pct": legendary_prob_pct,
            "epic_prob_pct": epic_prob_pct,
            "rare_prob_pct": rare_prob_pct,
            "pity_count": pity_count,
            "soft_pity_start": soft_pity_start,
            "affix_weights": affix_weights,
            "crit_chance_pct": crit_chance_pct,
            "crit_damage_pct": crit_damage_pct,
            "tier2_super_crit_pct": tier2_super_crit_pct,
            "tier3_ultra_crit_pct": tier3_ultra_crit_pct,
            "trials": trials,
            "kills_per_session": kills_per_session,
            "seed": seed_raw,
        },
        "drop_rates": {
            "legendary": {
                "base_prob_pct": round(p_base * 100.0, 2),
                "theoretical_with_pity_pct": round(theo_leg_roll_rate * 100.0, 2),
                "empirical_pct": round(emp_leg_pct, 2),
            },
            "epic": {
                "base_prob_pct": round(min(100.0, epic_prob_pct * global_drop_mult), 2),
                "theoretical_with_pity_pct": round(theo_epic_roll_rate * 100.0, 2),
                "empirical_pct": round(emp_epic_pct, 2),
            },
            "rare": {
                "base_prob_pct": round(rare_prob_pct, 2),
                "theoretical_with_pity_pct": round(theo_rare_roll_rate * 100.0, 2),
                "empirical_pct": round(emp_rare_pct, 2),
            },
            "affix_rates": {
                "double_crit_pct": round(p_double_crit * 100.0, 2),
                "god_roll_double_crit_plus_multi_pct": round(p_god_roll * 100.0, 2),
            },
        },
        "first_legendary_distribution": {
            "reachable": reachable,
            "buckets": buckets_list,
            "buckets_by_label": buckets_by_label,
            "quantiles": {
                "mean_kills": mean_kills,
                "p50_kills": p50_kills,
                "p90_kills": p90_kills,
                "p99_kills": p99_kills,
                "theoretical_mean_kills": round(expected_rolls / drop_count_mult, 2) if expected_rolls > 0 else 0.0,
            },
        },
        "session_loot_yield": {
            "kills_per_session": kills_per_session,
            "expected_total_drops": round(exp_rolls_per_session, 2),
            "legendary_items": round(total_leg_sim / trials, 3),
            "epic_items": round(total_epic_sim / trials, 3),
            "rare_items": round(total_rare_sim / trials, 3),
            "double_crit_items": round(total_double_crit_sim / trials, 4),
            "god_roll_double_crit_multi_items": round(total_god_roll_sim / trials, 4),
            "theoretical_legendary_items": round(exp_rolls_per_session * theo_leg_roll_rate, 3),
            "theoretical_god_roll_items": round(exp_rolls_per_session * theo_leg_roll_rate * p_god_roll, 4),
        },
        "hit_tier_distribution": {
            "normal_hit_pct": round(emp_p0 * 100.0, 2),
            "tier1_crit_pct": round(emp_p1 * 100.0, 2),
            "tier2_super_crit_pct": round(emp_p2 * 100.0, 2),
            "tier3_ultra_crit_pct": round(emp_p3 * 100.0, 2),
            "average_crit_multiplier": round(emp_avg_crit_mult, 4),
            "theoretical": {
                "normal_hit_pct": theo_crit["normal_hit_pct"],
                "tier1_crit_pct": theo_crit["tier1_crit_pct"],
                "tier2_super_crit_pct": theo_crit["tier2_super_crit_pct"],
                "tier3_ultra_crit_pct": theo_crit["tier3_ultra_crit_pct"],
                "average_crit_multiplier": theo_crit["average_crit_multiplier"],
            },
            "tier_multipliers": {
                "normal": round(theo_crit["m0"], 2),
                "tier1_crit": round(theo_crit["m1"], 2),
                "tier2_super_crit": round(theo_crit["m2"], 2),
                "tier3_ultra_crit": round(theo_crit["m3"], 2),
            },
        },
    }


def simulate_drop_and_crit_distribution(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministic-seedable Monte-Carlo & analytical simulator for:
    - Drop probabilities (Legendary / Epic / Rare) with Soft & Hard Pity
    - First-Legendary kill-count histogram (`1-5次`, `6-10次`, `11-15次`, `16-19次`, `20次保底`, `>20次`) & quantiles
    - Session loot & God-roll (Double-Crit + ATK_Multi) yield summary
    - Multi-tier Critical Hit distribution (Normal / Tier-1 / Tier-2 Super / Tier-3 Ultra)
    - Side-by-side comparison against standard 1.0x baseline when `compare_with_baseline=True`
    """
    cfg = dict(config or {})
    t0 = time.perf_counter()
    current = _run_core_drop_and_crit_sim(cfg)

    compare_flag = bool(cfg.get("compare_with_baseline", True))
    baseline_comparison: Optional[Dict[str, Any]] = None

    if compare_flag:
        baseline_cfg = {
            "global_drop_mult": 1.0,
            "drop_count_mult": 1.0,
            "legendary_prob_pct": 5.0,
            "epic_prob_pct": 25.0,
            "rare_prob_pct": 70.0,
            "pity_count": 20,
            "soft_pity_start": 15,
            "affix_weights": dict(DEFAULT_AFFIX_WEIGHTS),
            "crit_chance_pct": 25.0,
            "crit_damage_pct": 150.0,
            "tier2_super_crit_pct": 10.0,
            "tier3_ultra_crit_pct": 2.0,
            "trials": current["inputs"]["trials"],
            "kills_per_session": current["inputs"]["kills_per_session"],
            "seed": current["inputs"]["seed"],
        }
        base_res = _run_core_drop_and_crit_sim(baseline_cfg)

        cur_leg_rate = current["drop_rates"]["legendary"]["theoretical_with_pity_pct"]
        base_leg_rate = base_res["drop_rates"]["legendary"]["theoretical_with_pity_pct"]
        cur_mean_k = current["first_legendary_distribution"]["quantiles"]["mean_kills"]
        base_mean_k = base_res["first_legendary_distribution"]["quantiles"]["mean_kills"]
        cur_p90_k = current["first_legendary_distribution"]["quantiles"]["p90_kills"]
        base_p90_k = base_res["first_legendary_distribution"]["quantiles"]["p90_kills"]
        cur_sess_leg = current["session_loot_yield"]["legendary_items"]
        base_sess_leg = base_res["session_loot_yield"]["legendary_items"]
        cur_sess_god = current["session_loot_yield"]["god_roll_double_crit_multi_items"]
        base_sess_god = base_res["session_loot_yield"]["god_roll_double_crit_multi_items"]

        baseline_comparison = {
            "baseline": base_res,
            "shifts": {
                "legendary_rate_pct": {
                    "baseline": base_leg_rate,
                    "current": cur_leg_rate,
                    "abs_delta": _compute_deltas(base_leg_rate, cur_leg_rate)[0],
                    "pct_delta": _compute_deltas(base_leg_rate, cur_leg_rate)[1],
                },
                "mean_kills_to_legendary": {
                    "baseline": base_mean_k,
                    "current": cur_mean_k,
                    "abs_delta": _compute_deltas(base_mean_k, cur_mean_k)[0],
                    "pct_delta": _compute_deltas(base_mean_k, cur_mean_k)[1],
                },
                "p90_kills_to_legendary": {
                    "baseline": base_p90_k,
                    "current": cur_p90_k,
                    "abs_delta": _compute_deltas(base_p90_k, cur_p90_k)[0],
                    "pct_delta": _compute_deltas(base_p90_k, cur_p90_k)[1],
                },
                "session_legendary_yield": {
                    "baseline": base_sess_leg,
                    "current": cur_sess_leg,
                    "abs_delta": _compute_deltas(base_sess_leg, cur_sess_leg)[0],
                    "pct_delta": _compute_deltas(base_sess_leg, cur_sess_leg)[1],
                },
                "session_god_roll_yield": {
                    "baseline": base_sess_god,
                    "current": cur_sess_god,
                    "abs_delta": _compute_deltas(base_sess_god, cur_sess_god)[0],
                    "pct_delta": _compute_deltas(base_sess_god, cur_sess_god)[1],
                },
                "acquisition_speedup_factor": round(
                    (cur_sess_leg / base_sess_leg) if base_sess_leg > 1e-9 else 1.0, 3
                ),
            },
        }

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "ok": True,
        "elapsed_ms": elapsed_ms,
        **current,
        "baseline_comparison": baseline_comparison,
    }


# ============================================================================
# 7. Self-Test & Verification Suite (< 80ms Budget)
# ============================================================================
def _run_self_test() -> None:
    t_start = time.perf_counter()

    # Test 1: Live Bridge RPC format (`get_attributes` + `get_mechanics` + `get_tables` 16-row list & 8-skill list)
    bridge_tables_a = {
        "drop_rates": [
            {"id": 1, "key": "Global_DropRate_Multiplier", "permyriad": True, "value": 10000},
            {"id": 2, "key": "Global_DropCount_Multiplier", "permyriad": True, "value": 10000},
            {"id": 5, "key": "Boss_Legendary_Drop_Prob", "permyriad": True, "value": 500},
            {"id": 6, "key": "Boss_Epic_Drop_Prob", "permyriad": True, "value": 2500},
            {"id": 7, "key": "Boss_Rare_Drop_Prob", "permyriad": True, "value": 7000},
            {"id": 8, "key": "Boss_Pity_Guarantee_Count", "permyriad": False, "value": 20},
            {"id": 10, "key": "Affix_CritSubstat_Weight", "permyriad": False, "value": 100},
            {"id": 11, "key": "Affix_AtkMulti_Weight", "permyriad": False, "value": 150},
            {"id": 12, "key": "Affix_DefHp_Weight", "permyriad": False, "value": 550},
            {"id": 13, "key": "MultiCrit_Tier2_Prob", "permyriad": True, "value": 0},
            {"id": 15, "key": "MultiCrit_Tier3_Prob", "permyriad": True, "value": 0},
        ],
        "skill_rows": [
            {"index": 1, "skill_id": "Skill_1001_Basic", "label": "普攻五连段", "motion_rate_perm": 10000, "stagger_rate_perm": 8000, "cooldown_ms": 0, "energy_cost": 0, "hit_count": 5},
            {"index": 4, "skill_id": "Skill_1004_SelfSkill", "label": "主动战技", "motion_rate_perm": 36000, "stagger_rate_perm": 22000, "cooldown_ms": 8000, "energy_cost": 35, "hit_count": 3},
            {"index": 7, "skill_id": "Skill_1007_Ultimate", "label": "终结技大招", "motion_rate_perm": 88000, "stagger_rate_perm": 45000, "cooldown_ms": 20000, "energy_cost": 100, "hit_count": 6},
        ],
    }

    plan_a_raw = {
        "entity_name": "方案A · 标准90级毕业白银侦探",
        "global_time_dilation": 1.0,
        "custom_time_dilation": 1.0,
        "max_walk_speed": 600.0,
        "attributes": [
            {"id": 1, "current": 25000},
            {"id": 7, "current": 2400},
            {"id": 29, "current": 950},
            {"id": 96, "current": 10000},
            {"id": 101, "current": 2500},
            {"id": 102, "current": 15000},
            {"id": 105, "current": 0},
            {"id": 123, "current": 2000},
            {"id": 172, "current": 10000},
            {"id": 180, "current": 4000},
            {"id": 248, "current": 0},
            {"id": 274, "current": 10000},
            {"id": 278, "current": 10000},
            {"id": 280, "current": 0},
        ],
        "mechanics": {"skill_cooldown_scale": 1.0, "crit_force_mode": 0},
        "tables_state": bridge_tables_a,
    }

    plan_b_modified = {
        "plan_name": "方案B · 超暴攻速破韧流 + 2倍爆率调优",
        "global_time_dilation": 1.2,
        "custom_time_dilation": 1.15,
        "max_walk_speed": 650.0,
        "attributes": [
            {"id": 1, "current": 30000},
            {"id": 7, "current": 3200},
            {"id": 29, "current": 1300},
            {"id": 96, "current": 13000},
            {"id": 101, "current": 6500},
            {"id": 102, "current": 22000},
            {"id": 105, "current": 3000},
            {"id": 123, "current": 4500},
            {"id": 172, "current": 14000},
            {"id": 180, "current": 10000},
            {"id": 248, "current": 8000},
            {"id": 274, "current": 13500},
            {"id": 278, "current": 18000},
            {"id": 280, "current": 2500},
        ],
        "mechanics": {
            "skill_cooldown_scale": 0.65,
            "skill_cost_scale": 0.5,
            "tier2_super_crit_pct": 15.0,
            "tier3_ultra_crit_pct": 4.0,
        },
        "drop_rates": {
            "global_drop_mult": 2.0,
            "pity_count": 15,
            "soft_pity_start": 10,
            "affix_weights": {"crit": 220, "atk_multi": 200, "speed": 80, "element": 120, "def_hp": 380},
        },
        "skill_rows": [
            {"index": 1, "skill_id": "Skill_1001_Basic", "label": "普攻五连段", "motion_rate_perm": 12000, "stagger_rate_perm": 9500, "cooldown_ms": 0, "energy_cost": 0, "hit_count": 5},
            {"index": 4, "skill_id": "Skill_1004_SelfSkill", "label": "主动战技", "motion_rate_perm": 42000, "stagger_rate_perm": 26000, "cooldown_ms": 8000, "energy_cost": 35, "hit_count": 3},
            {"index": 7, "skill_id": "Skill_1007_Ultimate", "label": "终结技大招", "motion_rate_perm": 110000, "stagger_rate_perm": 55000, "cooldown_ms": 20000, "energy_cost": 100, "hit_count": 6},
        ],
    }

    ab_res = compare_ab_plans(plan_a_raw, plan_b_modified, target_preset="boss_ashley_lv90")
    assert ab_res["ok"] is True
    assert ab_res["plan_b"]["offense"]["game_time_dps"] > ab_res["plan_a"]["offense"]["game_time_dps"]
    assert ab_res["plan_b"]["offense"]["ttk_seconds"] < ab_res["plan_a"]["offense"]["ttk_seconds"]
    assert ab_res["plan_b"]["survivability"]["effective_hp"] > ab_res["plan_a"]["survivability"]["effective_hp"]
    assert ab_res["plan_b"]["speed_and_frames"]["basic_attack_frames_60fps"] < ab_res["plan_a"]["speed_and_frames"]["basic_attack_frames_60fps"]
    assert ab_res["plan_b"]["speed_and_frames"]["actual_skill_cd_sec"] < ab_res["plan_a"]["speed_and_frames"]["actual_skill_cd_sec"]
    assert ab_res["plan_b"]["stagger_and_stun"]["time_to_stun_sec"] < ab_res["plan_a"]["stagger_and_stun"]["time_to_stun_sec"]
    assert ab_res["plan_b"]["drop_and_loot"]["effective_legendary_rate_pct"] > ab_res["plan_a"]["drop_and_loot"]["effective_legendary_rate_pct"]
    assert ab_res["plan_b"]["drop_and_loot"]["double_crit_god_roll_pct"] > ab_res["plan_a"]["drop_and_loot"]["double_crit_god_roll_pct"]
    assert len(ab_res["changed_parameters"]) >= 20

    # Test 2: Deterministic Monte-Carlo Drop & Crit Distribution with Baseline Comparison
    mc_res = simulate_drop_and_crit_distribution(
        {
            "global_drop_mult": 1.8,
            "drop_count_mult": 1.0,
            "legendary_prob_pct": 5.0,
            "epic_prob_pct": 25.0,
            "rare_prob_pct": 70.0,
            "pity_count": 20,
            "soft_pity_start": 15,
            "affix_weights": {"crit": 180, "atk_multi": 170, "speed": 80, "element": 120, "def_hp": 450},
            "crit_chance_pct": 35.0,
            "tier2_super_crit_pct": 12.0,
            "tier3_ultra_crit_pct": 3.0,
            "trials": 5000,
            "kills_per_session": 50,
            "compare_with_baseline": True,
            "seed": 20261214,
        }
    )
    assert mc_res["ok"] is True
    leg_theo = mc_res["drop_rates"]["legendary"]["theoretical_with_pity_pct"]
    leg_emp = mc_res["drop_rates"]["legendary"]["empirical_pct"]
    assert abs(leg_theo - leg_emp) < 1.0, f"Legendary rate mismatch: theo={leg_theo}, emp={leg_emp}"
    rarity_sum = (
        mc_res["drop_rates"]["legendary"]["empirical_pct"]
        + mc_res["drop_rates"]["epic"]["empirical_pct"]
        + mc_res["drop_rates"]["rare"]["empirical_pct"]
    )
    assert abs(rarity_sum - 100.0) < 0.05
    assert mc_res["first_legendary_distribution"]["buckets_by_label"][">20次"] == 0.0
    assert mc_res["baseline_comparison"] is not None
    assert mc_res["baseline_comparison"]["shifts"]["acquisition_speedup_factor"] > 1.2

    # Strict JSON serializability check (zero NaN/Infinity)
    json.dumps(ab_res, ensure_ascii=False, allow_nan=False)
    json.dumps(mc_res, ensure_ascii=False, allow_nan=False)

    total_ms = (time.perf_counter() - t_start) * 1000.0
    print(
        f"[SELF-TEST PASS] ab_and_prob_engine.py verified in {total_ms:.2f} ms (< 80 ms budget) | "
        f"ChangedParams={len(ab_res['changed_parameters'])} | "
        f"DPS A->B: {ab_res['plan_a']['offense']['game_time_dps']} -> {ab_res['plan_b']['offense']['game_time_dps']} "
        f"({ab_res['summary']['dps_pct_delta']:+.2f}%), "
        f"TTK: {ab_res['plan_a']['offense']['ttk_seconds']}s -> {ab_res['plan_b']['offense']['ttk_seconds']}s | "
        f"MC Leg(pity): theo={leg_theo}% emp={leg_emp}%, Speedup={mc_res['baseline_comparison']['shifts']['acquisition_speedup_factor']}x"
    )
    assert total_ms < 80.0, f"Self-test exceeded 80ms budget: {total_ms:.2f}ms"


if __name__ == "__main__":
    _run_self_test()
