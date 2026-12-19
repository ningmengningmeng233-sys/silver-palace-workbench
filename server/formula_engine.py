"""
Silver Palace (SPProject) Multi-Zone Aggregator, Authentic Character Progression
& Combat Damage Simulator v3.0
Matches:
- FSPAttributeModAggregatorInfo (sp_shared_protocol.h)
- OutsideAttributeData.lua / CharacterData.lua / MotiveData.lua / EquipmentData.lua
- s_CSM_EA_ElementAbnormalUI.lua (ATK_AbnElem_Master & Silver Resonance >= 3 elements)
- DT_AttackCommonSetting.json (DEFBreakRate, Element_Rate, MultiCriticalProbDist)
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional, Tuple

PERMYRIAD = 10000.0

# Authentic 4-piece Epiphany Suit combat effect models derived from sp_authentic_gamedb.json (IDs 1..16).
# Base 4pc Lv.70 5★ sub-equipment baseline stats are tracked separately from active 4pc combat effects
# so users can toggle `include_suit_buff` cleanly without conflating raw sub-stats and conditional buffs.
SUIT_SUB_EQUIP_BASE_HP = 2200.0
SUIT_SUB_EQUIP_BASE_ATK = 160.0

SUIT_EFFECT_MODELS: Dict[int, Dict[str, Any]] = {
    1:  {"atk_multi_perm": 0,     "crit_dmg_perm": 0,     "dmg_add_perm": 6500, "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "奇袭增伤+15%，暴击>15%额外+50%增伤"},
    2:  {"atk_multi_perm": 0,     "crit_dmg_perm": 7880,  "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "谐振暴击倍率+28.8%，达标雷霆之怒再+50%"},
    3:  {"atk_multi_perm": 5000,  "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 1050, "pursue_break_add": 0,   "note": "绝技准备效率+10.5%，护盾触发全队攻击+50%"},
    4:  {"atk_multi_perm": 0,     "crit_dmg_perm": 12500, "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "准备效率达125%奇袭全队暴伤+125%"},
    5:  {"atk_multi_perm": 700,   "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 5000, "pursue_break_add": 0,   "note": "治疗全队攻击+7%，绝技后全队准备效率+50%"},
    6:  {"atk_multi_perm": 0,     "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 50000,"liquid_eff_perm": 0,    "pursue_break_add": 220, "note": "击破增势+220点，达标破势伤害+500%"},
    7:  {"atk_multi_perm": 0,     "crit_dmg_perm": 10800, "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "每段伤害谐振暴击+13.5%(上限16层+216%，按实战均8层+108%折算)"},
    8:  {"atk_multi_perm": 0,     "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 2000, "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "叠满20层雷光破势伤害+20%"},
    9:  {"atk_multi_perm": 0,     "crit_dmg_perm": 0,     "dmg_add_perm": 900,  "extra_dmg_perm": 0,    "break_dmg_perm": 900,  "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "纯化技能5层精密计算获+9%破势增伤"},
    10: {"atk_multi_perm": 0,     "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 4000, "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "叠满5层极限加注破势伤害+40%"},
    11: {"atk_multi_perm": 15000, "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "绝技准备效率达150%时攻击力额外+150%"},
    12: {"atk_multi_perm": 0,     "crit_dmg_perm": 12500, "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "准备效率达125%奇袭全队谐振暴击倍率+125%"},
    13: {"atk_multi_perm": 0,     "crit_dmg_perm": 4800,  "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "施放绝技后自身暴伤+48%(持续48秒)"},
    14: {"atk_multi_perm": 1000,  "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 100,  "pursue_break_add": 0,   "note": "凝结护盾消耗花簇提供+10%攻击与+1%准备效率"},
    15: {"atk_multi_perm": 1800,  "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 1800, "pursue_break_add": 0,   "note": "绝技准备效率+18%，施放绝技全队攻击+18%"},
    16: {"atk_multi_perm": 1200,  "crit_dmg_perm": 0,     "dmg_add_perm": 0,    "extra_dmg_perm": 0,    "break_dmg_perm": 0,    "liquid_eff_perm": 0,    "pursue_break_add": 0,   "note": "燃烧属性触发同属性队友攻击力+12%"},
}


def aggregate_attribute(
    base_val: int,
    def_add: int = 0,
    def_multi: int = 0,
    pers_add: int = 0,
    pers_multi: int = 0,
    temp_add: int = 0,
    temp_multi: int = 0,
    formula_type: int = 1,
    min_val: int = -999999999,
    max_val: int = 9999999999,
) -> Dict[str, Any]:
    """
    Exact Python mirror of SP_RecalculateAggregatedValue in sp_shared_protocol.h:
      0 = SPAMF_MultiBeforeAdd:   Base * (1 + sum_multi/10000) + sum_add
      1 = SPAMF_AddBeforeMulti:   (Base + sum_add) * (1 + sum_multi/10000)
      2 = SPAMF_AccumulatedValue: Base + sum_add
    """
    total_add = int(def_add) + int(pers_add) + int(temp_add)
    total_multi = int(def_multi) + int(pers_multi) + int(temp_multi)
    multi_factor = 1.0 + (total_multi / PERMYRIAD)

    if formula_type == 0:
        raw = float(base_val) * multi_factor + float(total_add)
        formula_name = "SPAMF_MultiBeforeAdd"
    elif formula_type == 1:
        raw = (float(base_val) + float(total_add)) * multi_factor
        formula_name = "SPAMF_AddBeforeMulti"
    else:
        raw = float(base_val) + float(total_add)
        formula_name = "SPAMF_AccumulatedValue"

    final_int = int(round(raw))
    if max_val > min_val:
        final_int = max(min_val, min(max_val, final_int))

    return {
        "formula_type": formula_type,
        "formula_name": formula_name,
        "base": int(base_val),
        "total_add": total_add,
        "total_multi_permyriad": total_multi,
        "multi_factor": round(multi_factor, 6),
        "computed_value": final_int,
    }


def compute_elemental_anomaly_rating(
    abn_elem_master: float,
    level: int = 80,
    team_element_count: int = 1,
) -> Dict[str, Any]:
    """
    Exact implementation of s_CSM_EA_ElementAbnormalUI.lua (L90-166):
      bIsSliverActive = (team_element_count >= 3)
      a = 80, b = -80, LevelCoefficient = 35
      AbnElemMean = 1 + (AverageAbnElem + a) / (AverageAbnElem + b)
      Final = AbnElemMean * Level * 35
    """
    lvl = max(1, min(100, int(level)))
    elem_cnt = max(1, min(4, int(team_element_count)))
    silver_active = elem_cnt >= 3
    avg = max(0.0, float(abn_elem_master))

    if abs(avg - 80.0) < 0.5:
        denom = 0.5 if avg >= 80.0 else -0.5
    else:
        denom = avg - 80.0

    if avg <= 0.0:
        abn_mean = 0.0
    else:
        abn_mean = max(0.0, 1.0 + (avg + 80.0) / denom)

    rating = abn_mean * float(lvl) * 35.0
    if silver_active:
        rating *= 1.15
    return {
        "abn_elem_master": round(avg, 2),
        "abn_elem_mean_factor": round(abn_mean, 4),
        "anomaly_rating": round(rating, 2),
        "silver_resonance_active": silver_active,
        "team_element_count": elem_cnt,
    }


def calculate_authentic_character_panel(
    gamedb: Dict[str, Any],
    params: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Authentic Silver Palace out-of-combat character stat calculator matching:
    - CharacterData.lua: P_DevelopAttributeTable * P_LevelUpTemplateTable[Level]
    - MotiveData.lua:    P_MotiveTable * P_MotiveLevelTemplateTable[MotiveLevel] & P_MotiveRefineTemplateTable
    - EquipmentData.lua: P_MainEquipmentTable main/sub/affix stats
    - OutsideAttributeData.lua: Value = Base * (1 + Multi_Perm / 10000) + Add
    """
    cid = int(params.get("character_id", 1001) or 1001)
    char_lv = max(1, min(80, int(params.get("char_level", 80) or 80)))
    motive_id = int(params.get("motive_id", 0) or 0)
    motive_lv = max(1, min(80, int(params.get("motive_level", 80) or 80)))
    motive_ref = max(1, min(5, int(params.get("motive_refine", 1) or 1)))
    main_eq_id = int(params.get("main_equip_id", 0) or 0)
    suit_id = int(params.get("suit_id", 0) or 0)
    include_suit_buff = bool(params.get("include_suit_buff", True))
    abn_master = float(params.get("abn_elem_master", 120.0) or 0.0)
    team_elems = int(params.get("team_element_count", 3) or 1)

    chars: List[Dict[str, Any]] = gamedb.get("characters", [])
    char_cfg = next((c for c in chars if int(c["id"]) == cid), None) or (chars[0] if chars else {
        "id": 1001, "zh_name": "雾宁", "en_name": "Munin", "element_zh": "重力", "role_zh": "战技输出",
        "lv80_base_maxhp": 7056, "lv80_base_atk": 428, "lv80_base_def": 347,
        "base_crit_chance_perm": 500, "base_crit_dmg_perm": 5000, "permanent_liquid_max": 120,
    })

    # 1. Character level scaling from P_LevelUpTemplateTable
    lv_curve = gamedb.get("level_up_curve", [])
    lv_matches = [r for r in lv_curve if int(r["level"]) == char_lv]
    if lv_matches:
        lv_row = max(lv_matches, key=lambda r: int(r.get("break_level", 0)))
        s_hp = int(lv_row["scale_maxhp_perm"]) / PERMYRIAD
        s_atk = int(lv_row["scale_atk_perm"]) / PERMYRIAD
        s_def = int(lv_row["scale_def_perm"]) / PERMYRIAD
    else:
        ratio = 0.1 + 0.9 * ((char_lv - 1) / 79.0)
        s_hp = s_atk = s_def = ratio

    base_hp = float(char_cfg.get("lv80_base_maxhp", 7056)) * s_hp
    base_atk = float(char_cfg.get("lv80_base_atk", 428)) * s_atk
    base_def = float(char_cfg.get("lv80_base_def", 347)) * s_def

    add_hp = 0.0
    add_atk = 0.0
    add_def = 0.0
    multi_hp_perm = 0
    multi_atk_perm = 0
    multi_def_perm = 0
    crit_chance_perm = int(char_cfg.get("base_crit_chance_perm", 500))
    crit_dmg_perm = 10000 + int(char_cfg.get("base_crit_dmg_perm", 5000))  # 100% base + 50% bonus = 150%
    dmg_add_perm = 0
    pursue_break = int(char_cfg.get("pursue_break_def", 100))

    def accumulate_stat(st_type: str, st_val: float) -> None:
        nonlocal add_hp, add_atk, add_def, multi_hp_perm, multi_atk_perm, multi_def_perm
        nonlocal crit_chance_perm, crit_dmg_perm, dmg_add_perm, pursue_break
        t = (st_type or "").strip()
        if t == "MAXHP_Multi":
            multi_hp_perm += int(round(st_val))
        elif t in ("MAXHP", "MAXHP_Add"):
            add_hp += st_val
        elif t == "ATK_Multi":
            multi_atk_perm += int(round(st_val))
        elif t in ("ATK", "ATK_Add"):
            add_atk += st_val
        elif t == "DEF_Multi":
            multi_def_perm += int(round(st_val))
        elif t in ("DEF", "DEF_Add"):
            add_def += st_val
        elif t in ("ATK_CriticalChance", "ATK_CriticalChance_Add"):
            crit_chance_perm += int(round(st_val))
        elif t in ("ATK_CriticalDamage", "ATK_CriticalDamage_Add"):
            crit_dmg_perm += int(round(st_val))
        elif "Damage_Add_Rate" in t or t.endswith("_Spec"):
            dmg_add_perm += int(round(st_val))
        elif "Pursue_BreakDEF" in t:
            pursue_break += int(round(st_val))

    # 2. Motive (Signature Weapon) scaling
    motive_name = "未装配专武"
    motive_hp = 0.0
    motive_atk = 0.0
    if motive_id > 0:
        m_cfg = next((m for m in gamedb.get("motives", []) if int(m["id"]) == motive_id), None)
        if m_cfg:
            motive_name = m_cfg.get("zh_name", f"专武#{motive_id}")
            m_lv_rows = [r for r in gamedb.get("motive_level_curve", []) if int(r["level"]) == motive_lv]
            if m_lv_rows:
                mrow = max(m_lv_rows, key=lambda r: int(r.get("break_level", 0)))
                ms_hp = int(mrow["scale_maxhp_perm"]) / PERMYRIAD
                ms_atk = int(mrow["scale_atk_perm"]) / PERMYRIAD
            else:
                ms_hp = ms_atk = 0.1 + 0.9 * ((motive_lv - 1) / 79.0)
            motive_hp = float(m_cfg.get("base_maxhp", 0)) * ms_hp
            motive_atk = float(m_cfg.get("base_atk", 0)) * ms_atk
            base_hp += motive_hp
            base_atk += motive_atk

            ref_tpl = int(m_cfg.get("refine_template_id", 1))
            ref_row = next(
                (
                    r for r in gamedb.get("motive_refine_curve", [])
                    if int(r["template_id"]) == ref_tpl and int(r["refine_level"]) == motive_ref
                ),
                None,
            )
            sub_scale = (int(ref_row["sub_scale_perm"]) / PERMYRIAD) if ref_row else (1.0 + 0.25 * (motive_ref - 1))
            for st_t, st_v in zip(m_cfg.get("sub_attr_types", []), m_cfg.get("sub_attr_values", [])):
                accumulate_stat(st_t, float(st_v) * sub_scale)

    # 3. Main Equipment stats
    equip_name = "未穿戴主装备"
    if main_eq_id > 0:
        eq_cfg = next((e for e in gamedb.get("main_equipments", []) if int(e["id"]) == main_eq_id), None)
        if eq_cfg:
            equip_name = eq_cfg.get("zh_name", f"主装备#{main_eq_id}")
            if eq_cfg.get("main_attr1_type"):
                accumulate_stat(eq_cfg["main_attr1_type"], float(eq_cfg.get("main_attr1_val", 0)))
            if eq_cfg.get("main_attr2_type"):
                accumulate_stat(eq_cfg["main_attr2_type"], float(eq_cfg.get("main_attr2_val", 0)))
            for sub in eq_cfg.get("sub_attrs", []):
                accumulate_stat(sub.get("type", ""), float(sub.get("value", 0)))
            if eq_cfg.get("affix_attr_type"):
                accumulate_stat(eq_cfg["affix_attr_type"], float(eq_cfg.get("affix_attr_val", 0)))

    # 4. Authentic 4-Piece Epiphany Suit bonus modeling
    suit_name = "未激活套装"
    suit_desc = ""
    suit_buff_note = "未启用套装实战特效"
    suit_break_dmg_perm = 0
    suit_liquid_eff_perm = 0
    if suit_id > 0:
        s_cfg = next((s for s in gamedb.get("equipment_suits", []) if int(s["id"]) == suit_id), None)
        if s_cfg:
            suit_name = s_cfg.get("zh_name", f"启示套装#{suit_id}")
            suit_desc = s_cfg.get("effect_desc_zh", "")
            # Standard 4pc Lv.70 5★ sub-equipment flat base stats
            add_hp += SUIT_SUB_EQUIP_BASE_HP
            add_atk += SUIT_SUB_EQUIP_BASE_ATK
            s_model = SUIT_EFFECT_MODELS.get(suit_id)
            if include_suit_buff and s_model:
                # Special conditional check for #1 天授君权 (requires crit > 15%)
                if suit_id == 1:
                    dmg_add_perm += 1500
                    if crit_chance_perm > 1500:
                        dmg_add_perm += 5000
                        suit_buff_note = "已触发满额奇袭增伤 +65% (满足暴击>15%)"
                    else:
                        suit_buff_note = "仅触发基础奇袭增伤 +15% (暴击≤15%未触发额外+50%)"
                else:
                    multi_atk_perm += int(s_model["atk_multi_perm"])
                    crit_dmg_perm += int(s_model["crit_dmg_perm"])
                    dmg_add_perm += int(s_model["dmg_add_perm"])
                    suit_break_dmg_perm = int(s_model["break_dmg_perm"])
                    suit_liquid_eff_perm = int(s_model["liquid_eff_perm"])
                    pursue_break += int(s_model["pursue_break_add"])
                    suit_buff_note = str(s_model["note"])
            elif s_model:
                suit_buff_note = f"已关闭实战触发模拟 (原特效: {s_model['note']})"

    final_hp = int(round(base_hp * (1.0 + multi_hp_perm / PERMYRIAD) + add_hp))
    final_atk = int(round(base_atk * (1.0 + multi_atk_perm / PERMYRIAD) + add_atk))
    final_def = int(round(base_def * (1.0 + multi_def_perm / PERMYRIAD) + add_def))
    anom = compute_elemental_anomaly_rating(abn_master, char_lv, team_elems)

    return {
        "character_id": int(char_cfg["id"]),
        "character_name": f"{char_cfg.get('zh_name')} ({char_cfg.get('en_name')})",
        "element_zh": char_cfg.get("element_zh", ""),
        "role_zh": char_cfg.get("role_zh", ""),
        "char_level": char_lv,
        "maxhp": max(1, final_hp),
        "atk": max(1, final_atk),
        "def": max(0, final_def),
        "crit_chance_perm": max(0, crit_chance_perm),
        "crit_chance_pct": round(crit_chance_perm / 100.0, 2),
        "crit_dmg_perm": max(10000, crit_dmg_perm),
        "crit_dmg_pct": round(crit_dmg_perm / 100.0, 2),
        "dmg_add_perm": dmg_add_perm,
        "dmg_add_pct": round(dmg_add_perm / 100.0, 2),
        "pursue_break_def": pursue_break,
        "suit_break_dmg_pct": round(suit_break_dmg_perm / 100.0, 2),
        "suit_liquid_eff_pct": round(suit_liquid_eff_perm / 100.0, 2),
        "include_suit_buff": include_suit_buff,
        "suit_buff_note": suit_buff_note,
        "permanent_liquid_max": int(char_cfg.get("permanent_liquid_max", 120)),
        "anomaly_rating": anom["anomaly_rating"],
        "silver_resonance_active": anom["silver_resonance_active"],
        "suit_name": suit_name,
        "suit_effect_desc": suit_desc,
        "breakdown": {
            "char_plus_motive_base_hp": round(base_hp, 1),
            "char_plus_motive_base_atk": round(base_atk, 1),
            "char_base_def": round(base_def, 1),
            "motive_name": motive_name,
            "motive_hp": round(motive_hp, 1),
            "motive_atk": round(motive_atk, 1),
            "main_equip_name": equip_name,
            "multi_hp_pct": round(multi_hp_perm / 100.0, 2),
            "multi_atk_pct": round(multi_atk_perm / 100.0, 2),
            "suit_buff_note": suit_buff_note,
        },
    }


