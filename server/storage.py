"""
SQLite Persistence Layer for Silver Palace Numerical Testing Platform:
- Built-in & Custom Numerical Test Presets
- Full 309-Attribute Entity Snapshots & Diff Comparison
- Reconstructed UDataToolClient GM Command Queue & Execution History
- Numerical Modification Audit Trail
"""
from __future__ import annotations
import os
import json
import time
import sqlite3
import threading
from typing import Dict, Any, List, Optional


BUILTIN_PRESETS: List[Dict[str, Any]] = [
    {
        "name": "【秒杀压测】一刀999W伤害 + 满暴击 + 100%无视防御",
        "category": "combat_qa",
        "description": "用于快速跳过Boss阶段或验证伤害上限溢出：ATK=999,999、暴击率100%、暴伤500%、无视防御100%、最终伤害倍率+300%，全部锁定。",
        "payload": {
            "speed": {},
            "items": [
                {"attr_id": 7,   "op": "direct", "value": 999999, "locked": 1},  # ATK
                {"attr_id": 101, "op": "direct", "value": 10000,  "locked": 1},  # ATK_CriticalChance 100%
                {"attr_id": 102, "op": "direct", "value": 50000,  "locked": 1},  # ATK_CriticalDamage 500%
                {"attr_id": 105, "op": "direct", "value": 10000,  "locked": 1},  # ATK_IgnoreTargetDefence 100%
                {"attr_id": 159, "op": "direct", "value": 30000,  "locked": 1},  # ATK_FinalDamage_Add_Rate +300%
            ],
        },
    },
    {
        "name": "【无敌木桩】无限生命锁血 + 百万护盾 + 高韧性防打断",
        "category": "survival_qa",
        "description": "适合测试Boss连招机制与受击动作：锁定MAXHP/HP=999,999，单体与队伍护盾=500,000，全伤害减免80%。",
        "payload": {
            "speed": {},
            "items": [
                {"attr_id": 1,   "op": "direct", "value": 999999, "locked": 1},  # MAXHP
                {"attr_id": 2,   "op": "direct", "value": 999999, "locked": 1},  # HP (60Hz lock)
                {"attr_id": 180, "op": "direct", "value": 500000, "locked": 1},  # SHIELD
                {"attr_id": 181, "op": "direct", "value": 500000, "locked": 1},  # SHIELD_SINGLE
                {"attr_id": 29,  "op": "direct", "value": 50000,  "locked": 1},  # DEF
                {"attr_id": 33,  "op": "direct", "value": 99999,  "locked": 1},  # DEF_Tenacity
                {"attr_id": 124, "op": "direct", "value": 8000,   "locked": 1},  # DEF_Damage_Sub_Rate 80%
            ],
        },
    },
    {
        "name": "【高速跑图】2.5倍移速 + 1.8倍全局加速 + 坐骑零体力消耗",
        "category": "speed_traversal",
        "description": "大世界跑图与任务流程回归专用：MoveSpeedRatio=250%，MaxWalkSpeed=1500，全局时间流速1.8x，坐骑体力消耗倍率=0。",
        "payload": {
            "speed": {
                "global_time_dilation": 1.8,
                "lock_global": 1,
                "max_walk_speed": 1500.0,
                "lock_walk": 1,
            },
            "items": [
                {"attr_id": 96,  "op": "direct", "value": 25000, "locked": 1},   # MoveSpeedRatio 2.5x
                {"attr_id": 97,  "op": "direct", "value": 20000, "locked": 1},   # TurnAroundSpeedRatio 2.0x
                {"attr_id": 269, "op": "direct", "value": 0,     "locked": 1},   # HorseStaminaCostModifier 0%
            ],
        },
    },
    {
        "name": "【逐帧判定审视】0.20倍子弹时间慢放 (动作/特效/受击框核验)",
        "category": "frame_audit",
        "description": "战斗策划/动作策划审视技能前摇、受击盒与特效同步帧：全局时间膨胀锁定0.20x，角色自身流速1.0x。",
        "payload": {
            "speed": {
                "global_time_dilation": 0.20,
                "lock_global": 1,
                "custom_time_dilation": 1.0,
                "lock_custom": 0,
            },
            "items": [],
        },
    },
    {
        "name": "【多乘区倍率基准】全技能Multi倍率×3.0 + Extra独立乘区+100% + 暴伤300%",
        "category": "multiplier_balance",
        "description": "验证SPDamageCalculation独立乘区公式：普攻/蓄力/主动/处决/终结/连携Multi_Rate均设为30000(3.0x)，全伤害Extra_Rate=+100%，暴伤=300%。",
        "payload": {
            "speed": {},
            "items": [
                {"attr_id": 274, "op": "direct", "value": 30000, "locked": 1},  # ATK_BasicAttack_Multi_Rate 3.0x
                {"attr_id": 275, "op": "direct", "value": 30000, "locked": 1},  # ATK_ChargedAttack_Multi_Rate 3.0x
                {"attr_id": 276, "op": "direct", "value": 30000, "locked": 1},  # ATK_SelfSkill_Multi_Rate 3.0x
                {"attr_id": 277, "op": "direct", "value": 30000, "locked": 1},  # ATK_Execution_Multi_Rate 3.0x
                {"attr_id": 278, "op": "direct", "value": 30000, "locked": 1},  # ATK_Ultimate_Multi_Rate 3.0x
                {"attr_id": 279, "op": "direct", "value": 30000, "locked": 1},  # ATK_ChainSkill_Multi_Rate 3.0x
                {"attr_id": 280, "op": "direct", "value": 10000, "locked": 1},  # ATK_Damage_Extra_Rate +100%
                {"attr_id": 101, "op": "direct", "value": 10000, "locked": 1},  # ATK_CriticalChance 100%
                {"attr_id": 102, "op": "direct", "value": 30000, "locked": 1},  # ATK_CriticalDamage 300%
            ],
        },
    },
    {
        "name": "【攻速极限手感】2.5倍攻速 + 1.4倍角色独立流速 + 终结技时间膨胀2.0x",
        "category": "speed_feel",
        "description": "测试高频连段取消窗口与DPS上限：AttackSpeedRatio=250%，角色CustomTimeDilation=1.4x，Ultimate_Spec_TimeDilation=200%。",
        "payload": {
            "speed": {
                "global_time_dilation": 1.0,
                "lock_global": 0,
                "custom_time_dilation": 1.4,
                "lock_custom": 1,
            },
            "items": [
                {"attr_id": 172, "op": "direct", "value": 25000, "locked": 1},  # AttackSpeedRatio 2.5x
                {"attr_id": 221, "op": "direct", "value": 20000, "locked": 1},  # Ultimate_Spec_TimeDilation 2.0x
            ],
        },
    },
    {
        "name": "【失衡/眩晕/破部位专项】眩晕效率+400% + 削韧+400% + 部位破坏+400%",
        "category": "stagger_break",
        "description": "测试Boss破韧、处决进入时机与部位破坏掉落：眩晕、硬直削韧、部位破坏加成均+400%，弹反倍率4.0x。",
        "payload": {
            "speed": {},
            "items": [
                {"attr_id": 199, "op": "direct", "value": 40000, "locked": 1},  # ATK_BodyPartBreak_Add_Rate
                {"attr_id": 200, "op": "direct", "value": 40000, "locked": 1},  # ATK_Stun_Add_Rate
                {"attr_id": 204, "op": "direct", "value": 20000, "locked": 1},  # ATK_Stun_Dam_Add_Rate
                {"attr_id": 248, "op": "direct", "value": 40000, "locked": 1},  # ATK_Stagger_Add_Rate
                {"attr_id": 258, "op": "direct", "value": 40000, "locked": 1},  # Counterattack_Multiplier
            ],
        },
    },
    {
        "name": "【七大元素全满】火/冰/雷/重力/辐射/白银/黑铁伤害与异常积蓄+200%",
        "category": "element_test",
        "description": "用于元素反应与异常状态测试：全元素加成率+200%，异常元素精通=1000，异常元素积蓄效率+300%。",
        "payload": {
            "speed": {},
            "items": [
                {"attr_id": 127, "op": "direct", "value": 20000, "locked": 1},  # ATK_ElementDamage_Add_Rate
                {"attr_id": 129, "op": "direct", "value": 20000, "locked": 1},  # ATK_FireDamage_Add_Rate
                {"attr_id": 131, "op": "direct", "value": 20000, "locked": 1},  # ATK_IceDamage_Add_Rate
                {"attr_id": 133, "op": "direct", "value": 20000, "locked": 1},  # ATK_ThunderDamage_Add_Rate
                {"attr_id": 135, "op": "direct", "value": 20000, "locked": 1},  # ATK_GravityDamage_Add_Rate
                {"attr_id": 137, "op": "direct", "value": 20000, "locked": 1},  # ATK_RadiationDamage_Add_Rate
                {"attr_id": 145, "op": "direct", "value": 20000, "locked": 1},  # ATK_SilverDamage_Add_Rate
                {"attr_id": 147, "op": "direct", "value": 20000, "locked": 1},  # ATK_BlackIronDamage_Add_Rate
                {"attr_id": 230, "op": "direct", "value": 1000,  "locked": 1},  # ATK_AbnElem_Master
                {"attr_id": 239, "op": "direct", "value": 30000, "locked": 1},  # ATK_AbnElemAccumEfficiency
            ],
        },
    },
]


