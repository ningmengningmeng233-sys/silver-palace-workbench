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
from typing import Dict, Any, List, Optional

PERMYRIAD = 10000.0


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

    # 4. 4-Piece Epiphany Suit bonus preview
    suit_name = "未激活套装"
    suit_desc = ""
    if suit_id > 0:
        s_cfg = next((s for s in gamedb.get("equipment_suits", []) if int(s["id"]) == suit_id), None)
        if s_cfg:
            suit_name = s_cfg.get("zh_name", f"启示套装#{suit_id}")
            suit_desc = s_cfg.get("effect_desc_zh", "")
            # 4-pieceLv70 5★ baseline sub-equipment stats + suit combat bonus approximation
            add_hp += 2400.0
            add_atk += 180.0
            dmg_add_perm += 1500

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