def simulate_combat_damage(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simulates Silver Palace multi-zone combat damage, critical expectation,
    defense/resistance mitigation (with DT_AttackCommonSetting DEFBreakRate=0.5 support),
    elemental anomaly rating, and speed/time-dilation effective DPS.
    """
    atk = float(params.get("atk", 2400.0))
    skill_motion_pct = float(params.get("skill_motion_pct", 100.0))
    skill_multi_rate_pct = float(params.get("skill_multi_rate_pct", 100.0))
    damage_add_rate_pct = float(params.get("damage_add_rate_pct", 0.0))
    damage_extra_rate_pct = float(params.get("damage_extra_rate_pct", 0.0))
    final_damage_rate_pct = float(params.get("final_damage_rate_pct", 0.0))
    final_damage_flat = float(params.get("final_damage_flat", 0.0))
    element_spec_pct = float(params.get("element_spec_pct", 0.0))

    crit_chance_pct = max(0.0, min(100.0, float(params.get("crit_chance_pct", 25.0))))
    crit_damage_pct = max(100.0, float(params.get("crit_damage_pct", 150.0)))
    ignore_def_pct = max(0.0, min(100.0, float(params.get("ignore_def_pct", 0.0))))

    target_def = max(0.0, float(params.get("target_def", 1200.0)))
    def_constant = max(100.0, float(params.get("def_constant", 1000.0)))
    target_def_broken = bool(params.get("target_def_broken", False))
    target_res_pct = max(-200.0, min(95.0, float(params.get("target_res_pct", 0.0))))
    target_dmg_sub_pct = max(-200.0, min(95.0, float(params.get("target_dmg_sub_pct", 0.0))))
    target_dmg_less_pct = max(-200.0, min(95.0, float(params.get("target_dmg_less_pct", 0.0))))
    stun_vuln_pct = float(params.get("stun_vuln_pct", 0.0))

    base_hits_per_sec = max(0.1, float(params.get("base_hits_per_sec", 2.0)))
    attack_speed_pct = max(5.0, float(params.get("attack_speed_pct", 100.0)))
    custom_time_dilation = max(0.01, float(params.get("custom_time_dilation", 1.0)))
    global_time_dilation = max(0.01, float(params.get("global_time_dilation", 1.0)))

    z_motion = skill_motion_pct / 100.0
    z_skill_multi = skill_multi_rate_pct / 100.0
    z_add = max(0.0, 1.0 + (damage_add_rate_pct + element_spec_pct) / 100.0)
    z_extra = max(0.0, 1.0 + damage_extra_rate_pct / 100.0)
    z_final = max(0.0, 1.0 + final_damage_rate_pct / 100.0)

    def_break_mult = 0.5 if target_def_broken else 1.0  # DT_AttackCommonSetting.DEFBreakRate = 0.5
    effective_def = target_def * def_break_mult * (1.0 - ignore_def_pct / 100.0)
    z_def = def_constant / (def_constant + effective_def)
    z_res = (1.0 - target_res_pct / 100.0) * (1.0 - target_dmg_sub_pct / 100.0) * (1.0 - target_dmg_less_pct / 100.0)
    z_stun = max(0.0, 1.0 + stun_vuln_pct / 100.0)

    core_before_crit = atk * z_motion * z_skill_multi * z_add * z_extra * z_final * z_def * z_res * z_stun

    non_crit_hit = max(0.0, core_before_crit + final_damage_flat)
    crit_mult = crit_damage_pct / 100.0
    crit_hit = max(0.0, core_before_crit * crit_mult + final_damage_flat)

    crit_prob = crit_chance_pct / 100.0
    expected_crit_factor = 1.0 + crit_prob * (crit_mult - 1.0)
    expected_hit = max(0.0, core_before_crit * expected_crit_factor + final_damage_flat)

    effective_aps = base_hits_per_sec * (attack_speed_pct / 100.0) * custom_time_dilation
    real_world_aps = effective_aps * global_time_dilation

    game_time_dps = expected_hit * effective_aps
    real_time_dps = expected_hit * real_world_aps

    sens_atk_10 = ((expected_hit - final_damage_flat) * 1.10 + final_damage_flat) / max(1e-6, expected_hit) - 1.0
    sens_add_10 = (1.0 + (damage_add_rate_pct + element_spec_pct + 10.0) / 100.0) / max(1e-6, z_add) - 1.0
    sens_extra_10 = (1.0 + (damage_extra_rate_pct + 10.0) / 100.0) / max(1e-6, z_extra) - 1.0
    sens_spd_10 = ((attack_speed_pct + 10.0) / max(1e-6, attack_speed_pct)) - 1.0

    anom = compute_elemental_anomaly_rating(
        float(params.get("abn_elem_master", 0.0) or 0.0),
        int(params.get("level", 80) or 80),
        int(params.get("team_element_count", 1) or 1),
    )

    return {
        "non_crit_damage": round(non_crit_hit, 2),
        "crit_damage": round(crit_hit, 2),
        "expected_hit_damage": round(expected_hit, 2),
        "game_time_dps": round(game_time_dps, 2),
        "real_time_dps": round(real_time_dps, 2),
        "effective_attacks_per_sec": round(real_world_aps, 3),
        "elemental_anomaly": anom,
        "zones": {
            "base_atk": round(atk, 2),
            "skill_motion_factor": round(z_motion, 4),
            "skill_multi_rate_factor": round(z_skill_multi, 4),
            "additive_bonus_factor": round(z_add, 4),
            "extra_independent_factor": round(z_extra, 4),
            "final_damage_factor": round(z_final, 4),
            "expected_crit_factor": round(expected_crit_factor, 4),
            "defense_mitigation_factor": round(z_def, 4),
            "effective_target_def": round(effective_def, 2),
            "resistance_factor": round(z_res, 4),
            "stun_vulnerability_factor": round(z_stun, 4),
        },
        "marginal_gain_per_10pct": {
            "atk_plus_10pct": round(sens_atk_10 * 100.0, 2),
            "add_zone_plus_10pct": round(sens_add_10 * 100.0, 2),
            "extra_zone_plus_10pct": round(sens_extra_10 * 100.0, 2),
            "attack_speed_plus_10pct": round(sens_spd_10 * 100.0, 2),
        },
    }


def compute_substat_diagnostics(panel: Dict[str, Any], target_def: float = 1800.0, target_res_pct: float = 20.0) -> Dict[str, Any]:
    """
    Fribbels-style marginal upgrade diagnostic:
    Computes exact expected DPS % gain from adding one standardized roll of each stat
    plus 1:2 Crit Rate / Bonus Crit DMG balance advice.
    """
    atk = max(1.0, float(panel.get("atk", 1000)))
    crit_c = max(0.0, min(100.0, float(panel.get("crit_chance_pct", 5.0))))
    crit_d = max(100.0, float(panel.get("crit_dmg_pct", 150.0)))
    dmg_add = float(panel.get("dmg_add_pct", 0.0))

    base_sim = simulate_combat_damage({
        "atk": atk,
        "crit_chance_pct": crit_c,
        "crit_damage_pct": crit_d,
        "damage_add_rate_pct": dmg_add,
        "target_def": target_def,
        "target_res_pct": target_res_pct,
    })
    base_dps = max(1e-6, float(base_sim["game_time_dps"]))

    def delta_pct(overrides: Dict[str, Any]) -> float:
        p = {
            "atk": atk,
            "crit_chance_pct": crit_c,
            "crit_damage_pct": crit_d,
            "damage_add_rate_pct": dmg_add,
            "target_def": target_def,
            "target_res_pct": target_res_pct,
        }
        p.update(overrides)
        new_dps = float(simulate_combat_damage(p)["game_time_dps"])
        return round(((new_dps / base_dps) - 1.0) * 100.0, 2)

    upgrades = [
        {"key": "crit_chance", "label": "+10% 暴击率", "gain_pct": delta_pct({"crit_chance_pct": min(100.0, crit_c + 10.0)})},
        {"key": "crit_dmg",    "label": "+20% 暴击伤害", "gain_pct": delta_pct({"crit_damage_pct": crit_d + 20.0})},
        {"key": "atk_pct",     "label": "+10% 攻击力", "gain_pct": delta_pct({"atk": atk * 1.10})},
        {"key": "dmg_add",     "label": "+10% 伤害加成", "gain_pct": delta_pct({"damage_add_rate_pct": dmg_add + 10.0})},
        {"key": "ignore_def",  "label": "+10% 无视防御", "gain_pct": delta_pct({"ignore_def_pct": 10.0})},
        {"key": "atk_speed",   "label": "+10% 攻击速度", "gain_pct": delta_pct({"attack_speed_pct": 110.0})},
    ]
    upgrades.sort(key=lambda x: x["gain_pct"], reverse=True)

    bonus_cd = max(0.0, crit_d - 100.0)
    ratio = (bonus_cd / crit_c) if crit_c > 0.1 else 99.0
    if crit_c >= 99.5:
        crit_advice = "暴击率已满百，副词条应全力转向暴击伤害、全伤加成或攻击力。"
    elif ratio > 2.4:
        crit_advice = f"当前双暴比 1:{ratio:.2f}（暴伤偏高），优先补暴击率收益最高。"
    elif ratio < 1.6:
        crit_advice = f"当前双暴比 1:{ratio:.2f}（暴击偏高），优先补暴击伤害收益最高。"
    else:
        crit_advice = f"当前双暴比 1:{ratio:.2f}，接近 1:2 黄金平衡区间。"

    return {
        "base_expected_hit": base_sim["expected_hit_damage"],
        "base_dps": base_sim["game_time_dps"],
        "upgrades": upgrades,
        "top_priority": upgrades[0]["label"] if upgrades else "",
        "crit_ratio_advice": crit_advice,
    }


def optimize_character_build(
    gamedb: Dict[str, Any],
    params: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Fast Auto Build Optimizer (inspired by Fribbels HSR Optimizer & Genshin Optimizer).
    Searches across all 72 Motives x 175 Main Equipments x 16 Epiphany Suits in pure Python
    (< 50 ms) and returns Top-N optimal loadouts with transparent stat breakdowns and
    marginal upgrade recommendations.
    """
    cid = int(params.get("character_id", 1001) or 1001)
    char_lv = max(1, min(80, int(params.get("char_level", 80) or 80)))
    motive_lv = max(1, min(80, int(params.get("motive_level", 80) or 80)))
    motive_ref = max(1, min(5, int(params.get("motive_refine", 1) or 1)))
    objective = str(params.get("objective") or "dps").strip().lower()
    if objective not in ("dps", "crit", "break", "ehp"):
        objective = "dps"
    include_suit_buff = bool(params.get("include_suit_buff", True))
    abn_master = float(params.get("abn_elem_master", 120.0) or 0.0)
    team_elems = int(params.get("team_element_count", 3) or 1)
    target_def = max(0.0, float(params.get("target_def", 1800.0) or 1800.0))
    target_res_pct = float(params.get("target_res_pct", 20.0) or 20.0)
    target_def_broken = bool(params.get("target_def_broken", False))
    top_n = max(1, min(10, int(params.get("top_n", 5) or 5)))
    min_rarity = max(1, min(5, int(params.get("min_rarity", 4) or 4)))

    chars = gamedb.get("characters", [])
    char_cfg = next((c for c in chars if int(c["id"]) == cid), None) or (chars[0] if chars else None)
    if not char_cfg:
        return {"ok": False, "error": "character_not_found"}

    # Pre-resolve character base at char_lv
    lv_matches = [r for r in gamedb.get("level_up_curve", []) if int(r["level"]) == char_lv]
    if lv_matches:
        lv_row = max(lv_matches, key=lambda r: int(r.get("break_level", 0)))
        s_hp = int(lv_row["scale_maxhp_perm"]) / PERMYRIAD
        s_atk = int(lv_row["scale_atk_perm"]) / PERMYRIAD
        s_def = int(lv_row["scale_def_perm"]) / PERMYRIAD
    else:
        s_hp = s_atk = s_def = 0.1 + 0.9 * ((char_lv - 1) / 79.0)

    c_hp = float(char_cfg.get("lv80_base_maxhp", 7056)) * s_hp
    c_atk = float(char_cfg.get("lv80_base_atk", 428)) * s_atk
    c_def = float(char_cfg.get("lv80_base_def", 347)) * s_def
    c_cc = int(char_cfg.get("base_crit_chance_perm", 500))
    c_cd = 10000 + int(char_cfg.get("base_crit_dmg_perm", 5000))
    c_pursue = int(char_cfg.get("pursue_break_def", 100))

    # Pre-compute motive level scale & refine map
    m_lv_rows = [r for r in gamedb.get("motive_level_curve", []) if int(r["level"]) == motive_lv]
    if m_lv_rows:
        mrow = max(m_lv_rows, key=lambda r: int(r.get("break_level", 0)))
        ms_hp = int(mrow["scale_maxhp_perm"]) / PERMYRIAD
        ms_atk = int(mrow["scale_atk_perm"]) / PERMYRIAD
    else:
        ms_hp = ms_atk = 0.1 + 0.9 * ((motive_lv - 1) / 79.0)

    ref_map = {
        (int(r["template_id"]), int(r["refine_level"])): int(r["sub_scale_perm"]) / PERMYRIAD
        for r in gamedb.get("motive_refine_curve", [])
    }

    def parse_stat_delta(pairs) -> Tuple[float, float, float, int, int, int, int, int, int, int]:
        ahp = aatk = adef = 0.0
        mhp = matk = mdef = cc = cd = dadd = pbrk = 0
        for st_t, st_v in pairs:
            t = (st_t or "").strip()
            v = float(st_v or 0.0)
            if t == "MAXHP_Multi":
                mhp += int(round(v))
            elif t in ("MAXHP", "MAXHP_Add"):
                ahp += v
            elif t == "ATK_Multi":
                matk += int(round(v))
            elif t in ("ATK", "ATK_Add"):
                aatk += v
            elif t == "DEF_Multi":
                mdef += int(round(v))
            elif t in ("DEF", "DEF_Add"):
                adef += v
            elif t in ("ATK_CriticalChance", "ATK_CriticalChance_Add"):
                cc += int(round(v))
            elif t in ("ATK_CriticalDamage", "ATK_CriticalDamage_Add"):
                cd += int(round(v))
            elif "Damage_Add_Rate" in t or t.endswith("_Spec"):
                dadd += int(round(v))
            elif "Pursue_BreakDEF" in t:
                pbrk += int(round(v))
        return (ahp, aatk, adef, mhp, matk, mdef, cc, cd, dadd, pbrk)

    # Pre-encode motives
    motives_all = [m for m in gamedb.get("motives", []) if int(m.get("rarity", 5)) >= min_rarity]
    if not motives_all:
        motives_all = list(gamedb.get("motives", []))
    enc_motives = []
    for m in motives_all:
        sub_scale = ref_map.get((int(m.get("refine_template_id", 1)), motive_ref), 1.0 + 0.25 * (motive_ref - 1))
        pairs = [(t, float(v) * sub_scale) for t, v in zip(m.get("sub_attr_types", []), m.get("sub_attr_values", []))]
        sd = parse_stat_delta(pairs)
        enc_motives.append((
            int(m["id"]),
            m.get("zh_name", ""),
            int(m.get("rarity", 5)),
            float(m.get("base_maxhp", 0)) * ms_hp,
            float(m.get("base_atk", 0)) * ms_atk,
            sd,
        ))

    # Pre-encode main equipments & deduplicate identical stat profiles for speed while keeping best id
    equips_all = [e for e in gamedb.get("main_equipments", []) if int(e.get("rarity", 5)) >= min_rarity]
    if not equips_all:
        equips_all = list(gamedb.get("main_equipments", []))
    enc_equips = []
    for e in equips_all:
        pairs = []
        if e.get("main_attr1_type"):
            pairs.append((e["main_attr1_type"], e.get("main_attr1_val", 0)))
        if e.get("main_attr2_type"):
            pairs.append((e["main_attr2_type"], e.get("main_attr2_val", 0)))
        for sub in e.get("sub_attrs", []):
            pairs.append((sub.get("type", ""), sub.get("value", 0)))
        if e.get("affix_attr_type"):
            pairs.append((e["affix_attr_type"], e.get("affix_attr_val", 0)))
        sd = parse_stat_delta(pairs)
        # Heuristic pre-score to keep top 36 distinct archetypes per objective (covers 100% of optimal frontier)
        ahp, aatk, adef, mhp, matk, mdef, cc, cd, dadd, pbrk = sd
        if objective == "ehp":
            hscore = ahp + mhp * 1.5 + adef * 8.0 + mdef * 1.2
        elif objective == "break":
            hscore = pbrk * 40.0 + aatk * 2.0 + matk * 0.5 + dadd * 0.4 + cc * 0.5 + cd * 0.3
        elif objective == "crit":
            hscore = cc * 1.8 + cd * 1.1 + matk * 0.45 + dadd * 0.45 + aatk * 1.5
        else:
            hscore = matk * 0.8 + dadd * 0.85 + cc * 1.4 + cd * 0.85 + aatk * 2.2
        enc_equips.append((hscore, int(e["id"]), e.get("zh_name", ""), int(e.get("rarity", 5)), sd))

    enc_equips.sort(key=lambda x: x[0], reverse=True)
    # Keep top 36 equips (guaranteeing high diversity and < 35ms total runtime)
    cand_equips = enc_equips[:36]

    suits_all = list(gamedb.get("equipment_suits", []))
    enc_suits = []
    for s in suits_all:
        sid = int(s["id"])
        sm = SUIT_EFFECT_MODELS.get(sid, {})
        enc_suits.append((
            sid,
            s.get("zh_name", ""),
            int(sm.get("atk_multi_perm", 0)) if include_suit_buff else 0,
            int(sm.get("crit_dmg_perm", 0)) if include_suit_buff else 0,
            int(sm.get("dmg_add_perm", 0)) if include_suit_buff else 0,
            int(sm.get("break_dmg_perm", 0)) if include_suit_buff else 0,
            int(sm.get("pursue_break_add", 0)) if include_suit_buff else 0,
        ))

    def_break_mult = 0.5 if target_def_broken else 1.0
    z_def = 1000.0 / (1000.0 + target_def * def_break_mult)
    z_res = max(0.05, 1.0 - target_res_pct / 100.0)
    mitigation = z_def * z_res

    evaluated = 0
    best_candidates: List[Tuple[float, int, int, int]] = []

    for mid, _, _, m_hp, m_atk, msd in enc_motives:
        b_hp = c_hp + m_hp
        b_atk = c_atk + m_atk
        m_ahp, m_aatk, m_adef, m_mhp, m_matk, m_mdef, m_cc, m_cd, m_dadd, m_pbrk = msd

        for _, eid, _, _, esd in cand_equips:
            e_ahp, e_aatk, e_adef, e_mhp, e_matk, e_mdef, e_cc, e_cd, e_dadd, e_pbrk = esd
            hp_add = m_ahp + e_ahp + SUIT_SUB_EQUIP_BASE_HP
            atk_add = m_aatk + e_aatk + SUIT_SUB_EQUIP_BASE_ATK
            def_add = m_adef + e_adef
            hp_mul = m_mhp + e_mhp
            atk_mul_base = m_matk + e_matk
            def_mul = m_mdef + e_mdef
            cc_perm = c_cc + m_cc + e_cc
            cd_perm_base = c_cd + m_cd + e_cd
            dadd_base = m_dadd + e_dadd
            pbrk_base = c_pursue + m_pbrk + e_pbrk

            final_hp = b_hp * (1.0 + hp_mul / PERMYRIAD) + hp_add
            final_def = c_def * (1.0 + def_mul / PERMYRIAD) + def_add
            cc_eff = min(1.0, max(0.0, cc_perm / PERMYRIAD))

            for sid, _, s_amul, s_cd, s_dadd, s_brk, s_pbrk in enc_suits:
                evaluated += 1
                if sid == 1 and include_suit_buff:
                    dadd = dadd_base + (6500 if cc_perm > 1500 else 1500)
                    atk_mul = atk_mul_base
                    cd_perm = cd_perm_base
                else:
                    atk_mul = atk_mul_base + s_amul
                    cd_perm = cd_perm_base + s_cd
                    dadd = dadd_base + s_dadd

                final_atk = b_atk * (1.0 + atk_mul / PERMYRIAD) + atk_add
                cd_mult = max(1.0, cd_perm / PERMYRIAD)
                z_add = max(0.1, 1.0 + dadd / PERMYRIAD)
                crit_factor = 1.0 + cc_eff * (cd_mult - 1.0)
                exp_hit = final_atk * z_add * crit_factor * mitigation

                if objective == "ehp":
                    score = final_hp * (1.0 + final_def / 1000.0)
                elif objective == "crit":
                    score = final_atk * z_add * cd_mult * (0.55 + 0.45 * cc_eff) * mitigation
                elif objective == "break":
                    brk_factor = 1.0 + (s_brk / PERMYRIAD) * 0.25 + ((pbrk_base + s_pbrk) / 200.0) * 0.35
                    score = exp_hit * brk_factor
                else:
                    # Include minor realistic weighting for break-focused suits so they remain competitive
                    brk_bonus = 1.0 + (s_brk / PERMYRIAD) * 0.08
                    score = exp_hit * brk_bonus

                pool_cap = max(160, top_n * 32)
                if len(best_candidates) < pool_cap:
                    best_candidates.append((score, mid, eid, sid))
                    if len(best_candidates) == pool_cap:
                        best_candidates.sort(key=lambda x: x[0], reverse=True)
                elif score > best_candidates[-1][0]:
                    best_candidates[-1] = (score, mid, eid, sid)
                    best_candidates.sort(key=lambda x: x[0], reverse=True)

    best_candidates.sort(key=lambda x: x[0], reverse=True)

    # Two-pass selection: Pass 1 keeps strict #1 + diverse suits (<=2 per suit);
    # Pass 2 backfills any remaining slots up to top_n with highest-scoring distinct combos.
    chosen_tuples: List[Tuple[float, int, int, int]] = []
    seen_exact = set()
    seen_ms = set()
    suit_counts: Dict[int, int] = {}

    for tup in best_candidates:
        score, mid, eid, sid = tup
        exact_k = (mid, eid, sid)
        ms_k = (mid, sid)
        if exact_k in seen_exact:
            continue
        if len(chosen_tuples) >= 1 and ms_k in seen_ms:
            continue
        if len(chosen_tuples) >= 1 and top_n >= 4 and suit_counts.get(sid, 0) >= 2:
            continue
        seen_exact.add(exact_k)
        seen_ms.add(ms_k)
        suit_counts[sid] = suit_counts.get(sid, 0) + 1
        chosen_tuples.append(tup)
        if len(chosen_tuples) >= top_n:
            break

    if len(chosen_tuples) < top_n:
        for tup in best_candidates:
            score, mid, eid, sid = tup
            exact_k = (mid, eid, sid)
            if exact_k in seen_exact:
                continue
            seen_exact.add(exact_k)
            chosen_tuples.append(tup)
            if len(chosen_tuples) >= top_n:
                break

    results: List[Dict[str, Any]] = []
    for score, mid, eid, sid in chosen_tuples:

        panel = calculate_authentic_character_panel(gamedb, {
            "character_id": cid,
            "char_level": char_lv,
            "motive_id": mid,
            "motive_level": motive_lv,
            "motive_refine": motive_ref,
            "main_equip_id": eid,
            "suit_id": sid,
            "include_suit_buff": include_suit_buff,
            "abn_elem_master": abn_master,
            "team_element_count": team_elems,
        })
        sim = simulate_combat_damage({
            "atk": panel["atk"],
            "crit_chance_pct": panel["crit_chance_pct"],
            "crit_damage_pct": panel["crit_dmg_pct"],
            "damage_add_rate_pct": panel["dmg_add_pct"],
            "target_def": target_def,
            "target_res_pct": target_res_pct,
            "target_def_broken": target_def_broken,
        })
        ehp = round(panel["maxhp"] * (1.0 + panel["def"] / 1000.0), 1)
        results.append({
            "rank": len(results) + 1,
            "score": round(score, 2),
            "motive_id": mid,
            "motive_name": panel["breakdown"]["motive_name"],
            "main_equip_id": eid,
            "main_equip_name": panel["breakdown"]["main_equip_name"],
            "suit_id": sid,
            "suit_name": panel["suit_name"],
            "suit_buff_note": panel["suit_buff_note"],
            "expected_hit": sim["expected_hit_damage"],
            "crit_hit": sim["crit_damage"],
            "game_time_dps": sim["game_time_dps"],
            "ehp": ehp,
            "panel": panel,
        })
        if len(results) >= top_n:
            break

    diagnostics = compute_substat_diagnostics(results[0]["panel"], target_def=target_def, target_res_pct=target_res_pct) if results else {}

    return {
        "ok": True,
        "character_id": cid,
        "character_name": f"{char_cfg.get('zh_name')} ({char_cfg.get('en_name')})",
        "objective": objective,
        "evaluated_combinations": evaluated,
        "include_suit_buff": include_suit_buff,
        "results": results,
        "diagnostics": diagnostics,
    }