class PlatformStorage:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS presets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL DEFAULT 'custom',
                    description TEXT NOT NULL DEFAULT '',
                    is_builtin INTEGER NOT NULL DEFAULT 0,
                    payload_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    entity_name TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    state_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS gm_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    server_name TEXT NOT NULL DEFAULT 'local_dev',
                    user_name TEXT NOT NULL DEFAULT 'qa_tester',
                    command TEXT NOT NULL,
                    status TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    target TEXT NOT NULL,
                    detail_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                """
            )
            now = time.time()
            for p in BUILTIN_PRESETS:
                payload_s = json.dumps(p["payload"], ensure_ascii=False)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO presets (name, category, description, is_builtin, payload_json, created_at, updated_at)
                    VALUES (?, ?, ?, 1, ?, ?, ?)
                    """,
                    (p["name"], p["category"], p["description"], payload_s, now, now),
                )
                conn.execute(
                    """
                    UPDATE presets
                    SET category = ?, description = ?, payload_json = ?, updated_at = ?
                    WHERE name = ? AND is_builtin = 1
                    """,
                    (p["category"], p["description"], payload_s, now, p["name"]),
                )
            conn.commit()

    def list_presets(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, category, description, is_builtin, payload_json, updated_at FROM presets ORDER BY is_builtin DESC, id ASC"
            ).fetchall()
            out = []
            for r in rows:
                out.append({
                    "id": r["id"],
                    "name": r["name"],
                    "category": r["category"],
                    "description": r["description"],
                    "is_builtin": bool(r["is_builtin"]),
                    "payload": json.loads(r["payload_json"]),
                    "updated_at": r["updated_at"],
                })
            return out

    def get_preset(self, preset_id: int) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            r = conn.execute("SELECT * FROM presets WHERE id = ?", (preset_id,)).fetchone()
            if not r:
                return None
            return {
                "id": r["id"],
                "name": r["name"],
                "category": r["category"],
                "description": r["description"],
                "is_builtin": bool(r["is_builtin"]),
                "payload": json.loads(r["payload_json"]),
                "updated_at": r["updated_at"],
            }

    def save_preset(self, name: str, category: str, description: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = time.time()
        payload_s = json.dumps(payload, ensure_ascii=False)
        with self._lock, self._connect() as conn:
            existing = conn.execute("SELECT id, is_builtin FROM presets WHERE name = ?", (name,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE presets SET category=?, description=?, payload_json=?, updated_at=? WHERE id=?",
                    (category, description, payload_s, now, existing["id"]),
                )
                pid = existing["id"]
            else:
                cur = conn.execute(
                    "INSERT INTO presets (name, category, description, is_builtin, payload_json, created_at, updated_at) VALUES (?, ?, ?, 0, ?, ?, ?)",
                    (name, category, description, payload_s, now, now),
                )
                pid = cur.lastrowid
            conn.commit()
        return self.get_preset(int(pid))  # type: ignore

    def delete_preset(self, preset_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM presets WHERE id = ? AND is_builtin = 0", (preset_id,))
            conn.commit()
            return cur.rowcount > 0

    def save_snapshot(self, name: str, entity_name: str, note: str, state: Dict[str, Any]) -> Dict[str, Any]:
        now = time.time()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO snapshots (name, entity_name, note, state_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, entity_name, note, json.dumps(state, ensure_ascii=False), now),
            )
            sid = cur.lastrowid
            conn.commit()
        return {"id": sid, "name": name, "entity_name": entity_name, "note": note, "created_at": now}

    def list_snapshots(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, entity_name, note, created_at FROM snapshots ORDER BY id DESC LIMIT 50"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_snapshot(self, snap_id: int) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            r = conn.execute("SELECT * FROM snapshots WHERE id = ?", (snap_id,)).fetchone()
            if not r:
                return None
            return {
                "id": r["id"],
                "name": r["name"],
                "entity_name": r["entity_name"],
                "note": r["note"],
                "state": json.loads(r["state_json"]),
                "created_at": r["created_at"],
            }

    def log_gm(self, source: str, server_name: str, user_name: str, command: str, status: str, response: Dict[str, Any]) -> int:
        now = time.time()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO gm_logs (source, server_name, user_name, command, status, response_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (source, server_name, user_name, command, status, json.dumps(response, ensure_ascii=False), now),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_gm_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM gm_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["response"] = json.loads(d.pop("response_json"))
                out.append(d)
            return out

    def log_audit(self, action: str, target: str, detail: Dict[str, Any]) -> None:
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO audit_logs (action, target, detail_json, created_at) VALUES (?, ?, ?, ?)",
                (action, target, json.dumps(detail, ensure_ascii=False), now),
            )
            conn.commit()

    def list_audit_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["detail"] = json.loads(d.pop("detail_json"))
                out.append(d)
            return out
