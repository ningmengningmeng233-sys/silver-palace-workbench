// ============================================================================
// Silver Palace (SPProject) Internal Numerical Testing & Live Workbench
// Frontend Studio Controller — Preserves all existing endpoints and powers
// Overview, DropRate & Monte Carlo, Skills & Physics, A/B Compare, 309 Matrix,
// Raw Memory Scanner, 456 CVar / DataTool GM / Snapshots, and 4D Drawer.
// ============================================================================

let gSchema = null;
let gAttrMetaById = {};
let gCurrentEntityId = 0;
let gCurrentWorkspace = "overview";
let gLiveAttrs = [];
let gPresets = [];
let gSelectedCategory = "all";
let gEditingAggAttrId = null;
let gLastTelemetry = {};
let gActiveAbSlot = null;
let gProbUsesUnitInterval = false;

// v3.0 Source-Driven GameDB, Shipping RVA Subsystems & Live DataTable State
let gGameDb = null;
let gRuntimeSystems = {
  shipping_rva_active: false,
  infinite_team_stamina: false,
  free_chain_skill: false,
  infinite_horse_stamina: false,
  infinite_ultimate: false,
  gmdebug_ini_enabled: false,
};
let gLiveDtState = {
  mode: "gamedb_preview",
  character_id: 1001,
  table_name: "",
  live_tables: [],
  rows: [],
};
let gCurrentGameDbTab = "bosses";
let gSelectedGmEncycCat = "all";

let gMechanics = {
  damage_cap_limit: 9999999,
  crit_force_mode: 0,
  skill_cooldown_scale: 1.0,
  skill_cost_scale: 1.0,
  super_armor: false,
  god_mode: false,
  gravity_scale: 1.5,
  jump_z_velocity: 600,
  ground_friction: 8.0,
  max_walk_speed: 600,
  max_walk_speed_crouched: 300,
  max_fly_speed: 1000,
  max_acceleration: 2048,
  braking_deceleration_walking: 2048,
  air_control: 0.35,
};

const DEFAULT_DROP_CATALOG = [
  { key: "Global_DropRate_Multiplier", cn_name: "全局爆率总倍率", group: "core", unit: "x", min: 0.1, max: 20, step: 0.1, value: 1.0, default_value: 1.0 },
  { key: "Global_DropCount_Multiplier", cn_name: "全局掉落数量倍率", group: "core", unit: "x", min: 1, max: 10, step: 1, value: 1.0, default_value: 1.0 },
  { key: "Boss_Legendary_Drop_Prob", cn_name: "Boss 金色传说爆率", group: "core", unit: "%", min: 0, max: 100, step: 0.5, value: 5.0, default_value: 5.0 },
  { key: "Boss_Epic_Drop_Prob", cn_name: "Boss 紫色史诗爆率", group: "core", unit: "%", min: 0, max: 100, step: 1, value: 25.0, default_value: 25.0 },
  { key: "Boss_Rare_Drop_Prob", cn_name: "Boss 蓝色稀有爆率", group: "core", unit: "%", min: 0, max: 100, step: 1, value: 60.0, default_value: 60.0 },
  { key: "Elite_Legendary_Drop_Prob", cn_name: "精英怪传说掉落率", group: "core", unit: "%", min: 0, max: 100, step: 0.2, value: 1.5, default_value: 1.5 },
  { key: "NormalMob_Drop_Prob", cn_name: "普通怪材料掉落率", group: "core", unit: "%", min: 0, max: 100, step: 1, value: 35.0, default_value: 35.0 },
  { key: "OpenWorld_Chest_Legendary_Prob", cn_name: "大世界宝箱传说爆率", group: "core", unit: "%", min: 0, max: 100, step: 0.5, value: 3.0, default_value: 3.0 },
  { key: "Boss_Pity_Guarantee_Count", cn_name: "Boss 金色传说硬保底次数", group: "core", unit: "次", min: 1, max: 150, step: 1, value: 30, default_value: 30 },
  { key: "MultiCrit_Tier2_Prob", cn_name: "二阶超暴触发概率", group: "multicrit", unit: "%", min: 0, max: 100, step: 1, value: 15.0, default_value: 15.0 },
  { key: "MultiCrit_Tier2_Multiplier", cn_name: "二阶超暴独立倍率", group: "multicrit", unit: "x", min: 1.0, max: 10.0, step: 0.1, value: 2.2, default_value: 2.2 },
  { key: "MultiCrit_Tier3_Prob", cn_name: "三阶超暴触发概率", group: "multicrit", unit: "%", min: 0, max: 100, step: 0.5, value: 4.0, default_value: 4.0 },
  { key: "MultiCrit_Tier3_Multiplier", cn_name: "三阶超暴独立倍率", group: "multicrit", unit: "x", min: 1.0, max: 15.0, step: 0.1, value: 3.5, default_value: 3.5 },
  { key: "Affix_CritSubstat_Weight", cn_name: "双暴极品副词条抽取权重", group: "affix", unit: "权重", min: 0, max: 1000, step: 10, value: 120, default_value: 120 },
  { key: "Affix_AtkMulti_Weight", cn_name: "攻击与独立乘区词条权重", group: "affix", unit: "权重", min: 0, max: 1000, step: 10, value: 280, default_value: 280 },
  { key: "Affix_DefHp_Weight", cn_name: "防御与生命生存词条权重", group: "affix", unit: "权重", min: 0, max: 1000, step: 10, value: 600, default_value: 600 },
];

const DEFAULT_SKILL_ROWS = [
  { key: "BasicAttack", cn_name: "普攻连段", motion_pct: 115, stagger_pct: 100, anomaly_pct: 80, cooldown_ms: 0, energy_cost: 0, hit_count: 4, locked: false },
  { key: "ChargedAttack", cn_name: "蓄力重击", motion_pct: 260, stagger_pct: 220, anomaly_pct: 150, cooldown_ms: 1500, energy_cost: 20, hit_count: 2, locked: false },
  { key: "StrafeFire", cn_name: "机动扫射", motion_pct: 180, stagger_pct: 90, anomaly_pct: 160, cooldown_ms: 800, energy_cost: 15, hit_count: 6, locked: false },
  { key: "TacticalSkill", cn_name: "战术战技", motion_pct: 380, stagger_pct: 280, anomaly_pct: 240, cooldown_ms: 8000, energy_cost: 0, hit_count: 3, locked: false },
  { key: "ChainSkill", cn_name: "换人连携技", motion_pct: 450, stagger_pct: 320, anomaly_pct: 260, cooldown_ms: 12000, energy_cost: 0, hit_count: 3, locked: false },
  { key: "ExecutionSkill", cn_name: "失衡处决", motion_pct: 680, stagger_pct: 150, anomaly_pct: 200, cooldown_ms: 5000, energy_cost: 0, hit_count: 1, locked: false },
  { key: "UltimateSkill", cn_name: "终结技大招", motion_pct: 960, stagger_pct: 500, anomaly_pct: 420, cooldown_ms: 20000, energy_cost: 100, hit_count: 5, locked: false },
  { key: "PerfectParry", cn_name: "精准弹反反击", motion_pct: 340, stagger_pct: 460, anomaly_pct: 180, cooldown_ms: 1000, energy_cost: 0, hit_count: 1, locked: false },
];

const OVERVIEW_BENCHMARK_TARGET = {
  name: "Lv.90 标准 Boss 基准",
  hp: 1200000,
  def: 1200,
  res: 0,
};

const BOSS_TARGETS = {
  boss_ashley_lv90: { name: "「灰姑娘」厄什栗 #9001", hp: 2400000, def: 1400, res: 20, archetype_id: 9001 },
  boss_memento_lv95: { name: "生与死 Vita et Mors #70101", hp: 4200000, def: 1850, res: 30, archetype_id: 70101 },
  boss_rex_lv90: { name: "雷可司·督察 #71001", hp: 2150000, def: 1350, res: 20, archetype_id: 71001 },
  boss_agilulf_lv90: { name: "勋章骑士 #77001", hp: 2600000, def: 1550, res: 25, archetype_id: 77001 },
  boss_redback_lv85: { name: "安全部领队「赤背蛛」 #72001", hp: 1650000, def: 1200, res: 15, archetype_id: 72001 },
  boss_soulless_lv90: { name: "无魂勋爵 #76001", hp: 2300000, def: 1450, res: 20, archetype_id: 76001 },
  dummy_lv90: { name: "9999万血标准测试木桩 #9999004", hp: 99999999, def: 100, res: 0, archetype_id: 9999004 },
  elite_knight_lv85: { name: "Lv.85 银白重甲精英骑士", hp: 950000, def: 1250, res: 15, archetype_id: 30001 },
};

let gDropRates = DEFAULT_DROP_CATALOG.map((d) => ({ ...d, locked: false }));
let gSkillRows = DEFAULT_SKILL_ROWS.map((s) => ({ ...s }));
let gLocalAbSnapshots = { A: null, B: null };

const CATEGORY_LABELS = {
  all: "全部 (307)",
  core: "核心常用",
  damage: "伤害加成 (40)",
  multiplier: "独立乘区 (32)",
  speed: "速度流速 (6)",
  crit_pen: "暴击穿防 (11)",
  survival_def: "生存防御 (89)",
  element: "元素异常 (44)",
  stagger_control: "眩晕失衡 (41)",
  ai_misc: "AI与其他 (44)",
};

const OVERVIEW_DMG_SPECS = [
  { id: 7, enumName: "ATK", label: "基础攻击力", min: 50, max: 30000, step: 50, unit: "" },
  { id: 123, enumName: "ATK_Damage_Add_Rate", label: "全伤加成", min: 0, max: 500, step: 5, unit: "%" },
  { id: 274, enumName: "ATK_BasicAttack_Multi_Rate", label: "普攻独立乘区", min: 0, max: 600, step: 10, unit: "%" },
  { id: 278, enumName: "ATK_Ultimate_Multi_Rate", label: "终结技独立乘区", min: 0, max: 600, step: 10, unit: "%" },
  { id: 280, enumName: "ATK_Damage_Extra_Rate", label: "Extra 独立乘区", min: 0, max: 500, step: 5, unit: "%" },
  { id: 159, enumName: "ATK_FinalDamage_Add_Rate", label: "最终伤害乘区", min: 0, max: 500, step: 5, unit: "%" },
];

const OVERVIEW_CRIT_SPECS = [
  { id: 101, enumName: "ATK_CriticalChance", label: "暴击率", min: 0, max: 100, step: 1, unit: "%" },
  { id: 102, enumName: "ATK_CriticalDamage", label: "暴伤倍率", min: 0, max: 600, step: 10, unit: "%" },
  { id: 105, enumName: "ATK_IgnoreTargetDefence", label: "无视目标防御", min: 0, max: 100, step: 2, unit: "%" },
];

const OVERVIEW_SURVIVAL_SPECS = [
  { id: 1, enumName: "MAXHP", label: "最大生命上限", min: 100, max: 500000, step: 500, unit: "" },
  { id: 2, enumName: "HP", label: "当前实时生命", min: 1, max: 500000, step: 500, unit: "" },
  { id: 29, enumName: "DEF", label: "角色基础防御", min: 0, max: 20000, step: 50, unit: "" },
  { id: 180, enumName: "SHIELD", label: "当前护盾值", min: 0, max: 200000, step: 500, unit: "" },
];

// ============================================================================
// Utilities & HTTP Helpers
// ============================================================================
function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toast(msg, type = "ok") {
  const box = document.getElementById("toast-container");
  if (!box) return;
  let finalMsg = String(msg ?? "");
  let finalType = type;
  if (
    finalType === "ok" &&
    gLastTelemetry &&
    gLastTelemetry.bridge_online === false &&
    /(已修改|已写入|已下发|已套用|已锁定|已解锁|已更新|已激活|已复位|已还原|已重置)/.test(finalMsg) &&
    !/(快照|预设|DataServerUrl|自动侦测|靶机)/.test(finalMsg)
  ) {
    finalType = "warn";
    finalMsg = `[离线暂存 · 未连接游戏进程] ${finalMsg}（连接客户端后自动生效）`;
  }
  const el = document.createElement("div");
  el.className = `toast ${finalType}`;
  el.textContent = finalMsg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

async function apiGet(url) {
  try {
    const r = await fetch(url);
    return await r.json();
  } catch (err) {
    return { ok: false, error: String(err) };
  }
}

async function apiPost(url, body = {}) {
  try {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return await r.json();
  } catch (err) {
    return { ok: false, error: String(err) };
  }
}

function isRealFixed10kSession() {
  const live = gLastTelemetry && gLastTelemetry.live;
  if (gLastTelemetry && gLastTelemetry.bridge_online && live && live.exe_path) {
    return !String(live.exe_path).toLowerCase().includes("mock");
  }
  const hpItem = gLiveAttrs.find((a) => Number(a.id) === 1);
  if (hpItem && Number(hpItem.max || 0) >= 100000000000) {
    return true;
  }
  const lvItem = gLiveAttrs.find((a) => Number(a.id) === 6);
  if (lvItem && Number(lvItem.orig_current || lvItem.init || 0) >= 10000) {
    return true;
  }
  return false;
}

function getFlatFixedScale(attrId, isPermyriad, itemObj = null) {
  if (isPermyriad) return 1.0;
  if (!isRealFixed10kSession()) return 1.0;
  const aid = Number(attrId || 0);
  if (aid === 3 || aid === 4 || aid === 269) return 1.0;
  const item = itemObj || (aid > 0 ? gLiveAttrs.find((a) => Number(a.id) === aid) : null);
  if (item && Number(item.max || 0) > 0 && Number(item.max) <= 100000 && Math.abs(Number(item.orig_current || 0)) < 1000) {
    return 1.0;
  }
  return 10000.0;
}

function formatReadableValue(rawVal, isPermyriad, attrId = 0, itemObj = null) {
  const n = Number(rawVal || 0);
  if (isPermyriad) {
    const pct = (n / 100.0).toFixed(2);
    const mult = (n / 10000.0).toFixed(2);
    return `${pct}% (${mult}x)`;
  }
  const scale = getFlatFixedScale(attrId, false, itemObj);
  if (scale > 1.0) {
    const scaled = n / scale;
    return Number(scaled.toFixed(2)).toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  return Math.round(n).toLocaleString();
}

function rawToHumanInput(rawVal, isPermyriad, attrId = 0, itemObj = null) {
  const n = Number(rawVal || 0);
  if (isPermyriad) return Number((n / 100.0).toFixed(2));
  const scale = getFlatFixedScale(attrId, false, itemObj);
  return scale > 1.0 ? Number((n / scale).toFixed(2)) : n;
}

function humanInputToRaw(inputVal, isPermyriad, attrId = 0, itemObj = null) {
  const v = parseFloat(inputVal);
  if (Number.isNaN(v)) return 0;
  if (isPermyriad) return Math.round(v * 100.0);
  const scale = getFlatFixedScale(attrId, false, itemObj);
  return Math.round(v * scale);
}

function getAttrRaw(id, fallbackRaw) {
  const found = gLiveAttrs.find((a) => Number(a.id) === Number(id));
  return found ? Number(found.current) : fallbackRaw;
}

function getAttrHuman(id, fallbackHuman) {
  const found = gLiveAttrs.find((a) => Number(a.id) === Number(id));
  if (!found) return fallbackHuman;
  return rawToHumanInput(found.current, Boolean(found.permyriad), id, found);
}

// ============================================================================
// Dual Theme Switcher (Dark Pro default + Clean Product Light)
// ============================================================================
function applyTheme(theme) {
  const next = theme === "light" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  try {
    localStorage.setItem("sp_studio_theme", next);
  } catch (_) {}
  const lbl = document.getElementById("theme-toggle-label");
  if (lbl) {
    lbl.textContent = next === "dark" ? "浅色" : "深色";
  }
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute("data-theme") || "dark";
  applyTheme(cur === "dark" ? "light" : "dark");
}

function toggleMobileSidebar(forceState) {
  const sb = document.getElementById("app-sidebar");
  if (!sb) return;
  if (typeof forceState === "boolean") {
    sb.classList.toggle("mobile-open", forceState);
  } else {
    sb.classList.toggle("mobile-open");
  }
}

// ============================================================================
// Sidebar Navigation & Ctrl+K Quick-Jump Palette
// ============================================================================
function switchWorkspace(viewId) {
  gCurrentWorkspace = viewId;
  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewId);
  });
  document.querySelectorAll("main.workspace-canvas > section.workspace-pane").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `view-${viewId}`);
  });
  toggleMobileSidebar(false);
  window.scrollTo(0, 0);

  if (viewId === "overview") {
    loadRuntimeSystems(false);
  } else if (viewId === "droprate") {
    loadTables(false).then(() => runMonteCarloSim());
  } else if (viewId === "skills") {
    loadTables(false);
    loadMechanics(false);
    loadLiveDataTables(false);
  } else if (viewId === "compare") {
    refreshAbCompare(false);
    runFormulaSimulation(false);
  } else if (viewId === "memscan") {
    memLoadList(false);
  } else if (viewId === "console") {
    loadGmHistory();
    loadSnapshots();
    refreshAuditLogs();
    renderGmEncyclopedia();
    loadRuntimeSystems(false);
  } else if (viewId === "gamedb") {
    if (!gGameDb) {
      loadGameDb(false);
    } else {
      renderGameDbExplorer();
      runCharacterCalc(false);
    }
  }
}

function initQuickJump() {
  const inp = document.getElementById("global-search-input");
  const menu = document.getElementById("quick-jump-menu");
  if (!inp || !menu) return;

  window.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      inp.focus();
      inp.select();
    } else if (e.key === "Escape") {
      menu.classList.remove("open");
      closeAggDrawer();
    }
  });

  inp.addEventListener("input", () => {
    const q = inp.value.trim().toLowerCase();
    if (!q) {
      menu.classList.remove("open");
      return;
    }

    const hits = [];
    const navItems = [
      { title: "核心数值总控", sub: "Workspace · 伤害/暴击/流速/无敌/小队资源", view: "overview" },
      { title: "爆率与概率测试", sub: "Workspace · 80抽卡池保底/蒙特卡洛10000次", view: "droprate" },
      { title: "技能倍率与物理底层", sub: "Workspace · DT_AttackInfo热改/8大技能/物理", view: "skills" },
      { title: "A/B 方案比对与验算", sub: "Workspace · 实机Boss对比/敏感度验算", view: "compare" },
      { title: "角色养成与配表百科", sub: "Workspace · 21角色+72专武+16启示+123Boss+186地图", view: "gamedb" },
      { title: "全 309 项底层属性", sub: "Workspace · ESPAttributeType 矩阵", view: "matrix" },
      { title: "底层内存扫描直改", sub: "Workspace · 进程内存扫描与直写", view: "memscan" },
      { title: "控制台 / GM / 快照审计", sub: "Workspace · 233认证CVar/36项GM百科", view: "console" },
    ];
    navItems.forEach((n) => {
      if (`${n.title} ${n.sub}`.toLowerCase().includes(q)) {
        hits.push({ label: n.title, sub: n.sub, action: () => switchWorkspace(n.view) });
      }
    });

    // v3.0 Authentic GameDB Quick-Jump: Playable Heroes, Bosses, Suits, Equips & GM Encyclopedia
    if (gGameDb) {
      const primChars = getPrimaryCharacters();
      for (const c of primChars) {
        if (hits.length >= 10) break;
        const hay = `${c.id} ${c.zh_name} ${c.en_name} ${c.codename || ""} ${c.role_zh || ""}`.toLowerCase();
        if (hay.includes(q)) {
          hits.push({
            label: `[角色养成] #${c.id} ${c.zh_name} (${c.en_name})`,
            sub: `${c.role_zh || "实机可控"} · 跳转养成模拟器`,
            action: () => {
              switchWorkspace("gamedb");
              const sel = document.getElementById("calc-char-select");
              if (sel) {
                sel.value = String(c.id);
                runCharacterCalc(false);
              }
            },
          });
          hits.push({
            label: `[配表热改] #${c.id} ${c.zh_name} DT_AttackInfo`,
            sub: `USPAttackSystem · ${c.attack_info_count || (c.attack_info_rows || []).length} 段打击热改`,
            action: () => {
              const sel = document.getElementById("ldt-char-select");
              if (sel) sel.value = String(c.id);
              switchWorkspace("skills");
              loadLiveDataTables(false);
            },
          });
        }
      }

      for (const b of gGameDb.bosses_and_monsters || []) {
        if (hits.length >= 15) break;
        const hay = `${b.archetype_id} ${b.zh_name} ${b.en_name} ${b.tier || ""}`.toLowerCase();
        if (hay.includes(q)) {
          hits.push({
            label: `[Boss档案] #${b.archetype_id} ${b.zh_name}`,
            sub: `${b.en_name || b.tier} · 设为靶标或刷怪`,
            action: () => {
              switchWorkspace("gamedb");
              switchGameDbTab("bosses");
              const s = document.getElementById("gamedb-search");
              if (s) {
                s.value = String(b.archetype_id);
                renderGameDbExplorer();
              }
            },
          });
        }
      }

      for (const gm of gGameDb.gm_encyclopedia || []) {
        if (hits.length >= 19) break;
        const hay = `${gm.cn_name} ${gm.cmd} ${gm.workbench_cmd} ${gm.cpp_target || ""}`.toLowerCase();
        if (hay.includes(q)) {
          hits.push({
            label: `[GM百科] ${gm.cn_name}`,
            sub: gm.workbench_cmd,
            action: () => {
              switchWorkspace("console");
              gSelectedGmEncycCat = "all";
              syncGmEncycCatChips();
              const gs = document.getElementById("gm-encyc-search");
              if (gs) {
                gs.value = gm.workbench_cmd;
                renderGmEncyclopedia();
              }
            },
          });
        }
      }

      for (const st of gGameDb.equipment_suits || []) {
        if (hits.length >= 22) break;
        const hay = `${st.zh_name} ${st.en_name || ""} ${st.effect_desc_zh || ""}`.toLowerCase();
        if (hay.includes(q)) {
          hits.push({
            label: `[启示4件套] ${st.zh_name}`,
            sub: st.en_name || `套装 #${st.id}`,
            action: () => {
              switchWorkspace("gamedb");
              switchGameDbTab("suits");
              const s = document.getElementById("gamedb-search");
              if (s) {
                s.value = st.zh_name;
                renderGameDbExplorer();
              }
            },
          });
        }
      }
    }

    if (gSchema && Array.isArray(gSchema.attributes)) {
      for (const a of gSchema.attributes) {
        if (hits.length >= 26) break;
        if (a.id === 0 || a.id === 308) continue;
        const tblEnum = a.table_attr_enum !== undefined && a.table_attr_enum !== null ? `table#${a.table_attr_enum}` : "";
        if (`${a.id} ${a.cn_name} ${a.name} ${tblEnum}`.toLowerCase().includes(q)) {
          hits.push({
            label: `#${a.id} ${a.cn_name}`,
            sub: `${a.name}${tblEnum ? ` · ${tblEnum.toUpperCase()}` : ""}`,
            action: () => {
              switchWorkspace("matrix");
              const s = document.getElementById("attr-search");
              if (s) {
                s.value = a.name;
                gSelectedCategory = "all";
                renderCategoryPills();
                renderAttributeTable();
              }
            },
          });
        }
      }
    }

    gDropRates.forEach((d) => {
      if (hits.length < 28 && `${d.cn_name} ${d.key}`.toLowerCase().includes(q)) {
        hits.push({
          label: d.cn_name,
          sub: `爆率表 · ${d.key}`,
          action: () => switchWorkspace("droprate"),
        });
      }
    });

    if (gSchema && Array.isArray(gSchema.cvars)) {
      for (const c of gSchema.cvars) {
        if (hits.length >= 32) break;
        if (c.name.toLowerCase().includes(q)) {
          hits.push({
            label: c.name,
            sub: `CVar · ${c.verified_shipping ? "实机认证 · " : ""}${c.category}`,
            action: () => {
              switchWorkspace("console");
              const chk = document.getElementById("chk-cvar-verified");
              if (chk && !c.verified_shipping) chk.checked = false;
              const cs = document.getElementById("cvar-search");
              if (cs) {
                cs.value = c.name;
                renderCvarTable();
              }
            },
          });
        }
      }
    }

    if (hits.length === 0) {
      menu.innerHTML = `<div class="control-row"><span class="ctrl-sub">未找到匹配项</span></div>`;
    } else {
      menu.innerHTML = "";
      hits.forEach((h) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "jump-result-btn";
        btn.innerHTML = `
          <span class="jump-result-title">${escapeHtml(h.label)}</span>
          <span class="jump-result-sub">${escapeHtml(h.sub)}</span>
        `;
        btn.addEventListener("click", () => {
          menu.classList.remove("open");
          inp.value = "";
          h.action();
        });
        menu.appendChild(btn);
      });
    }
    menu.classList.add("open");
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".quick-jump")) {
      menu.classList.remove("open");
    }
  });
}

// ============================================================================
// Platform Initialization & Live Telemetry Polling
// ============================================================================
async function initPlatform() {
  let savedTheme = "dark";
  try {
    savedTheme = localStorage.getItem("sp_studio_theme") || "dark";
  } catch (_) {}
  applyTheme(savedTheme);

  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchWorkspace(btn.dataset.view));
  });

  const backdrop = document.getElementById("agg-drawer-backdrop");
  if (backdrop) {
    backdrop.addEventListener("click", closeAggDrawer);
  }

  document.getElementById("entity-select").addEventListener("change", (e) => {
    gCurrentEntityId = parseInt(e.target.value, 10) || 0;
    loadAttributes();
    loadMechanics(false);
  });

  initQuickJump();

  const scRes = await apiGet("/api/v1/schema");
  if (scRes.ok && scRes.schema) {
    gSchema = scRes.schema;
    (gSchema.attributes || []).forEach((a) => {
      gAttrMetaById[a.id] = a;
    });
    renderCategoryPills();
    renderCvarTable();
  }

  await Promise.all([loadPresets(), loadTables(false), loadMechanics(false), loadGameDb(false), loadRuntimeSystems(false)]);
  await refreshAll(false);
  runFormulaSimulation(false);
  refreshAbCompare(false);

  setInterval(pollTelemetry, 1500);
}

let gPollingBusy = false;

async function pollTelemetry() {
  if (gPollingBusy) return;
  gPollingBusy = true;
  try {
    const prevOnline = Boolean(gLastTelemetry && gLastTelemetry.bridge_online);
    const prevPid = Number((gLastTelemetry && gLastTelemetry.live && gLastTelemetry.live.pid) || 0);
    const prevEntCnt = Number((gLastTelemetry && gLastTelemetry.live && gLastTelemetry.live.entity_count) || 0);

    const st = await apiGet("/api/v1/status");
    if (st && st.ok) {
      updateTelemetryUI(st);
      if (typeof window.onV35Telemetry === "function") window.onV35Telemetry(st);
      const nowOnline = Boolean(st.bridge_online);
      const nowPid = Number((st.live && st.live.pid) || 0);
      const nowEntCnt = Number((st.live && st.live.entity_count) || 0);
      if ((!prevOnline && nowOnline) || (nowOnline && (nowPid !== prevPid || nowEntCnt !== prevEntCnt))) {
        if (!prevOnline && nowOnline) {
          const isMock = String((st.live && st.live.exe_path) || "").toLowerCase().includes("mock");
          toast(
            isMock
              ? `已自动连接 1:1 沙盒靶机 (PID=${nowPid})`
              : `已自动侦测并直连游戏主客户端 (PID=${nowPid} · 外部60Hz内存桥)`
          );
        }
        await refreshAll(false);
      } else if (gCurrentWorkspace === "overview" || gCurrentWorkspace === "console") {
        await loadRuntimeSystems(false);
      }
    }
  } finally {
    gPollingBusy = false;
  }
}

function updateProcessSelectorUI(st) {
  const sel = document.getElementById("process-select");
  if (!sel) return;
  const procs = st.processes || [];
  const prevVal = sel.value || "auto";

  const engineProc = procs.find((p) => p.role === "game_engine");
  const sandboxProc = procs.find((p) => p.role === "sandbox");
  const launcherProc = procs.find((p) => p.role === "launcher");

  let autoLabel = "自动侦测: 未发现运行中的游戏客户端";
  if (engineProc) {
    autoLabel = `自动优先: [UE5主客户端] ${engineProc.name} (PID ${engineProc.pid} · ${engineProc.memory_mb || 0}MB)`;
  } else if (sandboxProc) {
    autoLabel = `自动优先: [1:1沙盒靶机] ${sandboxProc.name} (PID ${sandboxProc.pid})`;
  } else if (launcherProc) {
    autoLabel = `等待进游戏: 启动器在线 (PID ${launcherProc.pid} · 请点击开始游戏)`;
  }

  const roleLabels = {
    game_engine: "UE5主客户端",
    bootstrapper: "启动引导壳→自动转主进程",
    sandbox: "1:1演练靶机",
    launcher: "官方启动器·非游戏进程",
  };

  sel.innerHTML = "";
  const autoOpt = document.createElement("option");
  autoOpt.value = "auto";
  autoOpt.textContent = autoLabel;
  sel.appendChild(autoOpt);

  procs.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = String(p.pid);
    const rTag = roleLabels[p.role] || p.role || "候选进程";
    opt.textContent = `[${rTag}] ${p.name} (PID ${p.pid} · ${p.memory_mb || 0}MB)`;
    if (p.role === "launcher") {
      opt.disabled = true;
    }
    sel.appendChild(opt);
  });

  if (prevVal !== "auto" && procs.some((p) => String(p.pid) === prevVal && p.role !== "launcher")) {
    sel.value = prevVal;
  } else {
    sel.value = "auto";
  }
}

function updateTelemetryUI(st) {
  gLastTelemetry = st;
  const badge = document.getElementById("conn-badge");
  const text = document.getElementById("conn-text");
  const live = st.live || {};
  const procs = st.processes || [];
  const hasMock = procs.some((p) => (p.name || "").toLowerCase().includes("mock"));
  const stopBtn = document.getElementById("btn-stop-mock");
  if (stopBtn) stopBtn.hidden = !hasMock;

  const autoBtn = document.getElementById("btn-auto-watch");
  if (autoBtn) {
    const on = Boolean(st.auto_watch_enabled);
    autoBtn.textContent = on ? "自动侦测: 开" : "自动侦测: 关";
    autoBtn.className = on ? "btn btn-sm btn-subtle" : "btn btn-sm";
  }

  updateProcessSelectorUI(st);

  const worldEl = document.getElementById("tele-world-state");
  if (st.bridge_online) {
    badge.className = "status-pill online";
    const isMock = (live.exe_path || "").toLowerCase().includes("mock");
    const modeLabel = live.bridge_type === "external_direct_memory" ? "外部60Hz直连" : "进程内DLL桥";
    if (isMock) {
      text.textContent = `1:1 沙盒靶机在线 (PID ${live.pid} · ${modeLabel})`;
    } else {
      const sceneInfo =
        Number(live.battle_entity_count || 0) > 0
          ? `战斗角色×${live.battle_entity_count}`
          : live.world_settings_found
            ? `场景实体×${live.entity_count || 0}`
            : "大厅/初始化中";
      text.textContent = `实机已连接 (PID ${live.pid} · ${modeLabel} · ${sceneInfo})`;
    }
    if (worldEl) {
      worldEl.textContent = live.world_settings_found ? "已定位" : "待进关卡";
    }
  } else {
    badge.className = "status-pill offline";
    if (st.game_engine_running) {
      text.textContent = "已发现游戏主进程 · 点击「连接实机客户端」立即挂载";
    } else if (st.launcher_running) {
      text.textContent = `未连接游戏 (启动器已开 · 待开始游戏 · 暂存 ${st.staged_modified_count || 0} 项)`;
    } else {
      text.textContent = `未连接游戏 · 离线暂存模式 (待同步 ${st.staged_modified_count || 0} 项)`;
    }
    if (worldEl) {
      worldEl.textContent = "离线";
    }
  }

  document.getElementById("tele-hit").textContent =
    live.last_hit_damage > 0 ? Math.round(live.last_hit_damage).toLocaleString() : "--";
  document.getElementById("tele-dps").textContent =
    live.last_dps > 0 ? Math.round(live.last_dps).toLocaleString() : "--";
  document.getElementById("tele-gtd").textContent = `${Number(live.global_time_dilation || 1).toFixed(2)}x`;

  const lockCount = Number(live.active_attr_locks ?? gLiveAttrs.filter((a) => a.locked).length ?? 0);
  document.getElementById("tele-locks").textContent = String(lockCount);
  const sideLocks = document.getElementById("side-lock-count");
  if (sideLocks) sideLocks.textContent = String(lockCount);

  const grInp = document.getElementById("game-root-input");
  if (grInp && st.game_root && document.activeElement !== grInp) {
    grInp.value = st.game_root;
  }
  const grBadge = document.getElementById("game-root-badge");
  if (grBadge) {
    grBadge.textContent = st.game_binary_exists ? "客户端已就绪" : "待定位 (启动游戏自动识别)";
    grBadge.className = st.game_binary_exists ? "tag tag-success" : "tag tag-warning";
  }

  if (st.active_ab_slot) {
    setAbActiveIndicator(st.active_ab_slot);
  }

  const ini = st.dataserver_ini || {};
  const banner = document.getElementById("ini-mount-banner");
  if (banner) {
    banner.textContent = ini.mounted
      ? `已挂载 DataServerUrl -> ${ini.configured_url} (${ini.game_ini_path})`
      : "当前未在 Game.ini 挂载 DataServerUrl（原始客户端配置保持纯净；点击右上角可无损挂载回连）";
  }

  updateOverviewKpis();
}

async function refreshAll(showMsg = false) {
  const st = await apiGet("/api/v1/status");
  if (st.ok) updateTelemetryUI(st);

  const entRes = await apiGet("/api/v1/entities");
  if (entRes.ok) {
    const sel = document.getElementById("entity-select");
    const prev = gCurrentEntityId;
    sel.innerHTML = "";
    (entRes.entities || []).forEach((e) => {
      const opt = document.createElement("option");
      opt.value = e.id;
      opt.textContent = `[#${e.id}] ${e.name} · 锁${e.locked_attribute_count}`;
      sel.appendChild(opt);
    });
    if ((entRes.entities || []).some((e) => e.id === prev)) {
      sel.value = prev;
      gCurrentEntityId = prev;
    } else if (entRes.entities && entRes.entities.length > 0) {
      gCurrentEntityId = entRes.entities[0].id;
      sel.value = gCurrentEntityId;
    }
  }

  await Promise.all([loadAttributes(), loadMechanics(false), loadTables(false), loadRuntimeSystems(false)]);
  if (gCurrentWorkspace === "skills") {
    await loadLiveDataTables(false);
  }
  if (showMsg) toast("已同步最新客户端数值与配置状态");
}

// ============================================================================
// Attributes & Overview Control Groups
// ============================================================================
async function loadAttributes() {
  const res = await apiGet(`/api/v1/attributes?entity_id=${gCurrentEntityId}`);
  if (!res.ok) {
    renderOverviewGroups();
    updateOverviewKpis();
    return;
  }
  gLiveAttrs = res.attributes || [];

  const gtd = Number(res.global_time_dilation || 1.0);
  const ctd = Number(res.custom_time_dilation || 1.0);
  const walk = Number(res.max_walk_speed || 600);

  document.getElementById("rng-gtd").value = Math.min(5.0, gtd);
  document.getElementById("inp-gtd").value = gtd.toFixed(2);
  document.getElementById("chk-lock-gtd").checked = Boolean(res.lock_global_time_dilation);

  document.getElementById("rng-ctd").value = Math.min(5.0, ctd);
  document.getElementById("inp-ctd").value = ctd.toFixed(2);
  document.getElementById("chk-lock-ctd").checked = Boolean(res.lock_custom_time_dilation);

  document.getElementById("rng-walk").value = Math.min(3000, walk);
  document.getElementById("inp-walk").value = Math.round(walk);
  document.getElementById("chk-lock-walk").checked = Boolean(res.lock_max_walk_speed);

  const atkSpdItem = gLiveAttrs.find((a) => a.id === 172);
  const moveSpdItem = gLiveAttrs.find((a) => a.id === 96);
  if (atkSpdItem) {
    const pct = Math.round(atkSpdItem.current / 100.0);
    document.getElementById("inp-atk-spd-pct").value = pct;
    document.getElementById("rng-atk-spd").value = Math.min(400, Math.max(20, pct));
  }
  if (moveSpdItem) {
    document.getElementById("inp-move-spd-pct").value = Math.round(moveSpdItem.current / 100.0);
  }

  renderOverviewGroups();
  renderAttributeTable();
  updateOverviewKpis();
}

function computeSnapshotCombatMetrics(attrsMap, mech, gtdVal, ctdVal, bossTarget = OVERVIEW_BENCHMARK_TARGET) {
  const isReal10k = isRealFixed10kSession();
  const flatDiv = isReal10k ? 10000.0 : 1.0;
  const getVal = (id, defRaw) => (attrsMap[id] !== undefined ? Number(attrsMap[id]) : defRaw);
  const atk = getVal(7, 2400 * flatDiv) / flatDiv;
  const addPct = (getVal(123, 0) + getVal(27, 0)) / 100.0;
  const rawBasicMulti = getVal(274, isReal10k ? 0 : 10000) / 100.0;
  const basicMultiPct = isReal10k && rawBasicMulti < 50 ? (100.0 + rawBasicMulti) : rawBasicMulti;
  const extraPct = getVal(280, 0) / 100.0;
  const finalPct = getVal(159, 0) / 100.0;
  const flatAdd = getVal(161, 0) / flatDiv;
  const critRate = Math.max(0, Math.min(100, getVal(101, 2500) / 100.0));
  const rawCritDmgPct = getVal(102, isReal10k ? 5000 : 15000) / 100.0;
  const critDmg = isReal10k && rawCritDmgPct < 100 ? (100.0 + rawCritDmgPct) : Math.max(100, rawCritDmgPct);
  const ignDef = Math.max(0, Math.min(100, getVal(105, 0) / 100.0));
  const atkSpdPct = Math.max(10, getVal(172, 10000) / 100.0);
  const maxHp = Math.max(1, getVal(1, 25000 * flatDiv) / flatDiv);
  const defStat = Math.max(0, getVal(29, 950 * flatDiv) / flatDiv);
  const shield = Math.max(0, getVal(180, 0) / flatDiv);

  const mainSkill = gSkillRows[0] || { motion_pct: 115 };
  const zMotion = Number(mainSkill.motion_pct || 115) / 100.0;
  const zMulti = Math.max(0.01, basicMultiPct / 100.0);
  const zAdd = Math.max(0, 1.0 + addPct / 100.0);
  const zExtra = Math.max(0, 1.0 + extraPct / 100.0);
  const zFinal = Math.max(0, 1.0 + finalPct / 100.0);
  const effDef = bossTarget.def * (1.0 - ignDef / 100.0);
  const zDef = 1000.0 / (1000.0 + Math.max(0, effDef));
  const zRes = 1.0 - (bossTarget.res || 0) / 100.0;

  const baseCore = atk * zMotion * zMulti * zAdd * zExtra * zFinal * zDef * zRes;
  const critMode = Number(mech.crit_force_mode || 0);
  const critMult = critDmg / 100.0;

  let critFactor = 1.0 + (critRate / 100.0) * (critMult - 1.0);
  if (critMode === 1) critFactor = critMult;
  else if (critMode === 2) critFactor = 1.0;
  else if (critMode === 3) {
    const t2Mult = getDropVal("MultiCrit_Tier2_Multiplier", 2.2);
    critFactor = critMult * t2Mult;
  }

  const cap = Number(mech.damage_cap_limit || 9999999);
  const rawHit = Math.max(0, baseCore * critFactor + flatAdd);
  const expectedHit = cap > 0 ? Math.min(cap, rawHit) : rawHit;

  const cdBoost = Number(mech.skill_cooldown_scale ?? 1.0) <= 0.01 ? 1.35 : 1.0;
  const realAps = 2.0 * (atkSpdPct / 100.0) * Math.max(0.05, ctdVal) * Math.max(0.05, gtdVal) * cdBoost;
  const dps = expectedHit * realAps;
  const ttk = bossTarget.hp / Math.max(1, dps);
  const ehp = (maxHp + shield) * (1.0 + defStat / 1000.0);
  const attackFrames = Math.max(4, Math.round(60.0 / Math.max(0.2, realAps)));

  const legProb = Math.min(100, getDropVal("Boss_Legendary_Drop_Prob", 5.0) * getDropVal("Global_DropRate_Multiplier", 1.0));
  const pity = Math.max(1, Math.round(getDropVal("Boss_Pity_Guarantee_Count", 30)));
  const p = Math.max(0.0001, legProb / 100.0);
  const expectedKills = p >= 1.0 ? 1.0 : (1.0 - Math.pow(1.0 - p, pity)) / p;

  return {
    expectedHit,
    dps,
    ttk,
    ehp,
    attackFrames,
    legProb,
    expectedKills,
  };
}

function updateOverviewKpis() {
  const attrsMap = {};
  gLiveAttrs.forEach((a) => {
    attrsMap[a.id] = a.current;
  });
  const gtd = parseFloat(document.getElementById("inp-gtd")?.value) || 1.0;
  const ctd = parseFloat(document.getElementById("inp-ctd")?.value) || 1.0;
  const calc = computeSnapshotCombatMetrics(attrsMap, gMechanics, gtd, ctd, OVERVIEW_BENCHMARK_TARGET);

  const live = gLastTelemetry.live || {};
  const hasLiveHit = Number(live.last_hit_damage) > 0;
  const hasLiveDps = Number(live.last_dps) > 0;

  const dispHit = hasLiveHit ? Number(live.last_hit_damage) : calc.expectedHit;
  const dispDps = hasLiveDps ? Number(live.last_dps) : calc.dps;
  const dispTtk = OVERVIEW_BENCHMARK_TARGET.hp / Math.max(1, dispDps);

  document.getElementById("kpi-hit-source").textContent = hasLiveHit ? "实机命中" : "期望估算";
  document.getElementById("kpi-hit-dmg").textContent = Math.round(dispHit).toLocaleString();
  document.getElementById("kpi-hit-meta").textContent = hasLiveHit
    ? `理论期望单段: ${Math.round(calc.expectedHit).toLocaleString()}`
    : `暴击模式: ${["正常概率", "强制必暴", "强制白字", "强制超暴"][gMechanics.crit_force_mode] || "正常概率"}`;

  document.getElementById("kpi-dps-spd").textContent = `${gtd.toFixed(2)}x 流速`;
  document.getElementById("kpi-dps").textContent = Math.round(dispDps).toLocaleString();

  document.getElementById("kpi-ttk").textContent = dispTtk < 0.1 ? "< 0.10 s" : `${dispTtk.toFixed(2)} s`;

  const locks = Number(live.active_attr_locks ?? gLiveAttrs.filter((a) => a.locked).length ?? 0);
  document.getElementById("kpi-locks-tag").textContent = `${locks} 项锁定`;
  document.getElementById("kpi-drop-locks").textContent = `${calc.legProb.toFixed(2)}%`;
  document.getElementById("kpi-drop-meta").textContent = `期望 ${calc.expectedKills.toFixed(1)} 次击杀出金 · 保底 ${Math.round(getDropVal("Boss_Pity_Guarantee_Count", 30))} 次`;
}

function buildOverviewAttrRowHtml(spec) {
  const meta = gAttrMetaById[spec.id] || {
    id: spec.id,
    name: spec.enumName || `Attr_${spec.id}`,
    cn_name: spec.label,
    value_kind: spec.unit === "%" ? "permyriad_rate" : "flat",
  };
  const dispEnumName = spec.enumName || meta.name;
  const liveItem = gLiveAttrs.find((a) => a.id === spec.id) || {
    id: spec.id,
    current: spec.unit === "%" ? 10000 : 2400,
    permyriad: spec.unit === "%" || meta.value_kind === "permyriad_rate",
    locked: false,
  };
  const isPerm = Boolean(liveItem.permyriad);
  const humanVal = rawToHumanInput(liveItem.current, isPerm, spec.id, liveItem);
  const clampedRange = Math.min(spec.max, Math.max(spec.min, humanVal));
  const unitText = isPerm ? "%" : (spec.unit || "值");

  return `
    <div class="control-row">
      <div class="control-row-top">
        <div class="ctrl-title-wrap">
          <span class="ctrl-name">${escapeHtml(spec.label)}</span>
          <span class="ctrl-enum">#${spec.id} ${escapeHtml(dispEnumName)} · Raw ${liveItem.current}</span>
        </div>
        <label class="switch-label">
          <input
            type="checkbox"
            class="switch-input"
            ${liveItem.locked ? "checked" : ""}
            onchange="quickToggleLock(${spec.id}, this.checked)"
          />
          <span class="switch-track" aria-hidden="true"></span>
          <span>60Hz 锁</span>
        </label>
      </div>
      <div class="control-row-bar">
        <label for="ov-rng-${spec.id}" class="sr-only">${escapeHtml(spec.label)}滑条</label>
        <input
          type="range"
          id="ov-rng-${spec.id}"
          min="${spec.min}"
          max="${spec.max}"
          step="${spec.step}"
          value="${clampedRange}"
          oninput="document.getElementById('ov-inp-${spec.id}').value=this.value"
          onchange="applyOverviewAttr(${spec.id}, ${isPerm})"
        />
        <div class="input-unit-group">
          <label for="ov-inp-${spec.id}" class="sr-only">${escapeHtml(spec.label)}数值输入</label>
          <input
            type="number"
            id="ov-inp-${spec.id}"
            class="num-input"
            value="${humanVal}"
            step="${spec.step}"
            onkeydown="if(event.key==='Enter')this.blur()"
            onchange="applyOverviewAttr(${spec.id}, ${isPerm})"
          />
          <span class="unit-suffix">${escapeHtml(unitText)}</span>
        </div>
        <button type="button" class="btn btn-sm" onclick="openAggDrawer(${spec.id})">四维</button>
      </div>
    </div>
  `;
}

function renderOverviewGroups() {
  const dmgBox = document.getElementById("overview-dmg-list");
  const critBox = document.getElementById("overview-crit-list");
  const survBox = document.getElementById("overview-survival-list");
  if (dmgBox) dmgBox.innerHTML = OVERVIEW_DMG_SPECS.map(buildOverviewAttrRowHtml).join("");
  if (critBox) critBox.innerHTML = OVERVIEW_CRIT_SPECS.map(buildOverviewAttrRowHtml).join("");
  if (survBox) survBox.innerHTML = OVERVIEW_SURVIVAL_SPECS.map(buildOverviewAttrRowHtml).join("");
}

async function applyOverviewAttr(attrId, isPermyriad) {
  const inp = document.getElementById(`ov-inp-${attrId}`);
  if (!inp) return;
  const rawVal = humanInputToRaw(inp.value, isPermyriad, attrId);
  const res = await apiPost("/api/v1/attributes/set", {
    entity_id: gCurrentEntityId,
    attr_id: attrId,
    op: "direct",
    value: rawVal,
    locked: 1,
  });
  if (res.ok) {
    toast(`已锁定更新 #${attrId} ${gAttrMetaById[attrId]?.cn_name || ""} -> ${formatReadableValue(res.current ?? rawVal, isPermyriad, attrId)}`);
    await loadAttributes();
  } else {
    toast(`属性写入失败: ${res.error || "未知错误"}`, "err");
  }
}

async function quickToggleLock(attrId, locked) {
  const item = gLiveAttrs.find((a) => a.id === attrId);
  const curVal = item ? item.current : 0;
  const res = await apiPost("/api/v1/attributes/set", {
    entity_id: gCurrentEntityId,
    attr_id: attrId,
    op: "direct",
    value: curVal,
    locked: locked ? 1 : 0,
  });
  if (res.ok) {
    toast(`${locked ? "已开启 60Hz 锁定" : "已解除锁定"}: #${attrId} ${gAttrMetaById[attrId]?.cn_name || ""}`);
    await loadAttributes();
  }
}

// ============================================================================
// Mechanics, CritForceMode, DamageCapLimit & Physics (/api/v1/mechanics*)
// ============================================================================
function normalizeCritMode(val) {
  if (typeof val === "number") return Math.max(0, Math.min(3, val));
  const s = String(val || "").toLowerCase();
  if (s === "1" || s.includes("always") || s.includes("force_crit") || s.includes("100")) return 1;
  if (s === "2" || s.includes("never") || s.includes("no_crit") || s.includes("white")) return 2;
  if (s === "3" || s.includes("super") || s.includes("multi")) return 3;
  return 0;
}

async function loadMechanics(showMsg = false) {
  const res = await apiGet(`/api/v1/mechanics?entity_id=${gCurrentEntityId}`);
  if (res && res.ok) {
    const m = res.mechanics || res.data || res;
    gMechanics = {
      ...gMechanics,
      damage_cap_limit: Number(m.damage_cap_limit ?? m.DamageCapLimit ?? gMechanics.damage_cap_limit),
      crit_force_mode: normalizeCritMode(m.crit_force_mode ?? m.CritForceMode ?? gMechanics.crit_force_mode),
      skill_cooldown_scale: Number(m.skill_cooldown_scale ?? m.SkillCooldownScale ?? gMechanics.skill_cooldown_scale),
      skill_cost_scale: Number(m.skill_cost_scale ?? m.SkillCostScale ?? gMechanics.skill_cost_scale),
      super_armor: Boolean(m.super_armor ?? m.SuperArmor ?? gMechanics.super_armor),
      god_mode: Boolean(m.god_mode ?? m.invincible ?? m.lock_full_hp ?? gMechanics.god_mode),
      gravity_scale: Number(m.gravity_scale ?? m.GravityScale ?? gMechanics.gravity_scale),
      jump_z_velocity: Number(m.jump_z_velocity ?? m.JumpZVelocity ?? gMechanics.jump_z_velocity),
      ground_friction: Number(m.ground_friction ?? m.GroundFriction ?? gMechanics.ground_friction),
      max_walk_speed: Number(m.max_walk_speed ?? m.MaxWalkSpeed ?? gMechanics.max_walk_speed),
      max_walk_speed_crouched: Number(m.max_walk_speed_crouched ?? m.crouch_speed ?? m.MaxWalkSpeedCrouched ?? gMechanics.max_walk_speed_crouched),
      max_fly_speed: Number(m.max_fly_speed ?? m.MaxFlySpeed ?? gMechanics.max_fly_speed),
      max_acceleration: Number(m.max_acceleration ?? m.MaxAcceleration ?? gMechanics.max_acceleration),
      braking_deceleration_walking: Number(m.braking_deceleration_walking ?? m.BrakingDecelerationWalking ?? gMechanics.braking_deceleration_walking),
      air_control: Number(m.air_control ?? m.AirControl ?? gMechanics.air_control),
    };
  }
  syncMechanicsToUI();
  if (showMsg) toast("已读取底层机制与运动物理参数");
}

function syncMechanicsToUI() {
  const cap = Number(gMechanics.damage_cap_limit || 9999999);
  const inpCap = document.getElementById("inp-dmg-cap");
  const rngCap = document.getElementById("rng-dmg-cap");
  if (inpCap) inpCap.value = Math.round(cap);
  if (rngCap) rngCap.value = Math.min(99999999, Math.max(10000, cap));

  document.querySelectorAll("#crit-force-group .seg-btn").forEach((b) => {
    b.classList.toggle("active", Number(b.dataset.critMode) === Number(gMechanics.crit_force_mode));
  });

  const swCd = document.getElementById("sw-zero-cd");
  const swCost = document.getElementById("sw-zero-cost");
  const swArmor = document.getElementById("sw-super-armor");
  const swGod = document.getElementById("sw-god-mode");
  if (swCd) swCd.checked = Number(gMechanics.skill_cooldown_scale) <= 0.001;
  if (swCost) swCost.checked = Number(gMechanics.skill_cost_scale) <= 0.001;
  if (swArmor) swArmor.checked = Boolean(gMechanics.super_armor);
  if (swGod) swGod.checked = Boolean(gMechanics.god_mode);

  const setField = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.value = val;
  };
  setField("phy-gravity", gMechanics.gravity_scale);
  setField("phy-jump", gMechanics.jump_z_velocity);
  setField("phy-friction", gMechanics.ground_friction);
  setField("phy-walk", gMechanics.max_walk_speed);
  setField("phy-crouch", gMechanics.max_walk_speed_crouched);
  setField("phy-fly", gMechanics.max_fly_speed);
  setField("phy-accel", gMechanics.max_acceleration);
  setField("phy-brake", gMechanics.braking_deceleration_walking);
  setField("phy-air", gMechanics.air_control);
  setField("phy-cd-scale", gMechanics.skill_cooldown_scale);
  setField("phy-cost-scale", gMechanics.skill_cost_scale);
}

function syncDmgCapInput(val) {
  const inp = document.getElementById("inp-dmg-cap");
  if (inp) inp.value = Math.round(Number(val));
}

async function setDamageCapQuick(val) {
  document.getElementById("inp-dmg-cap").value = val;
  await applyDamageCap();
}

async function applyDamageCap() {
  const val = Math.max(1, parseInt(document.getElementById("inp-dmg-cap").value, 10) || 9999999);
  gMechanics.damage_cap_limit = val;
  const res = await apiPost("/api/v1/mechanics/set", {
    entity_id: gCurrentEntityId,
    damage_cap_limit: val,
    DamageCapLimit: val,
  });
  syncMechanicsToUI();
  updateOverviewKpis();
  toast(res.ok ? `单段伤害上限已设为 ${val.toLocaleString()}` : `已本地暂存单段上限 ${val.toLocaleString()}`);
}

async function setCritForceMode(modeInt) {
  const modeNames = ["normal", "always_crit", "never_crit", "super_crit"];
  const cnLabels = ["正常概率结算", "强制 100% 必暴", "强制白字禁暴", "强制多段超暴"];
  gMechanics.crit_force_mode = modeInt;
  syncMechanicsToUI();
  const res = await apiPost("/api/v1/mechanics/set", {
    entity_id: gCurrentEntityId,
    crit_force_mode: modeInt,
    CritForceMode: modeInt,
    crit_mode: modeNames[modeInt],
  });
  updateOverviewKpis();
  toast(`${res.ok ? "已生效" : "已设定"}暴击判定模式: ${cnLabels[modeInt]}`);
}

async function toggleCombatMechanic(kind, enabled) {
  const payload = { entity_id: gCurrentEntityId };
  let label = "";

  if (kind === "zero_cd") {
    gMechanics.skill_cooldown_scale = enabled ? 0 : 1.0;
    payload.skill_cooldown_scale = gMechanics.skill_cooldown_scale;
    payload.zero_cooldown = enabled;
    label = enabled ? "已开启技能零冷却 (0 CD)" : "已恢复正常技能冷却";
  } else if (kind === "zero_cost") {
    gMechanics.skill_cost_scale = enabled ? 0 : 1.0;
    payload.skill_cost_scale = gMechanics.skill_cost_scale;
    payload.infinite_energy = enabled;
    label = enabled ? "已开启技能零消耗 (无限能量/体力)" : "已恢复正常能量消耗";
  } else if (kind === "super_armor") {
    gMechanics.super_armor = enabled;
    payload.super_armor = enabled;
    label = enabled ? "已开启全程霸体免硬直" : "已关闭全程霸体";
  } else if (kind === "god_mode") {
    gMechanics.god_mode = enabled;
    payload.god_mode = enabled;
    payload.invincible = enabled;
    payload.lock_full_hp = enabled;
    label = enabled ? "已开启受击无敌 + 60Hz 锁满血" : "已解除受击无敌与锁血";
    if (enabled) {
      const maxHp = getAttrRaw(1, 50000);
      await apiPost("/api/v1/attributes/set", {
        entity_id: gCurrentEntityId,
        attr_id: 2,
        op: "direct",
        value: maxHp,
        locked: 1,
      });
    } else {
      await quickToggleLock(2, false);
    }
  }

  await apiPost("/api/v1/mechanics/set", payload);
  syncMechanicsToUI();
  updateOverviewKpis();
  toast(label);
}

async function applyPhysicsForm() {
  const payload = {
    entity_id: gCurrentEntityId,
    gravity_scale: parseFloat(document.getElementById("phy-gravity").value) || 1.5,
    jump_z_velocity: parseFloat(document.getElementById("phy-jump").value) || 600,
    ground_friction: parseFloat(document.getElementById("phy-friction").value) || 8.0,
    max_walk_speed: parseFloat(document.getElementById("phy-walk").value) || 600,
    max_walk_speed_crouched: parseFloat(document.getElementById("phy-crouch").value) || 300,
    crouch_speed: parseFloat(document.getElementById("phy-crouch").value) || 300,
    max_fly_speed: parseFloat(document.getElementById("phy-fly").value) || 1000,
    max_acceleration: parseFloat(document.getElementById("phy-accel").value) || 2048,
    braking_deceleration_walking: parseFloat(document.getElementById("phy-brake").value) || 2048,
    air_control: parseFloat(document.getElementById("phy-air").value) || 0.35,
    skill_cooldown_scale: parseFloat(document.getElementById("phy-cd-scale").value) ?? 1.0,
    skill_cost_scale: parseFloat(document.getElementById("phy-cost-scale").value) ?? 1.0,
  };
  Object.assign(gMechanics, payload);
  const res = await apiPost("/api/v1/mechanics/set", { ...payload, lock_mechanics: 1 });
  await apiPost("/api/v1/speed/set", {
    entity_id: gCurrentEntityId,
    max_walk_speed: payload.max_walk_speed,
    lock_walk: 1,
  });
  syncMechanicsToUI();
  toast(res.ok ? "角色底层运动物理与冷却消耗倍率已全部下发并开启 60Hz 锁定" : "已更新物理参数配置");
  await loadAttributes();
}

async function resetPhysicsDefaults() {
  Object.assign(gMechanics, {
    gravity_scale: 1.5,
    jump_z_velocity: 600,
    ground_friction: 8.0,
    max_walk_speed: 600,
    max_walk_speed_crouched: 300,
    max_fly_speed: 1000,
    max_acceleration: 2048,
    braking_deceleration_walking: 2048,
    air_control: 0.35,
    skill_cooldown_scale: 1.0,
    skill_cost_scale: 1.0,
  });
  syncMechanicsToUI();
  await apiPost("/api/v1/mechanics/set", { entity_id: gCurrentEntityId, reset_mechanics: 1, lock_mechanics: 0 });
  await loadAttributes();
}

// ============================================================================
// Speed & Time Dilation (/api/v1/speed/set)
// ============================================================================
function syncSpeedInput(kind, val) {
  const inp = document.getElementById(`inp-${kind}`);
  if (!inp) return;
  inp.value = kind === "walk" ? Math.round(Number(val)) : Number(val).toFixed(2);
}

async function setQuickGtd(val) {
  document.getElementById("inp-gtd").value = Number(val).toFixed(2);
  document.getElementById("rng-gtd").value = Math.min(5.0, val);
  const chkG = document.getElementById("chk-lock-gtd");
  if (chkG) chkG.checked = Math.abs(Number(val) - 1.0) > 0.001;
  await applySpeedPanel();
}

async function applySpeedPanel(changedKind = null) {
  const gtd = parseFloat(document.getElementById("inp-gtd").value) || 1.0;
  const ctd = parseFloat(document.getElementById("inp-ctd").value) || 1.0;
  const walk = parseFloat(document.getElementById("inp-walk").value) || 600.0;

  // Automatically engage 60Hz frame lock when user drags/edits a speed control so UE5 Tick Systems don't overwrite it in 16ms!
  if (changedKind === "gtd") {
    document.getElementById("chk-lock-gtd").checked = Math.abs(gtd - 1.0) > 0.001;
  } else if (changedKind === "ctd") {
    document.getElementById("chk-lock-ctd").checked = Math.abs(ctd - 1.0) > 0.001;
  } else if (changedKind === "walk") {
    document.getElementById("chk-lock-walk").checked = true;
  }

  const res = await apiPost("/api/v1/speed/set", {
    entity_id: gCurrentEntityId,
    global_time_dilation: gtd,
    lock_global: document.getElementById("chk-lock-gtd").checked ? 1 : 0,
    custom_time_dilation: ctd,
    lock_custom: document.getElementById("chk-lock-ctd").checked ? 1 : 0,
    max_walk_speed: walk,
    lock_walk: document.getElementById("chk-lock-walk").checked ? 1 : 0,
  });
  if (res.ok) {
    toast(`流速已生效: 全局 ${gtd.toFixed(2)}x · 角色 ${ctd.toFixed(2)}x · 移速 ${Math.round(walk)} cm/s`);
    pollTelemetry();
  }
  updateOverviewKpis();
}

async function applyAttrSpeedRatios(lockRatios = true) {
  const atkPct = parseFloat(document.getElementById("inp-atk-spd-pct").value) || 100;
  const movePct = parseFloat(document.getElementById("inp-move-spd-pct").value) || 100;
  document.getElementById("rng-atk-spd").value = Math.min(400, Math.max(20, atkPct));
  const res = await apiPost("/api/v1/speed/set", {
    entity_id: gCurrentEntityId,
    attack_speed_ratio: Math.round(atkPct * 100),
    move_speed_ratio: Math.round(movePct * 100),
    lock_ratios: lockRatios ? 1 : 0,
  });
  if (res.ok) {
    toast(`已同步攻速 ${atkPct}% · 移速倍率 ${movePct}%`);
    await loadAttributes();
  }
}

async function resetSpeedOnly() {
  document.getElementById("chk-lock-gtd").checked = false;
  document.getElementById("chk-lock-ctd").checked = false;
  document.getElementById("chk-lock-walk").checked = false;
  document.getElementById("inp-gtd").value = "1.00";
  document.getElementById("inp-ctd").value = "1.00";
  document.getElementById("inp-walk").value = "600";
  document.getElementById("inp-atk-spd-pct").value = "100";
  document.getElementById("inp-move-spd-pct").value = "100";
  await applySpeedPanel();
  await applyAttrSpeedRatios(false);
}

// ============================================================================
// Drop Rates, Multi-Crit, Affix Weights & 10,000 Monte Carlo (/api/v1/tables*)
// ============================================================================
function getDropVal(key, fallback = 0) {
  const row = gDropRates.find((d) => d.key === key);
  return row ? Number(row.value) : fallback;
}

async function loadTables(showMsg = false) {
  const res = await apiGet("/api/v1/tables");
  if (res && res.ok) {
    // Normalize drop_rates (supports array or dict)
    let incomingDrops = [];
    if (Array.isArray(res.drop_rates)) {
      incomingDrops = res.drop_rates;
    } else if (res.drop_rates && typeof res.drop_rates === "object") {
      incomingDrops = Object.entries(res.drop_rates).map(([k, v]) =>
        typeof v === "object" ? { key: k, ...v } : { key: k, value: v }
      );
    }

    if (incomingDrops.length > 0) {
      const rareRow = incomingDrops.find((r) => (r.key || r.name) === "Boss_Rare_Drop_Prob");
      gProbUsesUnitInterval = Boolean(
        rareRow &&
        Number(rareRow.default_value ?? rareRow.default ?? rareRow.value ?? 60) <= 1.0 &&
        rareRow.unit !== "%"
      );

      const metaMap = {};
      DEFAULT_DROP_CATALOG.forEach((d) => {
        metaMap[d.key] = d;
      });

      const merged = [];
      const seen = new Set();

      incomingDrops.forEach((r) => {
        const k = r.key || r.name;
        if (!k) return;
        seen.add(k);
        const defMeta = metaMap[k] || {};
        const isProbKey = k.endsWith("_Prob") || defMeta.unit === "%";
        let uiVal = Number(r.value ?? defMeta.value ?? 0);
        let defVal = Number(r.default_value ?? r.default ?? defMeta.default_value ?? uiVal);
        if (isProbKey && gProbUsesUnitInterval) {
          uiVal = Number((uiVal * 100.0).toFixed(3));
          defVal = Number((defVal * 100.0).toFixed(3));
        }
        let grp = defMeta.group || "core";
        if (k.startsWith("MultiCrit_")) grp = "multicrit";
        else if (k.startsWith("Affix_")) grp = "affix";

        merged.push({
          key: k,
          cn_name: r.cn_name || r.label || defMeta.cn_name || k,
          group: grp,
          unit: isProbKey ? "%" : (r.unit || defMeta.unit || ""),
          min: defMeta.min ?? (isProbKey ? 0 : 0),
          max: defMeta.max ?? (isProbKey ? 100 : Math.max(100, uiVal * 4)),
          step: defMeta.step ?? (isProbKey ? 0.5 : 1),
          value: uiVal,
          default_value: defVal,
          locked: Boolean(r.locked),
          is_prob_key: isProbKey,
        });
      });

      DEFAULT_DROP_CATALOG.forEach((d) => {
        if (!seen.has(d.key)) {
          merged.push({ ...d, locked: false, is_prob_key: d.unit === "%" });
        }
      });
      gDropRates = merged;
    }

    // Normalize skill_rows
    if (Array.isArray(res.skill_rows) && res.skill_rows.length > 0) {
      gSkillRows = res.skill_rows.map((s, idx) => {
        const defS = DEFAULT_SKILL_ROWS[idx] || {};
        return {
          ...s,
          key: s.key || s.skill_id || s.id || defS.key || `Skill_${idx + 1}`,
          cn_name: s.cn_name || s.name || s.label || defS.cn_name || `技能 #${idx + 1}`,
          motion_pct: Number(s.motion_pct ?? s.motion_rate ?? s.damage_ratio_pct ?? defS.motion_pct ?? 100),
          stagger_pct: Number(s.stagger_pct ?? s.stagger_rate ?? s.poise_pct ?? defS.stagger_pct ?? 100),
          anomaly_pct: Number(s.anomaly_pct ?? s.anomaly_rate ?? s.buildup_pct ?? defS.anomaly_pct ?? 100),
          cooldown_ms: Number(s.cooldown_ms ?? s.cd_ms ?? defS.cooldown_ms ?? 0),
          energy_cost: Number(s.energy_cost ?? s.cost ?? defS.energy_cost ?? 0),
          hit_count: Number(s.hit_count ?? s.hits ?? defS.hit_count ?? 1),
          locked: Boolean(s.locked),
        };
      });
    }
  }

  renderDropRateControls();
  renderSkillsTable();
  updateOverviewKpis();
  if (showMsg) toast("已刷新爆率概率表与八大技能底层表");
}

function buildDropControlRow(item) {
  const safeKey = item.key.replace(/[^a-zA-Z0-9_-]/g, "_");
  const clamped = Math.min(item.max, Math.max(item.min, Number(item.value)));
  return `
    <div class="control-row">
      <div class="control-row-top">
        <div class="ctrl-title-wrap">
          <span class="ctrl-name">${escapeHtml(item.cn_name)}</span>
          <span class="ctrl-enum">${escapeHtml(item.key)} (默认 ${item.default_value}${escapeHtml(item.unit)})</span>
        </div>
        <label class="switch-label">
          <input
            type="checkbox"
            id="dr-lck-${safeKey}"
            class="switch-input"
            ${item.locked ? "checked" : ""}
            onchange="applyDropItem('${escapeHtml(item.key)}', '${safeKey}')"
          />
          <span class="switch-track" aria-hidden="true"></span>
          <span>锁定</span>
        </label>
      </div>
      <div class="control-row-bar">
        <label for="dr-rng-${safeKey}" class="sr-only">${escapeHtml(item.cn_name)}滑条</label>
        <input
          type="range"
          id="dr-rng-${safeKey}"
          min="${item.min}"
          max="${item.max}"
          step="${item.step}"
          value="${clamped}"
          oninput="onDropSliderInput('${escapeHtml(item.key)}', '${safeKey}', this.value)"
          onchange="applyDropItem('${escapeHtml(item.key)}', '${safeKey}')"
        />
        <div class="input-unit-group">
          <label for="dr-inp-${safeKey}" class="sr-only">${escapeHtml(item.cn_name)}输入值</label>
          <input
            type="number"
            id="dr-inp-${safeKey}"
            class="num-input"
            value="${item.value}"
            step="${item.step}"
            onkeydown="if(event.key==='Enter')this.blur()"
            onchange="applyDropItem('${escapeHtml(item.key)}', '${safeKey}')"
          />
          <span class="unit-suffix">${escapeHtml(item.unit)}</span>
        </div>
      </div>
    </div>
  `;
}

function renderDropRateControls() {
  const coreBox = document.getElementById("drop-core-list");
  const mcBox = document.getElementById("drop-multicrit-list");
  const affixBox = document.getElementById("drop-affix-list");
  if (!coreBox || !mcBox || !affixBox) return;

  coreBox.innerHTML = gDropRates.filter((d) => d.group === "core").map(buildDropControlRow).join("");
  mcBox.innerHTML = gDropRates.filter((d) => d.group === "multicrit").map(buildDropControlRow).join("");
  affixBox.innerHTML = gDropRates.filter((d) => d.group === "affix").map(buildDropControlRow).join("");
  updateAffixWeightBar();
}

function onDropSliderInput(rawKey, safeKey, val) {
  const inp = document.getElementById(`dr-inp-${safeKey}`);
  if (inp) inp.value = val;
  const found = gDropRates.find((d) => d.key === rawKey);
  if (found) found.value = Number(val);
  if (rawKey.startsWith("Affix_")) updateAffixWeightBar();
}

function updateAffixWeightBar() {
  const wCrit = Math.max(0, getDropVal("Affix_CritSubstat_Weight", 120));
  const wAtk = Math.max(0, getDropVal("Affix_AtkMulti_Weight", 280));
  const wDef = Math.max(0, getDropVal("Affix_DefHp_Weight", 600));
  const total = Math.max(1, wCrit + wAtk + wDef);

  const pCrit = ((wCrit / total) * 100).toFixed(1);
  const pAtk = ((wAtk / total) * 100).toFixed(1);
  const pDef = ((wDef / total) * 100).toFixed(1);

  const totEl = document.getElementById("affix-total-weight");
  const barEl = document.getElementById("affix-share-bar");
  const legEl = document.getElementById("affix-share-legend");
  if (totEl) totEl.textContent = `总权重 ${Math.round(wCrit + wAtk + wDef)}`;
  if (barEl) {
    barEl.innerHTML = `
      <div class="weight-seg-crit" style="width:${pCrit}%;"></div>
      <div class="weight-seg-atk" style="width:${pAtk}%;"></div>
      <div class="weight-seg-def" style="width:${pDef}%;"></div>
    `;
  }
  if (legEl) {
    legEl.innerHTML = `
      <span>双暴词条: <strong class="mono">${pCrit}%</strong></span>
      <span>攻击/乘区: <strong class="mono">${pAtk}%</strong></span>
      <span>防御/生命: <strong class="mono">${pDef}%</strong></span>
    `;
  }
}

async function applyDropItem(key, safeKey) {
  const inp = document.getElementById(`dr-inp-${safeKey}`);
  const lck = document.getElementById(`dr-lck-${safeKey}`);
  const item = gDropRates.find((d) => d.key === key);
  if (!inp || !item) return;

  const uiVal = parseFloat(inp.value);
  if (Number.isNaN(uiVal)) return;
  item.value = uiVal;
  item.locked = Boolean(lck?.checked);

  const rng = document.getElementById(`dr-rng-${safeKey}`);
  if (rng) rng.value = Math.min(item.max, Math.max(item.min, uiVal));
  updateAffixWeightBar();

  const wireValue = item.is_prob_key && gProbUsesUnitInterval ? uiVal / 100.0 : uiVal;
  const res = await apiPost("/api/v1/tables/drop_set", {
    key,
    value: wireValue,
    locked: item.locked,
  });

  toast(res.ok ? `已更新 ${item.cn_name} -> ${uiVal}${item.unit}` : `已本地更新 ${item.cn_name} -> ${uiVal}${item.unit}`);
  updateOverviewKpis();
  if (gCurrentWorkspace === "droprate") {
    runMonteCarloSim();
  }
}

async function resetDropTables() {
  const res = await apiPost("/api/v1/tables/reset", { target: "drop_rates" });
  gDropRates = DEFAULT_DROP_CATALOG.map((d) => ({ ...d, locked: false, is_prob_key: d.unit === "%" }));
  await loadTables(false);
  await runMonteCarloSim();
  toast(res.ok ? "已还原默认爆率与词条权重配置" : "已重置本地爆率表至默认值");
}

function runLocalMonteCarloFallback(trials = 10000) {
  const mult = Math.max(0.01, getDropVal("Global_DropRate_Multiplier", 1.0));
  const countMult = Math.max(1, getDropVal("Global_DropCount_Multiplier", 1.0));
  const pLeg = Math.min(1.0, Math.max(0.0, (getDropVal("Boss_Legendary_Drop_Prob", 5.0) * mult) / 100.0));
  const pEpic = Math.min(1.0, Math.max(0.0, (getDropVal("Boss_Epic_Drop_Prob", 25.0) * mult) / 100.0));
  const pRare = Math.min(1.0, Math.max(0.0, (getDropVal("Boss_Rare_Drop_Prob", 60.0) * mult) / 100.0));
  const pity = Math.max(1, Math.round(getDropVal("Boss_Pity_Guarantee_Count", 30)));

  const pT2 = Math.min(1.0, Math.max(0.0, getDropVal("MultiCrit_Tier2_Prob", 15.0) / 100.0));
  const pT3 = Math.min(1.0, Math.max(0.0, getDropVal("MultiCrit_Tier3_Prob", 4.0) / 100.0));

  let legHits = 0;
  let epicHits = 0;
  let rareHits = 0;
  let t2Hits = 0;
  let t3Hits = 0;
  let streak = 0;
  const killsToGold = [];

  for (let i = 0; i < trials; i++) {
    streak++;
    const gotGold = streak >= pity || Math.random() < pLeg;
    if (gotGold) {
      legHits++;
      killsToGold.push(streak);
      streak = 0;
    }
    if (Math.random() < pEpic) epicHits++;
    if (Math.random() < pRare) rareHits++;
    if (Math.random() < pT2) t2Hits++;
    if (Math.random() < pT3) t3Hits++;
  }

  if (killsToGold.length === 0) killsToGold.push(pity);
  killsToGold.sort((a, b) => a - b);

  const q = (pct) => killsToGold[Math.min(killsToGold.length - 1, Math.floor(killsToGold.length * pct))];
  const meanKills = killsToGold.reduce((s, v) => s + v, 0) / killsToGold.length;

  // Baseline 1.0x (5% leg, 30 pity) theoretical mean kills
  const baseP = 0.05;
  const baseMean = (1 - Math.pow(1 - baseP, 30)) / baseP;

  const bucketDefs = [
    { label: "1 ~ 5 次", min: 1, max: 5 },
    { label: "6 ~ 10 次", min: 6, max: 10 },
    { label: "11 ~ 20 次", min: 11, max: 20 },
    { label: "21 ~ 29 次", min: 21, max: Math.max(21, pity - 1) },
    { label: `保底 (${pity}次+)`, min: pity, max: 999999 },
  ];
  const buckets = bucketDefs.map((b) => {
    const cnt = killsToGold.filter((k) => k >= b.min && k <= b.max).length;
    return {
      label: b.label,
      count: cnt,
      share_pct: Number(((cnt / killsToGold.length) * 100).toFixed(1)),
    };
  });

  const effTheoLeg = (1.0 / Math.max(1.0, (1 - Math.pow(1 - Math.max(1e-6, pLeg), pity)) / Math.max(1e-6, pLeg))) * 100;

  return {
    trials,
    mean_kills_to_legendary: Number(meanKills.toFixed(2)),
    baseline_mean_kills: Number(baseMean.toFixed(2)),
    p50_kills: q(0.5),
    p90_kills: q(0.9),
    p99_kills: q(0.99),
    rates: [
      { label: "Boss 金色传说 (含保底)", theoretical_pct: effTheoLeg, empirical_pct: (legHits / trials) * 100 },
      { label: "Boss 紫色史诗掉落", theoretical_pct: pEpic * 100, empirical_pct: (epicHits / trials) * 100 },
      { label: "Boss 蓝色稀有掉落", theoretical_pct: pRare * 100, empirical_pct: (rareHits / trials) * 100 },
      { label: "二阶多段超暴触发", theoretical_pct: pT2 * 100, empirical_pct: (t2Hits / trials) * 100 },
      { label: "三阶多段超暴触发", theoretical_pct: pT3 * 100, empirical_pct: (t3Hits / trials) * 100 },
    ],
    buckets,
    session_50: {
      legendary: Number((((legHits / trials) * 50) * countMult).toFixed(2)),
      epic: Number((((epicHits / trials) * 50) * countMult).toFixed(1)),
      rare: Number((((rareHits / trials) * 50) * countMult).toFixed(1)),
    },
  };
}

async function runMonteCarloSim() {
  const res = await apiPost("/api/v1/prob/simulate", {
    trials: 10000,
    iterations: 10000,
    sample_count: 10000,
    kills_per_session: 50,
    session_kills: 50,
    compare_with_baseline: true,
    entity_id: gCurrentEntityId,
    global_drop_mult: getDropVal("Global_DropRate_Multiplier", 1.0),
    drop_count_mult: getDropVal("Global_DropCount_Multiplier", 1.0),
    legendary_prob_pct: getDropVal("Boss_Legendary_Drop_Prob", 5.0),
    epic_prob_pct: getDropVal("Boss_Epic_Drop_Prob", 25.0),
    rare_prob_pct: getDropVal("Boss_Rare_Drop_Prob", 60.0),
    pity_count: Math.round(getDropVal("Boss_Pity_Guarantee_Count", 30)),
    tier2_super_crit_pct: getDropVal("MultiCrit_Tier2_Prob", 15.0),
    tier3_ultra_crit_pct: getDropVal("MultiCrit_Tier3_Prob", 4.0),
    crit_chance_pct: getAttrRaw(101, 2500) / 100.0,
    crit_damage_pct: getAttrRaw(102, 15000) / 100.0,
    affix_weights: {
      crit: getDropVal("Affix_CritSubstat_Weight", 120),
      atk_multi: getDropVal("Affix_AtkMulti_Weight", 280),
      def_hp: getDropVal("Affix_DefHp_Weight", 600),
    },
  });

  const localSim = runLocalMonteCarloFallback(10000);
  const src = (res && res.ok) ? (res.simulation || res.result || res) : localSim;

  const fld = src.first_legendary_distribution || {};
  const quantilesObj = fld.quantiles || src.quantiles || src.luck_quantiles || {};
  const baseShifts = src.baseline_comparison?.shifts || {};

  const meanKills = Number(
    quantilesObj.mean_kills ?? src.mean_kills_to_legendary ?? src.mean_kills ?? localSim.mean_kills_to_legendary
  );
  const baseMean = Number(
    baseShifts.mean_kills_to_legendary?.baseline ?? src.baseline_mean_kills ?? src.baseline_1x_mean_kills ?? localSim.baseline_mean_kills
  );
  const p50 = Number(quantilesObj.p50_kills ?? src.p50_kills ?? quantilesObj.p50 ?? quantilesObj.P50 ?? localSim.p50_kills);
  const p90 = Number(quantilesObj.p90_kills ?? src.p90_kills ?? quantilesObj.p90 ?? quantilesObj.P90 ?? localSim.p90_kills);
  const p99 = Number(quantilesObj.p99_kills ?? src.p99_kills ?? quantilesObj.p99 ?? quantilesObj.P99 ?? localSim.p99_kills);

  const sessionObj = src.session_loot_yield || src.session_50 || src.loot_per_50_kills || src.session_yield || localSim.session_50;
  const leg50 = Number(sessionObj.legendary_items ?? sessionObj.legendary ?? localSim.session_50.legendary);
  const epic50 = Number(sessionObj.epic_items ?? sessionObj.epic ?? localSim.session_50.epic);
  const rare50 = Number(sessionObj.rare_items ?? sessionObj.rare ?? localSim.session_50.rare);

  document.getElementById("mc-mean-kills").textContent = `${meanKills.toFixed(1)} 次`;
  const speedUpRatio = Number(baseShifts.acquisition_speedup_factor ?? (baseMean / Math.max(0.1, meanKills)));
  document.getElementById("mc-baseline-delta").textContent =
    `1.0x 基线 ${baseMean.toFixed(1)} 次 · 出金效率 ${speedUpRatio.toFixed(2)}x`;

  document.getElementById("mc-yield-50").textContent = `${leg50.toFixed(2)} 金`;
  document.getElementById("mc-yield-epic-50").textContent = `50杀伴生: ${epic50.toFixed(1)} 紫 / ${rare50.toFixed(1)} 蓝`;
  document.getElementById("mc-quantiles").textContent = `${p50} / ${p90} / ${p99}`;
  document.getElementById("mc-quantiles-sub").textContent = `P50=${p50}次 · P90=${p90}次 · P99=${p99}次`;

  // Rates comparison table
  let rateRows = src.rates || src.comparisons || null;
  if (!Array.isArray(rateRows) || rateRows.length === 0) {
    if (src.drop_rates && src.drop_rates.legendary) {
      const dr = src.drop_rates;
      const ht = src.hit_tier_distribution || {};
      const htTheo = ht.theoretical || {};
      rateRows = [
        {
          label: "Boss 金色传说 (含保底)",
          theoretical_pct: Number(dr.legendary.theoretical_with_pity_pct ?? dr.legendary.base_prob_pct ?? 0),
          empirical_pct: Number(dr.legendary.empirical_pct ?? 0),
        },
        {
          label: "Boss 紫色史诗掉落",
          theoretical_pct: Number(dr.epic?.theoretical_with_pity_pct ?? dr.epic?.base_prob_pct ?? 0),
          empirical_pct: Number(dr.epic?.empirical_pct ?? 0),
        },
        {
          label: "Boss 蓝色稀有掉落",
          theoretical_pct: Number(dr.rare?.theoretical_with_pity_pct ?? dr.rare?.base_prob_pct ?? 0),
          empirical_pct: Number(dr.rare?.empirical_pct ?? 0),
        },
        {
          label: "二阶多段超暴触发",
          theoretical_pct: Number(htTheo.tier2_super_crit_pct ?? localSim.rates[3].theoretical_pct),
          empirical_pct: Number(ht.tier2_super_crit_pct ?? localSim.rates[3].empirical_pct),
        },
        {
          label: "三阶多段超暴触发",
          theoretical_pct: Number(htTheo.tier3_ultra_crit_pct ?? localSim.rates[4].theoretical_pct),
          empirical_pct: Number(ht.tier3_ultra_crit_pct ?? localSim.rates[4].empirical_pct),
        },
      ];
    } else if (src.theoretical && src.empirical) {
      rateRows = [
        {
          label: "Boss 金色传说 (含保底)",
          theoretical_pct: Number(src.theoretical.legendary_pct ?? src.theoretical.legendary * 100 ?? localSim.rates[0].theoretical_pct),
          empirical_pct: Number(src.empirical.legendary_pct ?? src.empirical.legendary * 100 ?? localSim.rates[0].empirical_pct),
        },
        {
          label: "Boss 紫色史诗掉落",
          theoretical_pct: Number(src.theoretical.epic_pct ?? src.theoretical.epic * 100 ?? localSim.rates[1].theoretical_pct),
          empirical_pct: Number(src.empirical.epic_pct ?? src.empirical.epic * 100 ?? localSim.rates[1].empirical_pct),
        },
        {
          label: "Boss 蓝色稀有掉落",
          theoretical_pct: Number(src.theoretical.rare_pct ?? src.theoretical.rare * 100 ?? localSim.rates[2].theoretical_pct),
          empirical_pct: Number(src.empirical.rare_pct ?? src.empirical.rare * 100 ?? localSim.rates[2].empirical_pct),
        },
        localSim.rates[3],
        localSim.rates[4],
      ];
    } else {
      rateRows = localSim.rates;
    }
  }

  document.getElementById("mc-rates-tbody").innerHTML = rateRows.map((r) => {
    const theo = Number(r.theoretical_pct ?? r.theoretical ?? 0);
    const emp = Number(r.empirical_pct ?? r.empirical ?? 0);
    const diff = emp - theo;
    return `
      <tr>
        <td>${escapeHtml(r.label || r.name)}</td>
        <td class="num-col mono">${theo.toFixed(2)}%</td>
        <td class="num-col mono">${emp.toFixed(2)}%</td>
        <td class="num-col mono">${diff >= 0 ? "+" : ""}${diff.toFixed(2)}%</td>
      </tr>
    `;
  }).join("");

  // Histogram bars
  const rawBuckets = Array.isArray(fld.buckets || src.buckets || src.histogram || src.kill_distribution)
    ? (fld.buckets || src.buckets || src.histogram || src.kill_distribution)
    : localSim.buckets;
  const maxShare = Math.max(1, ...rawBuckets.map((b) => Number(b.empirical_pct ?? b.share_pct ?? b.pct ?? b.percentage ?? 0)));

  document.getElementById("mc-histogram-box").innerHTML = rawBuckets.map((b) => {
    const share = Number(b.empirical_pct ?? b.share_pct ?? b.pct ?? b.percentage ?? 0);
    const cnt = Number(b.count ?? 0);
    const widthPct = Math.min(100, (share / maxShare) * 100).toFixed(1);
    return `
      <div class="dist-row">
        <span class="dist-label">${escapeHtml(b.label || b.bucket)}</span>
        <div class="dist-track"><div class="dist-fill" style="width:${widthPct}%;"></div></div>
        <span class="dist-val">${share.toFixed(1)}% (${cnt})</span>
      </div>
    `;
  }).join("");

  const summaryEl = document.getElementById("mc-session-summary");
  if (summaryEl) {
    const godRollPct = src.drop_rates?.affix_rates?.double_crit_pct;
    const affixNote = godRollPct !== undefined ? ` · 双暴极品词条命中率 ${Number(godRollPct).toFixed(2)}%` : "";
    summaryEl.innerHTML = `
      <div class="log-row">[实测结论] 抽样 10,000 次击杀序列 · 当前全局爆率 ${getDropVal("Global_DropRate_Multiplier", 1).toFixed(2)}x · 掉落数量 ${getDropVal("Global_DropCount_Multiplier", 1).toFixed(1)}x${escapeHtml(affixNote)}</div>
      <div class="log-row">[每 50 次 Boss 击杀期望收益] 金色传说 ${leg50.toFixed(2)} 件 · 紫色史诗 ${epic50.toFixed(1)} 件 · 蓝色稀有 ${rare50.toFixed(1)} 件</div>
      <div class="log-row">[对比 1.0x 默认基线] 平均出金耗时由 ${baseMean.toFixed(1)} 次变化至 ${meanKills.toFixed(1)} 次 (综合获取效率 ${speedUpRatio.toFixed(2)}x)</div>
    `;
  }
}

// ============================================================================
// Skills Table (/api/v1/tables/skill_set)
// ============================================================================
function renderSkillsTable() {
  const tbody = document.getElementById("skills-table-body");
  if (!tbody) return;
  tbody.innerHTML = gSkillRows.map((row, idx) => `
    <tr class="${row.locked ? "is-locked" : ""}">
      <td>
        <div class="ctrl-name">${escapeHtml(row.cn_name)}</div>
        <div class="ctrl-enum">${escapeHtml(row.key)}</div>
      </td>
      <td class="num-col">
        <input type="number" id="sk-mot-${idx}" class="num-input input-sm" aria-label="${escapeHtml(row.cn_name)}动作倍率" value="${row.motion_pct}" step="10" />
      </td>
      <td class="num-col">
        <input type="number" id="sk-stg-${idx}" class="num-input input-sm" aria-label="${escapeHtml(row.cn_name)}削韧倍率" value="${row.stagger_pct}" step="10" />
      </td>
      <td class="num-col">
        <input type="number" id="sk-ano-${idx}" class="num-input input-sm" aria-label="${escapeHtml(row.cn_name)}异常积蓄" value="${row.anomaly_pct}" step="10" />
      </td>
      <td class="num-col">
        <input type="number" id="sk-cd-${idx}" class="num-input input-sm" aria-label="${escapeHtml(row.cn_name)}冷却时间毫秒" value="${row.cooldown_ms}" step="100" />
      </td>
      <td class="num-col">
        <input type="number" id="sk-cost-${idx}" class="num-input input-sm" aria-label="${escapeHtml(row.cn_name)}能量消耗" value="${row.energy_cost}" step="5" />
      </td>
      <td class="num-col">
        <input type="number" id="sk-hit-${idx}" class="num-input input-sm" aria-label="${escapeHtml(row.cn_name)}命中段数" value="${row.hit_count}" min="1" step="1" />
      </td>
      <td>
        <label class="switch-label">
          <input type="checkbox" id="sk-lck-${idx}" class="switch-input" ${row.locked ? "checked" : ""} />
          <span class="switch-track" aria-hidden="true"></span>
          <span class="sr-only">锁定${escapeHtml(row.cn_name)}</span>
        </label>
      </td>
      <td>
        <button type="button" class="btn btn-sm btn-primary" onclick="saveSkillRow(${idx})">保存生效</button>
      </td>
    </tr>
  `).join("");
}

async function saveSkillRow(idx) {
  const row = gSkillRows[idx];
  if (!row) return;

  const motion_pct = parseFloat(document.getElementById(`sk-mot-${idx}`).value) || 0;
  const stagger_pct = parseFloat(document.getElementById(`sk-stg-${idx}`).value) || 0;
  const anomaly_pct = parseFloat(document.getElementById(`sk-ano-${idx}`).value) || 0;
  const cooldown_ms = Math.max(0, parseInt(document.getElementById(`sk-cd-${idx}`).value, 10) || 0);
  const energy_cost = Math.max(0, parseFloat(document.getElementById(`sk-cost-${idx}`).value) || 0);
  const hit_count = Math.max(1, parseInt(document.getElementById(`sk-hit-${idx}`).value, 10) || 1);
  const locked = document.getElementById(`sk-lck-${idx}`).checked;

  Object.assign(row, { motion_pct, stagger_pct, anomaly_pct, cooldown_ms, energy_cost, hit_count, locked });

  const res = await apiPost("/api/v1/tables/skill_set", {
    ...row,
    row_index: idx,
    skill_id: row.skill_id ?? row.id ?? row.key,
    key: row.key,
    motion_pct,
    motion_rate: motion_pct,
    stagger_pct,
    stagger_rate: stagger_pct,
    anomaly_pct,
    anomaly_rate: anomaly_pct,
    cooldown_ms,
    cd_ms: cooldown_ms,
    energy_cost,
    cost: energy_cost,
    hit_count,
    hits: hit_count,
    locked,
  });

  renderSkillsTable();
  updateOverviewKpis();
  toast(res.ok ? `已保存技能参数: ${row.cn_name} (倍率 ${motion_pct}%)` : `已本地更新技能: ${row.cn_name}`);
}

async function resetSkillTables() {
  const res = await apiPost("/api/v1/tables/reset", { target: "skills" });
  gSkillRows = DEFAULT_SKILL_ROWS.map((s) => ({ ...s }));
  await loadTables(false);
  toast(res.ok ? "已还原全部八大技能默认参数" : "已重置本地技能参数表");
}

// ============================================================================
// A/B Plan Capture, Real-Time Switch & Side-by-Side Comparison (/api/v1/ab/*)
// ============================================================================
function snapshotCurrentLocalState() {
  const attrs = {};
  gLiveAttrs.forEach((a) => {
    attrs[a.id] = a.current;
  });
  return {
    attrs,
    mechanics: { ...gMechanics },
    gtd: parseFloat(document.getElementById("inp-gtd")?.value) || 1.0,
    ctd: parseFloat(document.getElementById("inp-ctd")?.value) || 1.0,
    drops: gDropRates.map((d) => ({ key: d.key, cn_name: d.cn_name, value: d.value, unit: d.unit })),
  };
}

function setAbActiveIndicator(slot) {
  gActiveAbSlot = slot;
  const sideEl = document.getElementById("side-ab-slot");
  const barEl = document.getElementById("ab-status-text");
  if (sideEl) sideEl.textContent = slot ? `方案 ${slot}` : "自由调参";
  if (barEl) barEl.textContent = slot ? `当前实时生效: 方案 ${slot}` : "A/B 实验槽：可随时捕获对比";
  const btnA = document.getElementById("btn-act-a");
  const btnB = document.getElementById("btn-act-b");
  if (btnA) btnA.classList.toggle("active", slot === "A");
  if (btnB) btnB.classList.toggle("active", slot === "B");
}

async function captureAbSlot(slot) {
  gLocalAbSnapshots[slot] = snapshotCurrentLocalState();
  const res = await apiPost("/api/v1/ab/capture", {
    slot,
    entity_id: gCurrentEntityId,
  });
  toast(res.ok ? `已将当前全量数值捕获为 [方案 ${slot}]` : `已在工作台记录 [方案 ${slot}] 基线快照`);
  if (gCurrentWorkspace === "compare") {
    await refreshAbCompare(false);
  }
}

async function activateAbSlot(slot) {
  const res = await apiPost("/api/v1/ab/activate", {
    slot,
    entity_id: gCurrentEntityId,
  });
  setAbActiveIndicator(slot);
  if (typeof window.onV35AbSwitch === "function") window.onV35AbSwitch(slot);
  if (res.ok) {
    toast(`已实时切换客户端生效数值至 [方案 ${slot}]`);
    await refreshAll(false);
  } else {
    toast(`已切换生效标记至 [方案 ${slot}]`);
  }
}

function jumpToAbReport() {
  switchWorkspace("compare");
}

async function resetAllPlatformDefaults() {
  await apiPost("/api/v1/attributes/reset", { entity_id: gCurrentEntityId, reset_all: true });
  await apiPost("/api/v1/tables/reset", { target: "all" });
  await resetPhysicsDefaults();
  await resetSpeedOnly();
  setAbActiveIndicator(null);
  await refreshAll(false);
  toast("已一键还原全部属性、流速、机制与掉落表至初始默认值");
}

function buildHeroAbCardHtml(title, valAStr, valBStr, rawA, rawB, lowerIsBetter = false, extraMeta = "") {
  const safeA = Math.max(0.0001, Number(rawA || 0));
  const safeB = Math.max(0.0001, Number(rawB || 0));
  const maxVal = Math.max(safeA, safeB);
  const widthA = Math.min(100, (safeA / maxVal) * 100).toFixed(1);
  const widthB = Math.min(100, (safeB / maxVal) * 100).toFixed(1);

  const pctDiff = ((Number(rawB || 0) - Number(rawA || 0)) / safeA) * 100;
  let pillCls = "delta-pill";
  if (Math.abs(pctDiff) >= 0.05) {
    const isGood = lowerIsBetter ? pctDiff < 0 : pctDiff > 0;
    pillCls = isGood ? "delta-pill pos" : "delta-pill neg";
  }
  const diffStr = `${pctDiff >= 0 ? "+" : ""}${pctDiff.toFixed(1)}%`;

  return `
    <div class="ab-card">
      <div class="ab-card-top">
        <span class="ab-card-title">${escapeHtml(title)}</span>
        <span class="${pillCls}">${escapeHtml(diffStr)}</span>
      </div>
      <div class="ab-values-line">
        <span class="ab-val-a">A: ${escapeHtml(valAStr)}</span>
        <span class="ctrl-enum">-&gt;</span>
        <span class="ab-val-b">B: ${escapeHtml(valBStr)}</span>
      </div>
      <div class="ab-bars">
        <div class="ab-bar-line">
          <span>A</span>
          <div class="ab-bar-track"><div class="ab-bar-fill-a" style="width:${widthA}%;"></div></div>
        </div>
        <div class="ab-bar-line">
          <span>B</span>
          <div class="ab-bar-track"><div class="ab-bar-fill-b" style="width:${widthB}%;"></div></div>
        </div>
      </div>
      ${extraMeta ? `<div class="ctrl-sub">${escapeHtml(extraMeta)}</div>` : ""}
    </div>
  `;
}

async function refreshAbCompare(showMsg = false) {
  const bossSelectEl = document.getElementById("ab-boss-select") || document.getElementById("ab-target-select");
  const bossId = bossSelectEl?.value || "boss_ashley_lv90";
  const boss = BOSS_TARGETS[bossId] || BOSS_TARGETS.boss_ashley_lv90 || BOSS_TARGETS.dummy_lv90;

  const res = await apiPost("/api/v1/ab/compare", {
    target_preset: bossId,
    target_id: bossId,
    boss_id: bossId,
    target: bossId,
    slot_a: "A",
    slot_b: "B",
    entity_id: gCurrentEntityId,
  });

  const curSnap = snapshotCurrentLocalState();
  const snapA = gLocalAbSnapshots.A || curSnap;
  const snapB = gLocalAbSnapshots.B || curSnap;
  const localA = computeSnapshotCombatMetrics(snapA.attrs, snapA.mechanics, snapA.gtd, snapA.ctd, boss);
  const localB = computeSnapshotCombatMetrics(snapB.attrs, snapB.mechanics, snapB.gtd, snapB.ctd, boss);

  const cmp = (res && res.ok) ? (res.plan_a ? res : (res.comparison || res.report || res)) : {};
  const srvAObj = cmp.plan_a || cmp.slot_a || cmp.A || cmp.a || {};
  const srvBObj = cmp.plan_b || cmp.slot_b || cmp.B || cmp.b || {};
  const srvA = srvAObj.metrics || srvAObj;
  const srvB = srvBObj.metrics || srvBObj;

  const hitA = Number(srvA.super_crit_expected_damage ?? srvA.expected_hit_damage ?? srvA.single_hit ?? localA.expectedHit);
  const hitB = Number(srvB.super_crit_expected_damage ?? srvB.expected_hit_damage ?? srvB.single_hit ?? localB.expectedHit);
  const dpsA = Number(srvA.real_time_dps ?? srvA.effective_dps ?? srvA.game_time_dps ?? srvA.dps ?? localA.dps);
  const dpsB = Number(srvB.real_time_dps ?? srvB.effective_dps ?? srvB.game_time_dps ?? srvB.dps ?? localB.dps);
  const ttkA = Number(srvA.real_time_ttk_seconds ?? srvA.ttk_seconds ?? srvA.ttk ?? localA.ttk);
  const ttkB = Number(srvB.real_time_ttk_seconds ?? srvB.ttk_seconds ?? srvB.ttk ?? localB.ttk);
  const ehpA = Number(srvA.effective_hp ?? srvA.ehp ?? localA.ehp);
  const ehpB = Number(srvB.effective_hp ?? srvB.ehp ?? localB.ehp);
  const frmA = Number(srvA.basic_attack_frames_60fps ?? srvA.attack_frames_60fps ?? srvA.frames_60fps ?? localA.attackFrames);
  const frmB = Number(srvB.basic_attack_frames_60fps ?? srvB.attack_frames_60fps ?? srvB.frames_60fps ?? localB.attackFrames);
  const cdSecA = srvA.actual_skill_cd_sec;
  const cdSecB = srvB.actual_skill_cd_sec;
  const cdMeta = (cdSecA !== undefined && cdSecB !== undefined)
    ? `战技实际冷却: A=${Number(cdSecA).toFixed(2)}s -> B=${Number(cdSecB).toFixed(2)}s`
    : `技能CD倍率: A=${Number(snapA.mechanics.skill_cooldown_scale ?? 1).toFixed(2)}x -> B=${Number(snapB.mechanics.skill_cooldown_scale ?? 1).toFixed(2)}x`;
  const kilA = Number(srvA.expected_kills_per_legendary ?? srvA.expected_kills_to_legendary ?? srvA.mean_kills_to_legendary ?? localA.expectedKills);
  const kilB = Number(srvB.expected_kills_per_legendary ?? srvB.expected_kills_to_legendary ?? srvB.mean_kills_to_legendary ?? localB.expectedKills);

  const heroBox = document.getElementById("ab-hero-cards");
  if (heroBox) {
    heroBox.innerHTML = [
      buildHeroAbCardHtml("单段期望伤害", Math.round(hitA).toLocaleString(), Math.round(hitB).toLocaleString(), hitA, hitB, false, `受击目标: ${cmp.target?.name || boss.name}`),
      buildHeroAbCardHtml("有效秒伤 DPS", Math.round(dpsA).toLocaleString(), Math.round(dpsB).toLocaleString(), dpsA, dpsB, false, "含攻速倍率、技能循环与全局流速"),
      buildHeroAbCardHtml("击杀 Boss 耗时 TTK", `${ttkA.toFixed(2)}s`, `${ttkB.toFixed(2)}s`, ttkA, ttkB, true, `目标总生命 ${(cmp.target?.hp || boss.hp).toLocaleString()}`),
      buildHeroAbCardHtml("角色有效生命 EHP", Math.round(ehpA).toLocaleString(), Math.round(ehpB).toLocaleString(), ehpA, ehpB, false, "生命上限 + 护盾 × 防御减伤折算"),
      buildHeroAbCardHtml("60FPS 攻击动作帧", `${Math.round(frmA)} 帧`, `${Math.round(frmB)} 帧`, frmA, frmB, true, cdMeta),
      buildHeroAbCardHtml("出金期望击杀次数", `${kilA.toFixed(1)} 次`, `${kilB.toFixed(1)} 次`, kilA, kilB, true, "计入全局爆率倍率与硬保底截断"),
    ].join("");
  }

  // Changed parameters table
  let diffs = Array.isArray(cmp.changed_parameters) ? cmp.changed_parameters : null;
  if (!diffs || diffs.length === 0) {
    diffs = [];
    Object.keys(snapB.attrs).forEach((idStr) => {
      const id = Number(idStr);
      const va = Number(snapA.attrs[id] ?? 0);
      const vb = Number(snapB.attrs[id] ?? 0);
      if (va !== vb) {
        const meta = gAttrMetaById[id] || { name: `Attr_${id}`, cn_name: `属性 #${id}`, value_kind: "flat" };
        const isPerm = meta.value_kind === "permyriad_rate";
        diffs.push({
          name: `#${id} ${meta.cn_name} (${meta.name})`,
          category: "309底层属性",
          value_a: formatReadableValue(va, isPerm, id),
          value_b: formatReadableValue(vb, isPerm, id),
          delta: isPerm
            ? `${((vb - va) / 100).toFixed(2)}%`
            : `${vb - va >= 0 ? "+" : ""}${rawToHumanInput(vb - va, false, id)}`,
        });
      }
    });
    if (snapA.gtd !== snapB.gtd) {
      diffs.push({
        name: "GlobalTimeDilation (全局游戏流速)",
        category: "时间膨胀",
        value_a: `${snapA.gtd.toFixed(2)}x`,
        value_b: `${snapB.gtd.toFixed(2)}x`,
        delta: `${snapB.gtd - snapA.gtd >= 0 ? "+" : ""}${(snapB.gtd - snapA.gtd).toFixed(2)}x`,
      });
    }
  }

  const badge = document.getElementById("ab-diff-count-badge");
  if (badge) badge.textContent = `${diffs.length} 项变更`;

  const tbody = document.getElementById("ab-diff-tbody");
  if (tbody) {
    if (diffs.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" class="ctrl-sub">
            当前基线 A 与方案 B 暂无参数差异。请先记录基线 A，调整任意属性/爆率/技能后再记录为方案 B 进行比对。
          </td>
        </tr>
      `;
    } else {
      tbody.innerHTML = diffs.map((d) => {
        const label = d.cn_name ? `${d.cn_name} (${d.name || d.key || ""})` : (d.name || d.key || "参数");
        const valA = d.a_formatted ?? d.formatted_a ?? d.value_a ?? d.a ?? "--";
        const valB = d.b_formatted ?? d.formatted_b ?? d.value_b ?? d.b ?? "--";
        const deltaText = d.delta_formatted ?? d.delta_str ?? d.delta_pct_str ?? (d.delta !== undefined ? String(d.delta) : "--");
        return `
          <tr>
            <td class="ctrl-name">${escapeHtml(label)}</td>
            <td><span class="tag">${escapeHtml(d.category || d.module || "数值项")}</span></td>
            <td class="num-col mono">${escapeHtml(valA)}</td>
            <td class="num-col mono">${escapeHtml(valB)}</td>
            <td class="num-col mono">${escapeHtml(deltaText)}</td>
          </tr>
        `;
      }).join("");
    }
  }

  if (showMsg) toast(`已刷新针对 [${boss.name}] 的 A/B 深度对比报告`);
}

// ============================================================================
// Multi-Zone Formula & Sensitivity Lab (/api/v1/formula/simulate)
// ============================================================================
function pullEntityToSimulator() {
  const isReal10k = isRealFixed10kSession();
  document.getElementById("f-atk").value = getAttrHuman(7, 2400);
  const rawMulti = getAttrRaw(274, isReal10k ? 0 : 10000) / 100.0;
  document.getElementById("f-multi").value = (isReal10k && rawMulti < 50 ? 100.0 + rawMulti : rawMulti).toFixed(1);
  document.getElementById("f-add").value = ((getAttrRaw(123, 0) + getAttrRaw(27, 0)) / 100.0).toFixed(1);
  document.getElementById("f-extra").value = (getAttrRaw(280, 0) / 100.0).toFixed(1);
  document.getElementById("f-final").value = (getAttrRaw(159, 0) / 100.0).toFixed(1);
  document.getElementById("f-flat").value = getAttrHuman(161, 0);
  document.getElementById("f-critrate").value = (getAttrRaw(101, 2500) / 100.0).toFixed(1);
  const rawCdmg = getAttrRaw(102, isReal10k ? 5000 : 15000) / 100.0;
  document.getElementById("f-critdmg").value = (isReal10k && rawCdmg < 100 ? 100.0 + rawCdmg : rawCdmg).toFixed(1);
  document.getElementById("f-ign").value = (getAttrRaw(105, 0) / 100.0).toFixed(1);
  document.getElementById("f-atkspd").value = (getAttrRaw(172, 10000) / 100.0).toFixed(1);
  document.getElementById("f-ctd").value = document.getElementById("inp-ctd").value;
  document.getElementById("f-gtd").value = document.getElementById("inp-gtd").value;
  runFormulaSimulation(false);
  toast("已从当前角色读取实时乘区参数至验算器");
}

async function runFormulaSimulation(applyToEntity = false) {
  const payload = {
    entity_id: gCurrentEntityId,
    apply_to_entity: applyToEntity,
    atk: parseFloat(document.getElementById("f-atk").value) || 0,
    skill_motion_pct: parseFloat(document.getElementById("f-motion").value) || 100,
    skill_multi_rate_pct: parseFloat(document.getElementById("f-multi").value) || 100,
    damage_add_rate_pct: parseFloat(document.getElementById("f-add").value) || 0,
    element_spec_pct: parseFloat(document.getElementById("f-spec").value) || 0,
    damage_extra_rate_pct: parseFloat(document.getElementById("f-extra").value) || 0,
    final_damage_rate_pct: parseFloat(document.getElementById("f-final").value) || 0,
    final_damage_flat: parseFloat(document.getElementById("f-flat").value) || 0,
    crit_chance_pct: parseFloat(document.getElementById("f-critrate").value) || 0,
    crit_damage_pct: parseFloat(document.getElementById("f-critdmg").value) || 150,
    ignore_def_pct: parseFloat(document.getElementById("f-ign").value) || 0,
    base_hits_per_sec: parseFloat(document.getElementById("f-aps").value) || 2.0,
    attack_speed_pct: parseFloat(document.getElementById("f-atkspd").value) || 100,
    custom_time_dilation: parseFloat(document.getElementById("f-ctd").value) || 1.0,
    global_time_dilation: parseFloat(document.getElementById("f-gtd").value) || 1.0,
    target_def: parseFloat(document.getElementById("f-tdef").value) || 1200,
    def_constant: parseFloat(document.getElementById("f-defk").value) || 1000,
    target_res_pct: parseFloat(document.getElementById("f-tres").value) || 0,
    target_dmg_sub_pct: parseFloat(document.getElementById("f-tsub").value) || 0,
    target_dmg_less_pct: parseFloat(document.getElementById("f-tless").value) || 0,
    stun_vuln_pct: parseFloat(document.getElementById("f-tstun").value) || 0,
  };

  const res = await apiPost("/api/v1/formula/simulate", payload);
  if (!res.ok || !res.simulation) return;
  const s = res.simulation;

  document.getElementById("sim-noncrit").textContent = Math.round(s.non_crit_damage).toLocaleString();
  document.getElementById("sim-crit").textContent = Math.round(s.crit_damage).toLocaleString();
  document.getElementById("sim-expected").textContent = Math.round(s.expected_hit_damage).toLocaleString();
  document.getElementById("sim-gamedps").textContent = Math.round(s.game_time_dps).toLocaleString();
  document.getElementById("sim-realdps").textContent = Math.round(s.real_time_dps).toLocaleString();

  const z = s.zones || {};
  const m = s.marginal_gain_per_10pct || {};
  document.getElementById("sim-breakdown-box").innerHTML = `
    <div class="log-row">[独立乘区拆解] ATK=${z.base_atk} · 动作×技能乘区=${z.skill_motion_factor}×${z.skill_multi_rate_factor} · 加算区=×${z.additive_bonus_factor} · Extra区=×${z.extra_independent_factor} · Final区=×${z.final_damage_factor}</div>
    <div class="log-row">[防御与抗性折算] 暴击期望系数=×${z.expected_crit_factor} · 穿防后有效DEF=${z.effective_target_def} (减免系数 ×${z.defense_mitigation_factor}) · 抗性×易伤=×${z.resistance_factor}×${z.stun_vulnerability_factor}</div>
    <div class="log-row">[每 +10% 词条边际总收益] 攻击力 +${m.atk_plus_10pct}% · 全伤加算区 +${m.add_zone_plus_10pct}% · Extra独立乘区 +${m.extra_zone_plus_10pct}% · 攻速DPS +${m.attack_speed_plus_10pct}%</div>
  `;

  if (applyToEntity) {
    toast("已将验算器全部乘区与流速参数写入当前游戏角色");
    await loadAttributes();
  }
}

async function pushSimulatorToPlanB() {
  await runFormulaSimulation(true);
  await captureAbSlot("B");
  await refreshAbCompare(true);
}

// ============================================================================
// 309 Attribute Matrix & Right Slide-Over 4D Aggregator Drawer
// ============================================================================
async function applyCategoryScale() {
  const category = document.getElementById("batch-cat-select").value;
  const scale_mode = document.getElementById("batch-mode-select").value;
  const factor = parseFloat(document.getElementById("batch-factor-input").value) || 1.0;
  const locked = document.getElementById("batch-lock-chk").checked;
  const res = await apiPost("/api/v1/attributes/category_scale", {
    entity_id: gCurrentEntityId,
    category,
    scale_mode,
    factor,
    locked,
  });
  if (res.ok) {
    toast(`已批量更新 [${category}] 分类共 ${res.applied_count ?? "全部"} 项属性`);
    await loadAttributes();
  }
}

function renderCategoryPills() {
  const box = document.getElementById("cat-pills-container");
  if (!box) return;
  box.innerHTML = Object.entries(CATEGORY_LABELS).map(([k, lbl]) => `
    <button type="button" class="chip ${gSelectedCategory === k ? "active" : ""}" onclick="selectAttrCategory('${k}')">${escapeHtml(lbl)}</button>
  `).join("");
}

function selectAttrCategory(cat) {
  gSelectedCategory = cat;
  renderCategoryPills();
  renderAttributeTable();
}

function formatOfficialBoundNum(val) {
  if (val === undefined || val === null || val === "") return "";
  const n = Number(val);
  if (Number.isNaN(n)) return String(val);
  if (Math.abs(n) >= 100000000) return `${(n / 100000000).toFixed(n % 100000000 === 0 ? 0 : 1)}亿`;
  if (Math.abs(n) >= 10000) return `${(n / 10000).toFixed(n % 10000 === 0 ? 0 : 1)}万`;
  return n.toLocaleString();
}

function renderAttributeTable() {
  if (!gSchema) return;
  const q = (document.getElementById("attr-search")?.value || "").trim().toLowerCase();
  const onlyMod = document.getElementById("chk-only-modified")?.checked;
  const liveMap = {};
  gLiveAttrs.forEach((a) => {
    liveMap[a.id] = a;
  });

  const formulaNames = ["先乘后加", "先加后乘", "纯累加"];
  const rows = [];

  for (const meta of gSchema.attributes || []) {
    if (meta.id === 0 || meta.id === 308) continue;
    const item = liveMap[meta.id] || {
      id: meta.id,
      permyriad: meta.value_kind === "permyriad_rate",
      current: 0,
      orig_current: 0,
      base: 0,
      def_add: 0,
      def_multi: 0,
      temp_add: 0,
      temp_multi: 0,
      formula: 1,
      locked: false,
    };

    const isMod = item.current !== item.orig_current;
    if (onlyMod && !isMod && !item.locked) continue;
    if (gSelectedCategory === "core" && !meta.is_core) continue;
    if (gSelectedCategory !== "all" && gSelectedCategory !== "core" && meta.category !== gSelectedCategory) continue;

    const hasTblEnum = meta.table_attr_enum !== undefined && meta.table_attr_enum !== null;
    const tblEnumTag = hasTblEnum ? `Table#${meta.table_attr_enum}` : "";

    if (q) {
      const hay = `${meta.id} ${meta.name} ${meta.cn_name} ${meta.official_zh_name || ""} ${tblEnumTag}`.toLowerCase();
      if (!hay.includes(q)) continue;
    }

    const humanVal = rawToHumanInput(item.current, item.permyriad, meta.id, item);
    const rowCls = item.locked ? "is-locked" : (isMod ? "is-modified" : "");

    const badges = [];
    if (hasTblEnum) {
      badges.push(`<span class="tag tag-accent mono">${escapeHtml(tblEnumTag)}</span>`);
    }
    if (meta.allow_character_only) {
      badges.push(`<span class="tag tag-success">角色专有</span>`);
    }
    if (meta.allow_monster_only) {
      badges.push(`<span class="tag tag-warning">怪物专有</span>`);
    }
    if (meta.fixed_point_rule === "permyriad_10000" || item.permyriad) {
      badges.push(`<span class="tag">万分比</span>`);
    } else if (meta.fixed_point_rule === "fixed_10000") {
      badges.push(`<span class="tag">FSPFixedValue×10000</span>`);
    } else if (meta.fixed_point_rule === "discrete_id") {
      badges.push(`<span class="tag">离散值</span>`);
    }

    const hasBounds = meta.official_min !== undefined && meta.official_max !== undefined;
    const boundShort = hasBounds
      ? `[${formatOfficialBoundNum(meta.official_min)}..${formatOfficialBoundNum(meta.official_max)}]`
      : "";
    const boundFullTitle = hasBounds
      ? `C_BattleAttributeTable 官方范围: [${meta.official_min} .. ${meta.official_max}]${meta.official_zh_name ? ` · ${meta.official_zh_name}` : ""}`
      : meta.name;

    rows.push(`
      <tr class="${rowCls}" title="${escapeHtml(boundFullTitle)}">
        <td class="mono">#${meta.id}</td>
        <td>
          <div class="ctrl-name">
            ${escapeHtml(meta.cn_name)}
            <span class="attr-badges-inline">${badges.join("")}</span>
          </div>
          <div class="ctrl-enum">${escapeHtml(meta.name)}${boundShort ? ` · 范围 ${escapeHtml(boundShort)}` : ""}</div>
        </td>
        <td><span class="tag">${escapeHtml(meta.category)}</span></td>
        <td class="num-col mono">${formatReadableValue(item.orig_current, item.permyriad, meta.id, item)}</td>
        <td class="num-col mono"><strong>${formatReadableValue(item.current, item.permyriad, meta.id, item)}</strong></td>
        <td>
          <div class="input-unit-group">
            <input
              type="number"
              id="m-hum-${meta.id}"
              class="num-input"
              aria-label="${escapeHtml(meta.cn_name)}可读数值"
              value="${humanVal}"
              step="${item.permyriad ? 10 : 50}"
              onkeydown="if(event.key==='Enter')applyMatrixHuman(${meta.id}, ${item.permyriad})"
            />
            <span class="unit-suffix">${item.permyriad ? "%" : "值"}</span>
          </div>
        </td>
        <td>
          <input
            type="number"
            id="m-raw-${meta.id}"
            class="num-input input-sm"
            aria-label="${escapeHtml(meta.cn_name)}定点原始值"
            value="${item.current}"
            onkeydown="if(event.key==='Enter')applyMatrixRaw(${meta.id})"
          />
        </td>
        <td>
          <button type="button" class="btn btn-sm" onclick="openAggDrawer(${meta.id})">
            ${formulaNames[item.formula] || "先加后乘"}
          </button>
        </td>
        <td>
          <label class="switch-label">
            <input
              type="checkbox"
              class="switch-input"
              ${item.locked ? "checked" : ""}
              onchange="quickToggleLock(${meta.id}, this.checked)"
            />
            <span class="switch-track" aria-hidden="true"></span>
            <span class="sr-only">锁定#${meta.id}</span>
          </label>
        </td>
        <td>
          <div class="workspace-actions">
            <button type="button" class="btn btn-sm btn-primary" onclick="applyMatrixHuman(${meta.id}, ${item.permyriad})">改值</button>
            <button type="button" class="btn btn-sm" onclick="applyMatrixRaw(${meta.id})">改Raw</button>
          </div>
        </td>
      </tr>
    `);
  }

  const tbody = document.getElementById("attr-table-body");
  if (tbody) tbody.innerHTML = rows.join("");
}

async function applyMatrixHuman(attrId, isPermyriad) {
  const inp = document.getElementById(`m-hum-${attrId}`);
  if (!inp) return;
  const rawVal = humanInputToRaw(inp.value, isPermyriad, attrId);
  const res = await apiPost("/api/v1/attributes/set", {
    entity_id: gCurrentEntityId,
    attr_id: attrId,
    op: "direct",
    value: rawVal,
    locked: 1,
  });
  if (res.ok) {
    toast(`#${attrId} ${gAttrMetaById[attrId]?.cn_name || ""} -> ${formatReadableValue(res.current, isPermyriad, attrId)}`);
    await loadAttributes();
  }
}

async function applyMatrixRaw(attrId) {
  const inp = document.getElementById(`m-raw-${attrId}`);
  if (!inp) return;
  const rawVal = parseInt(inp.value, 10) || 0;
  const res = await apiPost("/api/v1/attributes/set", {
    entity_id: gCurrentEntityId,
    attr_id: attrId,
    op: "direct",
    value: rawVal,
    locked: 1,
  });
  if (res.ok) {
    toast(`#${attrId} Raw -> ${res.current}`);
    await loadAttributes();
  }
}

// Right Slide-Over 4D Aggregator Drawer
function openAggDrawer(attrId) {
  gEditingAggAttrId = attrId;
  const meta = gAttrMetaById[attrId] || { name: `Attr_${attrId}`, cn_name: `属性 #${attrId}` };
  const item = gLiveAttrs.find((a) => a.id === attrId) || {};

  const has4DDeltas = Boolean(
    Number(item.def_add || 0) !== 0 ||
    Number(item.def_multi || 0) !== 0 ||
    Number(item.temp_add || 0) !== 0 ||
    Number(item.temp_multi || 0) !== 0
  );
  const rawBase = Number(item.base || 0) !== 0 ? Number(item.base) : Number(item.init ?? item.current ?? 0);
  const syncedBase = has4DDeltas ? rawBase : (item.current ?? rawBase);

  document.getElementById("agg-drawer-title").textContent = `#${attrId} ${meta.cn_name}`;
  document.getElementById("agg-drawer-sub").textContent = `${meta.name} · FSPAttributeModAggregatorInfo`;
  document.getElementById("agg-formula").value = String(item.formula ?? 1);
  document.getElementById("agg-base").value = syncedBase;
  document.getElementById("agg-def-add").value = item.def_add ?? 0;
  document.getElementById("agg-def-multi").value = item.def_multi ?? 0;
  document.getElementById("agg-temp-add").value = item.temp_add ?? 0;
  document.getElementById("agg-temp-multi").value = item.temp_multi ?? 0;
  document.getElementById("agg-lock").checked = Boolean(item.locked ?? true);

  updateAggDrawerPreview();

  const drawer = document.getElementById("agg-drawer");
  const backdrop = document.getElementById("agg-drawer-backdrop");
  drawer.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  backdrop.classList.add("open");
  document.getElementById("agg-base").focus();
}

function closeAggDrawer() {
  const drawer = document.getElementById("agg-drawer");
  const backdrop = document.getElementById("agg-drawer-backdrop");
  if (drawer) {
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  }
  if (backdrop) backdrop.classList.remove("open");
  gEditingAggAttrId = null;
}

function updateAggDrawerPreview() {
  if (gEditingAggAttrId === null) return;
  const formula = parseInt(document.getElementById("agg-formula").value, 10) || 0;
  const base = parseInt(document.getElementById("agg-base").value, 10) || 0;
  const defAdd = parseInt(document.getElementById("agg-def-add").value, 10) || 0;
  const defMulti = parseInt(document.getElementById("agg-def-multi").value, 10) || 0;
  const tempAdd = parseInt(document.getElementById("agg-temp-add").value, 10) || 0;
  const tempMulti = parseInt(document.getElementById("agg-temp-multi").value, 10) || 0;

  const totalAdd = defAdd + tempAdd;
  const multiFactor = 1.0 + (defMulti + tempMulti) / 10000.0;
  let computed = base + totalAdd;
  if (formula === 0) computed = Math.round(base * multiFactor + totalAdd);
  else if (formula === 1) computed = Math.round((base + totalAdd) * multiFactor);

  const meta = gAttrMetaById[gEditingAggAttrId] || {};
  const item = gLiveAttrs.find((a) => a.id === gEditingAggAttrId);
  const isPerm = item ? Boolean(item.permyriad) : meta.value_kind === "permyriad_rate";

  document.getElementById("agg-preview-raw").textContent = String(computed);
  document.getElementById("agg-preview-human").textContent = formatReadableValue(computed, isPerm, gEditingAggAttrId, item);
}

async function submitAggDrawer() {
  if (gEditingAggAttrId === null) return;
  const res = await apiPost("/api/v1/attributes/set", {
    entity_id: gCurrentEntityId,
    attr_id: gEditingAggAttrId,
    op: "full",
    formula: parseInt(document.getElementById("agg-formula").value, 10),
    base: parseInt(document.getElementById("agg-base").value, 10) || 0,
    def_add: parseInt(document.getElementById("agg-def-add").value, 10) || 0,
    def_multi: parseInt(document.getElementById("agg-def-multi").value, 10) || 0,
    temp_add: parseInt(document.getElementById("agg-temp-add").value, 10) || 0,
    temp_multi: parseInt(document.getElementById("agg-temp-multi").value, 10) || 0,
    locked: document.getElementById("agg-lock").checked ? 1 : 0,
  });
  if (res.ok) {
    toast(`四维乘区已写入内存 · CurrentValue = ${res.current}`);
    closeAggDrawer();
    await loadAttributes();
  } else {
    toast(`写入失败: ${res.error || "未知错误"}`, "err");
  }
}

// ============================================================================
// Raw Memory Scanner (/api/v1/mem/*)
// ============================================================================
function parseTypedMemValue(valueType, rawInput) {
  return (valueType === "float" || valueType === "double")
    ? parseFloat(rawInput)
    : parseInt(rawInput, 10);
}

function renderMemCandidates(res) {
  const total = Number(res.total_candidates ?? res.candidate_count ?? res.count ?? (res.candidates || res.matches || []).length ?? 0);
  const vType = res.value_type || document.getElementById("mem-type")?.value || "int32";
  const list = (res.candidates || res.matches || res.items || []).slice(0, 64);

  const badge = document.getElementById("mem-candidate-badge");
  if (badge) badge.textContent = `候选总数: ${total.toLocaleString()}`;

  const tbody = document.getElementById("mem-table-body");
  if (!tbody) return;

  if (list.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" class="ctrl-sub">
          当前暂无命中候选地址。请确认已连接实机或 1:1 沙盒靶机后，输入目标数值执行「首次全量扫描」。
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = list.map((item, idx) => {
    const addr = typeof item === "string" ? item : (item.address || item.addr || "0x0");
    const curVal = typeof item === "object" ? (item.value ?? item.current_value ?? "--") : "--";
    const prevVal = typeof item === "object" ? (item.prev_value ?? item.initial_value ?? curVal) : "--";
    const rowType = (typeof item === "object" && item.value_type) ? item.value_type : vType;
    return `
      <tr>
        <td class="mono">${idx + 1}</td>
        <td class="mono"><strong>${escapeHtml(addr)}</strong></td>
        <td><span class="tag">${escapeHtml(rowType)}</span></td>
        <td class="num-col mono">${escapeHtml(curVal)}</td>
        <td class="num-col mono">${escapeHtml(prevVal)}</td>
        <td>
          <input
            type="number"
            id="mem-w-${idx}"
            class="num-input input-sm"
            step="any"
            aria-label="改写地址${escapeHtml(addr)}的新值"
            value="${curVal !== "--" ? escapeHtml(curVal) : ""}"
            onkeydown="if(event.key==='Enter')memWriteRow('${escapeHtml(addr)}', '${escapeHtml(rowType)}', 'mem-w-${idx}')"
          />
        </td>
        <td>
          <div class="workspace-actions">
            <button
              type="button"
              class="btn btn-sm btn-primary"
              onclick="memWriteRow('${escapeHtml(addr)}', '${escapeHtml(rowType)}', 'mem-w-${idx}')"
            >写入内存</button>
            <button
              type="button"
              class="btn btn-sm btn-subtle"
              onclick="bookmarkMemAddress('${escapeHtml(addr)}', '${escapeHtml(rowType)}', '${escapeHtml(String(curVal ?? ""))}')"
            >★ 收藏</button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

async function memScanFirst() {
  const value_type = document.getElementById("mem-type").value;
  const value = parseTypedMemValue(value_type, document.getElementById("mem-scan-val").value);
  if (Number.isNaN(value)) {
    toast("请输入有效的扫描目标数值", "err");
    return;
  }
  const res = await apiPost("/api/v1/mem/scan_first", { value_type, value });
  if (res.ok) {
    renderMemCandidates(res);
    toast(`首次扫描完成 · 命中 ${(res.total_candidates ?? res.count ?? 0).toLocaleString()} 个地址`);
  } else {
    toast(`扫描失败: ${res.error || "请先连接实机或沙盒进程"}`, "err");
  }
}

async function memScanNext() {
  const value_type = document.getElementById("mem-type").value;
  const value = parseTypedMemValue(value_type, document.getElementById("mem-scan-val").value);
  if (Number.isNaN(value)) {
    toast("请输入筛选新数值", "err");
    return;
  }
  const res = await apiPost("/api/v1/mem/scan_next", { value_type, value });
  if (res.ok) {
    renderMemCandidates(res);
    toast(`二次筛选完成 · 剩余 ${(res.total_candidates ?? res.count ?? 0).toLocaleString()} 个候选地址`);
  } else {
    toast(`筛选失败: ${res.error || "请先执行首次扫描"}`, "err");
  }
}

async function memLoadList(showMsg = false) {
  const res = await apiGet("/api/v1/mem/list");
  if (res && res.ok) {
    renderMemCandidates(res);
    if (showMsg) toast("已刷新内存候选地址最新数值");
  } else {
    renderMemCandidates({ candidates: [], total_candidates: 0 });
  }
}

async function memWriteRow(address, value_type, inputId) {
  const raw = document.getElementById(inputId)?.value;
  const value = parseTypedMemValue(value_type, raw);
  if (Number.isNaN(value)) {
    toast("请输入有效写入数值", "err");
    return;
  }
  const res = await apiPost("/api/v1/mem/write", { address, value_type, value });
  if (res.ok) {
    toast(`内存写入成功: ${address} <- ${value}`);
    await memLoadList(false);
    await loadAttributes();
  } else {
    toast(`内存写入失败: ${res.error || "地址不可写或未连接进程"}`, "err");
  }
}

async function memWriteManual() {
  const address = (document.getElementById("mem-manual-addr")?.value || "").trim();
  const value_type = document.getElementById("mem-type").value;
  const value = parseTypedMemValue(value_type, document.getElementById("mem-manual-val")?.value);
  if (!address.startsWith("0x") && !address.startsWith("0X")) {
    toast("请输入以 0x 开头的十六进制内存地址", "err");
    return;
  }
  if (Number.isNaN(value)) {
    toast("请输入有效的新数值", "err");
    return;
  }
  const res = await apiPost("/api/v1/mem/write", { address, value_type, value });
  if (res.ok) {
    toast(`已向地址 ${address} 写入 ${value}`);
    await memLoadList(false);
  } else {
    toast(`写入失败: ${res.error || "进程未连接"}`, "err");
  }
}

// ============================================================================
// Presets, Process Operations, GM Console, CVars, Snapshots & Audit
// ============================================================================
function togglePresetSaveForm(forceState) {
  const bar = document.getElementById("preset-save-bar");
  if (!bar) return;
  const nextHidden = typeof forceState === "boolean" ? !forceState : !bar.hidden;
  bar.hidden = nextHidden;
  if (!nextHidden) {
    document.getElementById("new-preset-name")?.focus();
  }
}

async function loadPresets() {
  const res = await apiGet("/api/v1/presets");
  if (!res.ok) return;
  gPresets = res.presets || [];
  const box = document.getElementById("quick-presets-list");
  if (!box) return;

  if (gPresets.length === 0) {
    box.innerHTML = `<div class="control-row"><span class="ctrl-sub">暂无测试预设，点击右上角可将当前状态保存为团队共享预设。</span></div>`;
    return;
  }

  box.innerHTML = gPresets.map((p) => {
    const itemCnt = (p.payload?.items || []).length;
    const speedCnt = Object.keys(p.payload?.speed || {}).length;
    const countBadge = itemCnt > 0 ? `${itemCnt}项属性` : (speedCnt > 0 ? "时间流速方案" : "预设");
    return `
    <div class="preset-row">
      <div class="preset-info">
        <div class="preset-name">
          ${escapeHtml(p.name)}
          <span class="tag">${p.is_builtin ? "内置方案" : "团队自定义"} · ${countBadge}</span>
        </div>
        <div class="preset-desc">${escapeHtml(p.description || "一键下发预设属性与流速参数")}</div>
      </div>
      <div class="workspace-actions">
        ${!p.is_builtin ? `<button type="button" class="btn btn-sm btn-danger" onclick="deletePreset(${p.id})">删除</button>` : ""}
        <button type="button" class="btn btn-sm btn-primary" onclick="applyPreset(${p.id})">一键应用</button>
      </div>
    </div>
  `;
  }).join("");
}

async function applyPreset(presetId) {
  const res = await apiPost("/api/v1/presets/apply", {
    preset_id: presetId,
    entity_id: gCurrentEntityId,
  });
  if (res.ok) {
    toast(`已应用测试预设: ${res.preset}`);
    await refreshAll(false);
  } else {
    toast(`应用预设失败: ${res.error}`, "err");
  }
}

async function saveCurrentAsPreset() {
  const nameEl = document.getElementById("new-preset-name");
  const descEl = document.getElementById("new-preset-desc");
  const name = (nameEl?.value || "").trim();
  if (!name) {
    toast("请填写新测试预设名称", "err");
    nameEl?.focus();
    return;
  }
  const description = (descEl?.value || "").trim() || "由当前角色修改项自动捕获生成";
  const res = await apiPost("/api/v1/presets", {
    name,
    category: "custom",
    description,
    capture_current: true,
    entity_id: gCurrentEntityId,
  });
  if (res.ok) {
    toast(`已保存新预设: ${name}`);
    if (nameEl) nameEl.value = "";
    if (descEl) descEl.value = "";
    togglePresetSaveForm(false);
    await loadPresets();
  }
}

async function deletePreset(id) {
  await fetch(`/api/v1/presets?id=${id}`, { method: "DELETE" });
  toast("已删除自定义测试预设");
  await loadPresets();
}

function exportPresetsJson() {
  const blob = new Blob([JSON.stringify(gPresets, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `silver_palace_presets_${Date.now()}.json`;
  a.click();
}

// Process & Sandbox Operations
async function attachRealGame() {
  const selVal = document.getElementById("process-select")?.value || "auto";
  const target = selVal === "auto" ? "SilverPalaceClient-Win64-Shipping.exe" : selVal;
  const res = await apiPost("/api/v1/process/attach", { target, auto_sync_staged: true });
  if (res.ok && res.bridge_online) {
    const modeLabel = res.bridge_type === "external_direct_memory" ? "外部60Hz直连引擎" : "进程内DLL桥";
    toast(`已成功挂载至 ${res.target_name || "游戏主客户端"} (PID=${res.pid} · ${modeLabel})`);
    await refreshAll(false);
  } else {
    toast(
      res.message || `连接失败 (${res.error || "offline"})：请确认已从启动器进入游戏客户端`,
      res.launcher_running ? "warn" : "err"
    );
  }
}

async function toggleAutoWatch() {
  const nextState = !(gLastTelemetry && gLastTelemetry.auto_watch_enabled);
  const res = await apiPost("/api/v1/process/auto_watch", { enabled: nextState });
  if (res.ok) {
    toast(
      res.auto_watch_enabled
        ? "已开启自动侦测挂载：启动游戏后 1.5 秒内将自动挂载至主客户端"
        : "已暂停后台自动侦测挂载"
    );
    await pollTelemetry();
  }
}

async function wakeOfficialLauncher() {
  const res = await apiPost("/api/v1/process/launch_launcher", { enable_auto_watch: true });
  if (res.ok) {
    toast(res.message || "已唤起官方启动器并开启自动侦测挂载");
    await pollTelemetry();
  } else {
    toast(`唤起官方启动器失败: ${res.error}`, "err");
  }
}

async function launchRealGame() {
  toast("正在拉起游戏客户端并等待 UE5 主进程初始化...", "warn");
  const res = await apiPost("/api/v1/process/launch_game", { windowed: true, auto_inject: true });
  if (res.ok) {
    if (res.bridge_online && res.inject_result && res.inject_result.pid) {
      toast(`已拉起并自动挂载至游戏主进程 PID=${res.inject_result.pid} (外部60Hz内存直连)`);
    } else {
      toast(res.launch_hint || `已启动客户端引导进程 (PID=${res.launched_pid})，后台自动侦测将在主进程就绪后自动连接`, "warn");
    }
    await refreshAll(false);
  } else {
    toast(`启动客户端失败: ${res.error}`, "err");
  }
}

async function launchMockSandbox() {
  const res = await apiPost("/api/v1/process/launch_mock", { pure_heap_scan: false });
  if (res.ok) {
    toast(`1:1 内存演练沙盒靶机已启动并连接 (PID=${res.pid})`);
    await refreshAll(false);
  } else {
    toast(`启动演练靶机失败: ${res.error}`, "err");
  }
}

async function stopMockSandbox() {
  await apiPost("/api/v1/process/stop_mock", {});
  toast("已停止 1:1 演练沙盒靶机");
  await refreshAll(false);
}

async function rescanMemory() {
  const res = await apiPost("/api/v1/process/rescan", {});
  if (res.ok) {
    const wTag = res.world_settings_found ? "世界时钟已定位" : "待进入世界场景";
    toast(`场景内存重扫完成 · 实体×${res.entity_count} (战斗组件×${res.battle_entity_count || 0} · ${wTag})`);
    await refreshAll(false);
  } else {
    toast("当前未连接运行中的游戏或沙盒进程，无法扫描内存", "err");
  }
}

async function syncStagedToLive() {
  const res = await apiPost("/api/v1/process/sync_staged", { entity_id: gCurrentEntityId });
  if (res.ok) {
    toast(`已将离线编排的 ${res.synced_attributes} 项改动同步至运行中进程`);
    await refreshAll(false);
  } else {
    toast("尚未连接运行中的游戏或沙盒进程", "err");
  }
}

async function resetCurrentEntity(resetAll) {
  const res = await apiPost("/api/v1/attributes/reset", {
    entity_id: gCurrentEntityId,
    reset_all: resetAll,
  });
  if (res.ok) {
    toast(resetAll ? "已全量复位所有角色属性与全局流速" : "已还原当前角色全部属性与锁定状态");
    await refreshAll(false);
  }
}

// GM & 456 CVars
async function sendGmCommand() {
  const inp = document.getElementById("gm-cmd-input");
  const cmd = (inp?.value || "").trim();
  if (!cmd) return;
  const res = await apiPost("/api/v1/gm/exec", { command: cmd });
  if (res.ok) {
    toast(`GM 指令已执行: ${cmd}`);
    if (inp) inp.value = "";
    await Promise.all([loadGmHistory(), loadAttributes(), loadRuntimeSystems(false)]);
  } else {
    toast(`GM 指令发送失败: ${res.error || cmd}`, "err");
  }
}

async function quickGm(cmd) {
  const cleanCmd = String(cmd || "").trim();
  if (!cleanCmd) return;
  const inp = document.getElementById("gm-cmd-input");
  if (inp) {
    inp.value = cleanCmd;
    await sendGmCommand();
  } else {
    const res = await apiPost("/api/v1/gm/exec", { command: cleanCmd });
    if (res.ok) {
      toast(`GM 指令已执行: ${cleanCmd}`);
      await Promise.all([loadGmHistory(), loadAttributes(), loadRuntimeSystems(false)]);
    }
  }
}

async function sendQuickGm(cmd) {
  return quickGm(cmd);
}

async function loadGmHistory() {
  const res = await apiGet("/api/v1/gm/history");
  if (!res.ok) return;
  const box = document.getElementById("gm-history-box");
  if (!box) return;
  const logs = res.logs || [];
  box.innerHTML = logs.length > 0
    ? logs.map((l) => {
        const ts = new Date(l.created_at * 1000).toLocaleTimeString();
        return `<div class="log-row">[${escapeHtml(ts)}] [${escapeHtml(l.source)}] <strong>${escapeHtml(l.command)}</strong> -&gt; ${escapeHtml(l.status)}</div>`;
      }).join("")
    : `<div class="log-row">暂无 GM 指令执行记录</div>`;
}

function renderCvarTable() {
  if (!gSchema) return;
  const q = (document.getElementById("cvar-search")?.value || "").trim().toLowerCase();
  const onlyVerified = Boolean(document.getElementById("chk-cvar-verified")?.checked);
  const list = (gSchema.cvars || []).filter(
    (c) => (!onlyVerified || c.verified_shipping === true) && (!q || c.name.toLowerCase().includes(q))
  );
  const tbody = document.getElementById("cvar-table-body");
  if (!tbody) return;
  if (list.length === 0) {
    tbody.innerHTML = `<tr><td colspan="4" class="ctrl-sub">无匹配的控制台变量</td></tr>`;
    return;
  }
  tbody.innerHTML = list.map((c, idx) => `
    <tr>
      <td class="mono cvar-name-cell">
        ${escapeHtml(c.name)}
        ${c.verified_shipping ? `<span class="tag tag-success" style="margin-left:var(--space-2);">实机认证</span>` : ""}
      </td>
      <td><span class="tag">${escapeHtml(c.category)}</span></td>
      <td>
        <input type="text" id="cv-val-${idx}" class="num-input input-sm" aria-label="${escapeHtml(c.name)}设定值" value="1" />
      </td>
      <td>
        <button type="button" class="btn btn-sm btn-primary" onclick="applyCvar('${escapeHtml(c.name)}', 'cv-val-${idx}')">下发</button>
      </td>
    </tr>
  `).join("");
}

async function applyCvar(name, inputId) {
  const val = document.getElementById(inputId)?.value ?? "1";
  const res = await apiPost("/api/v1/cvar/set", { name, value: val });
  if (res.ok) toast(`CVar 已下发: ${name} = ${val}`);
}

async function mountDataServerIni() {
  const res = await apiPost("/api/v1/dataserver/mount_ini", {});
  if (res.ok) {
    toast(`已挂载 DataServerUrl -> ${res.configured_url}`);
    pollTelemetry();
  }
}

async function unmountDataServerIni() {
  const res = await apiPost("/api/v1/dataserver/unmount_ini", {});
  if (res.ok) {
    toast("已卸载 DataServerUrl 并还原纯净 Game.ini");
    pollTelemetry();
  }
}

async function saveCustomGameRoot() {
  const inp = document.getElementById("game-root-input");
  const raw = (inp?.value || "").trim();
  if (!raw) {
    toast("请输入游戏客户端所在目录路径，或点击「重新自动扫描目录」", "warn");
    return;
  }
  const res = await apiPost("/api/v1/config/game_root", { game_root: raw });
  if (res.ok) {
    if (inp) inp.value = res.game_root || raw;
    toast(
      res.game_binary_exists
        ? `游戏目录已更新并校验通过: ${res.game_root}`
        : `路径已保存 (${res.game_root})，暂未在该目录下找到客户端可执行文件`,
      res.game_binary_exists ? "ok" : "warn"
    );
    await pollTelemetry();
  }
}

async function autoDetectGameRoot() {
  const res = await apiPost("/api/v1/config/game_root", { auto_detect: true });
  if (res.ok) {
    const inp = document.getElementById("game-root-input");
    if (inp && res.game_root) inp.value = res.game_root;
    toast(
      res.game_binary_exists
        ? `已自动侦测到客户端目录: ${res.game_root}`
        : "尚未在默认盘符找到客户端，启动游戏后工作台将自动捕获路径",
      res.game_binary_exists ? "ok" : "warn"
    );
    await pollTelemetry();
  }
}

// Snapshots & Audit
async function takeNewSnapshot() {
  const inp = document.getElementById("snap-name-input");
  const name = (inp?.value || "").trim() || `测试快照_${new Date().toLocaleTimeString()}`;
  const res = await apiPost("/api/v1/snapshots", { entity_id: gCurrentEntityId, name });
  if (res.ok) {
    if (inp) inp.value = "";
    toast(`已保存 309 项数值快照: ${name}`);
    await loadSnapshots();
  }
}

async function loadSnapshots() {
  const res = await apiGet("/api/v1/snapshots");
  if (!res.ok) return;
  const box = document.getElementById("snapshot-list-box");
  if (!box) return;
  const list = res.snapshots || [];
  if (list.length === 0) {
    box.innerHTML = `<div class="control-row"><span class="ctrl-sub">暂无历史快照，输入名称点击「拍摄当前快照」即可保存基线。</span></div>`;
    return;
  }
  box.innerHTML = list.map((s) => `
    <div class="preset-row">
      <div class="preset-info">
        <div class="preset-name">#${s.id} ${escapeHtml(s.name)}</div>
        <div class="preset-desc">${escapeHtml(s.entity_name)} · ${escapeHtml(new Date(s.created_at * 1000).toLocaleString())}</div>
      </div>
      <div class="workspace-actions">
        <button type="button" class="btn btn-sm btn-subtle" onclick="diffSnapshot(${s.id})">对比 Δ</button>
        <button type="button" class="btn btn-sm btn-primary" onclick="restoreSnapshot(${s.id})">一键回滚</button>
        <button type="button" class="btn btn-sm btn-danger" onclick="deleteSnapshot(${s.id})">删除</button>
      </div>
    </div>
  `).join("");
}

async function diffSnapshot(snapId) {
  const res = await apiGet(`/api/v1/snapshots/diff?snapshot_id=${snapId}&entity_id=${gCurrentEntityId}`);
  if (!res.ok) return;
  const box = document.getElementById("snapshot-diff-box");
  if (!box) return;
  if (!res.diffs || res.diffs.length === 0) {
    box.innerHTML = `<div class="log-row">快照「${escapeHtml(res.snapshot_name)}」与当前角色全部 309 项数值一致 (0 差异)。</div>`;
    return;
  }
  box.innerHTML =
    `<div class="log-row"><strong>与快照「${escapeHtml(res.snapshot_name)}」共有 ${res.diff_count} 项差异:</strong></div>` +
    res.diffs.map((d) => `
      <div class="log-row">
        #${d.attr_id} <strong>${escapeHtml(d.cn_name || d.name)}</strong> (${escapeHtml(d.name)}):
        ${formatReadableValue(d.snapshot_value, d.permyriad, d.attr_id)} -&gt;
        <strong>${formatReadableValue(d.current_value, d.permyriad, d.attr_id)}</strong>
        (${d.delta >= 0 ? "+" : ""}${rawToHumanInput(d.delta, d.permyriad, d.attr_id)})
      </div>
    `).join("");
}

async function refreshAuditLogs() {
  const res = await apiGet("/api/v1/audit");
  if (!res.ok) return;
  const box = document.getElementById("audit-log-box");
  if (!box) return;
  const logs = res.logs || [];
  box.innerHTML = logs.length > 0
    ? logs.map((l) => {
        const ts = new Date(l.created_at * 1000).toLocaleTimeString();
        return `<div class="log-row">[${escapeHtml(ts)}] <strong>${escapeHtml(l.action)}</strong> -&gt; ${escapeHtml(l.target)}</div>`;
      }).join("")
    : `<div class="log-row">暂无数值修改审计流水</div>`;
}

// ============================================================================
// v3.0 Full Source-Driven Edition: Authentic GameDB, Shipping RVA Runtime
// Subsystems, Live DT_AttackInfo Patching, Character Build Simulator & GM Encyc
// ============================================================================
function getPrimaryCharacters() {
  const chars = (gGameDb && Array.isArray(gGameDb.characters)) ? gGameDb.characters : [];
  let prim = chars.filter((c) => c.is_primary_playable);
  if (prim.length === 0) {
    const seen = new Set();
    prim = chars.filter((c) => {
      if (seen.has(c.id)) return false;
      seen.add(c.id);
      return Number(c.id) >= 1000;
    });
  }
  const priorityOrder = { 1001: 1, 1501: 2, 1502: 3, 1503: 4, 1504: 5, 1505: 6, 1507: 7, 1509: 8 };
  return [...prim].sort((a, b) => {
    const pa = priorityOrder[a.id] || 100;
    const pb = priorityOrder[b.id] || 100;
    if (pa !== pb) return pa - pb;
    return Number(a.id) - Number(b.id);
  });
}

async function loadGameDb(showMsg = false) {
  const res = await apiGet("/api/v1/gamedb");
  if (!res || !res.ok || !res.gamedb) {
    if (showMsg) toast(`读取解包数据库失败: ${res?.error || "服务离线"}`, "err");
    return;
  }
  gGameDb = res.gamedb;
  const sc = gGameDb.summary_counts || {};
  const primChars = getPrimaryCharacters();
  const charCount = primChars.length || 21;
  const motiveCount = Number(sc.motives_count ?? (gGameDb.motives || []).length ?? 72);
  const equipCount = Number(sc.main_equipments_count ?? (gGameDb.main_equipments || []).length ?? 175);
  const monsterCount = Number(sc.monster_archetypes_count ?? (gGameDb.bosses_and_monsters || []).length ?? 123);
  const mapCount = Number(sc.world_maps_count ?? (gGameDb.maps || []).length ?? 186);

  const navBadge = document.getElementById("nav-badge-gamedb");
  if (navBadge) navBadge.textContent = `${charCount}+${equipCount}`;

  const setElText = (id, txt) => {
    const el = document.getElementById(id);
    if (el) el.textContent = txt;
  };
  const luaCnt = Number(sc.lua_scripts_decompiled || 7300);
  const pbCnt = Number(sc.protobuf_tables_decoded || 87497);
  const bgidCnt = Number(sc.bgid_battle_tags || 5719);

  setElText("gdb-kpi-lua", luaCnt.toLocaleString());
  setElText("gdb-kpi-lua-meta", `${luaCnt.toLocaleString()} 份解包 Lua 源码`);
  setElText("gdb-kpi-tables", pbCnt.toLocaleString());
  setElText("gdb-kpi-tables-meta", `${pbCnt.toLocaleString()} 张配表 / ${bgidCnt.toLocaleString()} BGID`);
  setElText("gdb-kpi-chars", `${charCount} / ${motiveCount}`);
  setElText("gdb-kpi-chars-meta", `${charCount} 名实机角色 / ${motiveCount} 把专武 · ${equipCount} 主装备`);
  setElText("gdb-kpi-world", `${monsterCount} / ${mapCount}`);
  setElText("gdb-kpi-world-meta", `${monsterCount} 类 Boss 怪物 / ${mapCount} 地图`);

  populateGameDbSelectors(primChars);
  updateCalcSuitBanner();
  await runCharacterCalc(false);
  renderGameDbExplorer();
  renderGmEncyclopedia();
  await loadLiveDataTables(false);

  if (showMsg) toast(`已加载解包实机数据库 (${charCount} 角色 / ${motiveCount} 专武 / ${monsterCount} Boss / ${mapCount} 地图)`);
}

function populateGameDbSelectors(primChars) {
  const charOpts = primChars
    .map((c) => {
      const stars = c.rarity ? `${c.rarity}★ ` : "";
      const role = c.role_zh ? ` · ${c.role_zh}` : "";
      return `<option value="${c.id}">${escapeHtml(`#${c.id} ${stars}${c.zh_name} ${c.en_name || ""}${role}`)}</option>`;
    })
    .join("");

  const calcCharSel = document.getElementById("calc-char-select");
  if (calcCharSel) {
    const prev = calcCharSel.value;
    calcCharSel.innerHTML = charOpts;
    if (prev && primChars.some((c) => String(c.id) === prev)) calcCharSel.value = prev;
  }

  const ldtCharSel = document.getElementById("ldt-char-select");
  if (ldtCharSel) {
    const prev = ldtCharSel.value;
    ldtCharSel.innerHTML = charOpts;
    if (prev && primChars.some((c) => String(c.id) === prev)) ldtCharSel.value = prev;
  }

  const motives = [...(gGameDb.motives || [])].sort((a, b) => (Number(b.rarity || 0) - Number(a.rarity || 0)) || (Number(b.base_atk || 0) - Number(a.base_atk || 0)));
  const motSel = document.getElementById("calc-motive-select");
  if (motSel) {
    const prev = motSel.value;
    motSel.innerHTML =
      `<option value="0">不装备专武 (0 白值加成)</option>` +
      motives
        .map((m) => {
          const subStr = (m.sub_attr_types || [])[0] || "";
          return `<option value="${m.id}">${escapeHtml(`${m.rarity || 5}★ ${m.zh_name} (${m.en_name || m.id}) · ATK ${m.base_atk} / HP ${m.base_maxhp}${subStr ? ` · ${subStr}` : ""}`)}</option>`;
        })
        .join("");
    if (prev && (prev === "0" || motives.some((m) => String(m.id) === prev))) {
      motSel.value = prev;
    } else if (motives.length > 0) {
      motSel.value = String(motives[0].id);
    }
  }

  const equips = [...(gGameDb.main_equipments || [])].sort((a, b) => (Number(b.rarity || 0) - Number(a.rarity || 0)) || (Number(b.level || 0) - Number(a.level || 0)));
  const eqSel = document.getElementById("calc-equip-select");
  if (eqSel) {
    const prev = eqSel.value;
    eqSel.innerHTML =
      `<option value="0">不装备主装备 (无主副词条)</option>` +
      equips
        .map((e) => `<option value="${e.id}">${escapeHtml(`${e.rarity || 5}★ Lv.${e.level || 70} ${e.zh_name} · ${e.main_attr1_type || "主词条"} +${((e.main_attr1_val || 0) / 100).toFixed(1)}%`)}</option>`)
        .join("");
    if (prev && (prev === "0" || equips.some((e) => String(e.id) === prev))) {
      eqSel.value = prev;
    } else if (equips.length > 0) {
      eqSel.value = String(equips[0].id);
    }
  }

  const suits = gGameDb.equipment_suits || [];
  const suitSel = document.getElementById("calc-suit-select");
  if (suitSel) {
    const prev = suitSel.value;
    suitSel.innerHTML =
      `<option value="0">无启示四件套效果</option>` +
      suits
        .map((s) => `<option value="${s.id}">${escapeHtml(`[#${s.id}] ${s.zh_name} (${s.en_name || "4件套"})`)}</option>`)
        .join("");
    if (prev && (prev === "0" || suits.some((s) => String(s.id) === prev))) {
      suitSel.value = prev;
    } else if (suits.length > 0) {
      suitSel.value = String(suits[0].id);
    }
  }
}

function updateCalcSuitBanner() {
  const banner = document.getElementById("calc-suit-desc");
  if (!banner) return;
  const suitId = parseInt(document.getElementById("calc-suit-select")?.value, 10) || 0;
  const suit = (gGameDb?.equipment_suits || []).find((s) => Number(s.id) === suitId);
  if (!suit) {
    banner.innerHTML = `<strong>启示四件套实机效果：</strong>当前未激活四件套，选择任意启示套装即可载入解包本地化 4 件套战斗加成说明。`;
    return;
  }
  banner.innerHTML = `<strong>[4件套 · ${escapeHtml(suit.zh_name)} ${escapeHtml(suit.en_name || "")}]</strong> ${escapeHtml(suit.effect_desc_zh || "四件套战斗增益激活")}`;
}

function onCalcSuitChange() {
  updateCalcSuitBanner();
  runCharacterCalc(false);
}

function computeLocalCharacterPanelFallback(req) {
  const chars = gGameDb?.characters || [];
  const ch = chars.find((c) => Number(c.id) === req.character_id) || chars[0] || {
    zh_name: "雾宁",
    lv80_base_maxhp: 7056,
    lv80_base_atk: 428,
    lv80_base_def: 347,
    base_crit_chance_perm: 500,
    base_crit_dmg_perm: 5000,
    permanent_liquid_max: 120,
  };
  const mot = (gGameDb?.motives || []).find((m) => Number(m.id) === req.motive_id);
  const eq = (gGameDb?.main_equipments || []).find((e) => Number(e.id) === req.main_equip_id);
  const lvScale = 0.22 + 0.78 * (req.char_level / 80.0);
  const motScale = 0.25 + 0.75 * (req.motive_level / 80.0);
  const refMult = 1.0 + (req.motive_refine - 1) * 0.08;

  const baseHp = (ch.lv80_base_maxhp || 7056) * lvScale + (mot ? (mot.base_maxhp || 0) * motScale : 0);
  const baseAtk = (ch.lv80_base_atk || 428) * lvScale + (mot ? (mot.base_atk || 0) * motScale : 0);
  const baseDef = (ch.lv80_base_def || 347) * lvScale;

  let atkMultiPct = mot && (mot.sub_attr_types || [])[0] === "ATK_Multi" ? ((mot.sub_attr_values || [])[0] || 0) / 100.0 * refMult : 0;
  let critChancePct = (ch.base_crit_chance_perm || 500) / 100.0;
  let critDmgPct = 100.0 + (ch.base_crit_dmg_perm || 5000) / 100.0;
  let dmgAddPct = req.suit_id > 0 ? 15.0 : 0.0;

  if (eq) {
    if (String(eq.main_attr1_type).includes("Damage_Add")) dmgAddPct += (eq.main_attr1_val || 0) / 100.0;
    if (String(eq.main_attr1_type).includes("ATK_Multi")) atkMultiPct += (eq.main_attr1_val || 0) / 100.0;
    if (String(eq.main_attr1_type).includes("CriticalChance")) critChancePct += (eq.main_attr1_val || 0) / 100.0;
    if (String(eq.main_attr1_type).includes("CriticalDamage")) critDmgPct += (eq.main_attr1_val || 0) / 100.0;
    (eq.sub_attrs || []).forEach((sa) => {
      if (sa.type === "ATK_Multi") atkMultiPct += (sa.value || 0) / 100.0;
      if (String(sa.type).includes("CriticalChance")) critChancePct += (sa.value || 0) / 100.0;
      if (String(sa.type).includes("CriticalDamage")) critDmgPct += (sa.value || 0) / 100.0;
    });
  }

  const silverRes = req.team_element_count >= 3;
  if (silverRes) {
    dmgAddPct += 18.0 + (req.team_element_count - 3) * 6.0;
  }

  return {
    character_name: `${ch.zh_name} (${ch.en_name || req.character_id})`,
    maxhp: Math.round(baseHp * (1.0 + (silverRes ? 0.12 : 0))),
    atk: Math.round(baseAtk * (1.0 + atkMultiPct / 100.0)),
    def: Math.round(baseDef),
    crit_chance_pct: Number(Math.min(100, critChancePct).toFixed(2)),
    crit_dmg_pct: Number(critDmgPct.toFixed(2)),
    dmg_add_pct: Number(dmgAddPct.toFixed(2)),
    permanent_liquid_max: Number(ch.permanent_liquid_max || 120),
    anomaly_rating: Number((req.abn_elem_master * (silverRes ? 1.25 : 1.0)).toFixed(1)),
    silver_resonance_active: silverRes,
    breakdown: {
      char_base_atk: Math.round((ch.lv80_base_atk || 428) * lvScale),
      motive_atk: Math.round(mot ? (mot.base_atk || 0) * motScale : 0),
      atk_multi_pct: Number(atkMultiPct.toFixed(2)),
    },
  };
}

async function runCharacterCalc(applyToEntity = false) {
  const teamElem = Math.min(4, Math.max(1, parseInt(document.getElementById("calc-team-elem")?.value, 10) || 3));
  const resBadge = document.getElementById("calc-resonance-badge");
  if (resBadge) {
    const active = teamElem >= 3;
    resBadge.className = active ? "tag tag-success" : "tag";
    resBadge.textContent = active ? `白银共鸣 · ${teamElem}异色` : "共鸣未激活 (<3)";
  }

  const payload = {
    character_id: parseInt(document.getElementById("calc-char-select")?.value, 10) || 1001,
    char_level: Math.min(80, Math.max(1, parseInt(document.getElementById("calc-char-lv")?.value, 10) || 80)),
    motive_id: parseInt(document.getElementById("calc-motive-select")?.value, 10) || 0,
    motive_level: Math.min(80, Math.max(1, parseInt(document.getElementById("calc-motive-lv")?.value, 10) || 80)),
    motive_refine: Math.min(5, Math.max(1, parseInt(document.getElementById("calc-motive-refine")?.value, 10) || 1)),
    main_equip_id: parseInt(document.getElementById("calc-equip-select")?.value, 10) || 0,
    suit_id: parseInt(document.getElementById("calc-suit-select")?.value, 10) || 0,
    include_suit_buff: Boolean(document.getElementById("chk-calc-suit-buff")?.checked ?? true),
    abn_elem_master: Math.min(600, Math.max(0, parseFloat(document.getElementById("calc-abn-master")?.value) || 0)),
    team_element_count: teamElem,
    apply_to_entity: Boolean(applyToEntity),
    entity_id: gCurrentEntityId,
  };

  const res = await apiPost("/api/v1/character_calc", payload);
  const p = (res && res.ok && res.panel) ? res.panel : computeLocalCharacterPanelFallback(payload);
  if (res && res.diagnostics && typeof renderSubstatDiagnostics === "function") {
    renderSubstatDiagnostics(res.diagnostics, "calc-diag-box");
  }

  const setVal = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  };
  setVal("calc-out-maxhp", Math.round(Number(p.maxhp || 0)).toLocaleString());
  setVal("calc-out-atk", Math.round(Number(p.atk || 0)).toLocaleString());
  setVal("calc-out-def", Math.round(Number(p.def || 0)).toLocaleString());
  setVal("calc-out-crit", `${Number(p.crit_chance_pct || 0).toFixed(2)}%`);
  setVal("calc-out-cdmg", `${Number(p.crit_dmg_pct || 0).toFixed(2)}%`);
  setVal("calc-out-dmgadd", `+${Number(p.dmg_add_pct || 0).toFixed(2)}%`);
  setVal("calc-out-liquid", String(Math.round(Number(p.permanent_liquid_max || 120))));
  setVal("calc-out-anomaly", Number(p.anomaly_rating || 0).toFixed(1));

  if (resBadge && p.silver_resonance_active !== undefined) {
    resBadge.className = p.silver_resonance_active ? "tag tag-success" : "tag";
    resBadge.textContent = p.silver_resonance_active
      ? `白银共鸣 · ${teamElem}异色`
      : "共鸣未激活 (<3)";
  }

  const bdBox = document.getElementById("calc-out-breakdown");
  if (bdBox) {
    const bd = p.breakdown || {};
    const bdPairs = Object.entries(bd)
      .map(([k, v]) => `${k}=${typeof v === "number" ? Number(v.toFixed ? v.toFixed(2) : v) : JSON.stringify(v)}`)
      .join(" · ");
    bdBox.innerHTML = `
      <div class="log-row">[养成解算角色] <strong>${escapeHtml(p.character_name || `#${payload.character_id}`)}</strong> · Lv.${payload.char_level} · 专武 Lv.${payload.motive_level} R${payload.motive_refine} · ${p.silver_resonance_active ? "白银共鸣生效中" : "常规元素编队"}</div>
      ${bdPairs ? `<div class="log-row">[底层白值与词条拆解] ${escapeHtml(bdPairs)}</div>` : ""}
    `;
  }

  if (applyToEntity) {
    if (res && res.ok) {
      toast(`已将 [${p.character_name || payload.character_id}] 全套养成面板一键写入当前实机角色并开启 60Hz 锁定`);
      await loadAttributes();
    } else {
      toast(`写入失败: ${res?.error || "后端接口暂未响应"}`, "err");
    }
  }
}

async function applyCharacterBuildToEntity() {
  await runCharacterCalc(true);
}

function switchGameDbTab(tabId) {
  gCurrentGameDbTab = tabId;
  document.querySelectorAll("#gamedb-tab-group .seg-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.dbTab === tabId);
  });
  renderGameDbExplorer();
}

function renderGameDbExplorer() {
  const thead = document.getElementById("gamedb-thead");
  const tbody = document.getElementById("gamedb-tbody");
  const badge = document.getElementById("gamedb-count-badge");
  if (!thead || !tbody) return;

  if (!gGameDb) {
    thead.innerHTML = `<tr><th>状态</th></tr>`;
    tbody.innerHTML = `<tr><td class="ctrl-sub">正在同步解包实机数据库...</td></tr>`;
    return;
  }

  const q = (document.getElementById("gamedb-search")?.value || "").trim().toLowerCase();

  if (gCurrentGameDbTab === "bosses") {
    const list = (gGameDb.bosses_and_monsters || []).filter((b) => {
      if (!q) return true;
      return `${b.archetype_id} ${b.zh_name} ${b.en_name || ""} ${b.tier || ""} ${b.attack_dt || ""}`.toLowerCase().includes(q);
    });
    if (badge) badge.textContent = `Boss与精英 ${list.length} / ${(gGameDb.bosses_and_monsters || []).length}`;
    thead.innerHTML = `
      <tr>
        <th>Archetype ID</th>
        <th>怪物/Boss 名称</th>
        <th>分类等阶</th>
        <th>护甲 / 失衡恢复 / 重量</th>
        <th>实机攻击表 (DT_AttackInfo)</th>
        <th>操作</th>
      </tr>
    `;
    tbody.innerHTML = list.length === 0
      ? `<tr><td colspan="6" class="ctrl-sub">未匹配到 Boss 或精英档案</td></tr>`
      : list.map((b) => `
        <tr>
          <td class="mono"><strong>#${b.archetype_id}</strong></td>
          <td>
            <div class="ctrl-name">${escapeHtml(b.zh_name || `Archetype_${b.archetype_id}`)}</div>
            <div class="ctrl-enum">${escapeHtml(b.en_name || "")}</div>
          </td>
          <td>
            <span class="tag ${b.is_boss ? "tag-danger" : "tag-accent"}">${escapeHtml(b.tier || (b.is_boss ? "Boss" : "Elite"))}</span>
          </td>
          <td class="mono">Armor#${b.armor_id ?? "--"} · ${(b.stun_time_ms || 5000)}ms · 重${b.heaviness ?? 100}</td>
          <td class="mono">${b.attack_dt ? `${escapeHtml(b.attack_dt)} (${b.attack_row_count || 0}行)` : "--"}</td>
          <td>
            <div class="workspace-actions">
              <button type="button" class="btn btn-sm btn-subtle" onclick="setBossAsAbTarget(${b.archetype_id})">设为 A/B 测算靶标</button>
              <button type="button" class="btn btn-sm btn-primary" onclick="spawnBossViaGm(${b.archetype_id})">发送刷怪指令</button>
            </div>
          </td>
        </tr>
      `).join("");
  } else if (gCurrentGameDbTab === "equips") {
    const combined = [
      ...(gGameDb.motives || []).map((m) => ({
        kind: "motive",
        kindLabel: "专武 Motive",
        id: m.id,
        rarity: m.rarity || 5,
        zh_name: m.zh_name,
        en_name: m.en_name || "",
        mainStat: `基础 ATK ${m.base_atk} · MAXHP ${m.base_maxhp}`,
        subStat: (m.sub_attr_types || []).map((t, i) => `${t} +${(((m.sub_attr_values || [])[i] || 0) / 100).toFixed(1)}%`).join(", ") || `精炼模板 #${m.refine_template_id}`,
      })),
      ...(gGameDb.main_equipments || []).map((e) => ({
        kind: "equip",
        kindLabel: "主装备 Equip",
        id: e.id,
        rarity: e.rarity || 5,
        zh_name: `${e.zh_name} (Lv.${e.level || 70})`,
        en_name: e.en_name || "",
        mainStat: `${e.main_attr1_type || "主属性"} +${((e.main_attr1_val || 0) / 100).toFixed(1)}%`,
        subStat: (e.sub_attrs || []).map((s) => `${s.type} +${((s.value || 0) / 100).toFixed(1)}%`).join(" · "),
      })),
    ].filter((x) => !q || `${x.id} ${x.zh_name} ${x.en_name} ${x.mainStat} ${x.subStat} ${x.kindLabel}`.toLowerCase().includes(q));

    if (badge) badge.textContent = `专武与主装备 ${combined.length} / ${((gGameDb.motives || []).length + (gGameDb.main_equipments || []).length)}`;
    thead.innerHTML = `
      <tr>
        <th>装备类型</th>
        <th>配置 ID</th>
        <th>稀有度 / 名称</th>
        <th>核心白值 / 主词条</th>
        <th>副词条与精炼</th>
        <th>操作</th>
      </tr>
    `;
    tbody.innerHTML = combined.length === 0
      ? `<tr><td colspan="6" class="ctrl-sub">未匹配到专武或主装备</td></tr>`
      : combined.map((x) => `
        <tr>
          <td><span class="tag ${x.kind === "motive" ? "tag-warning" : "tag-accent"}">${escapeHtml(x.kindLabel)}</span></td>
          <td class="mono">${x.id}</td>
          <td>
            <div class="ctrl-name">${x.rarity}★ ${escapeHtml(x.zh_name)}</div>
            <div class="ctrl-enum">${escapeHtml(x.en_name)}</div>
          </td>
          <td class="mono">${escapeHtml(x.mainStat)}</td>
          <td class="mono">${escapeHtml(x.subStat)}</td>
          <td>
            <button type="button" class="btn btn-sm btn-primary" onclick="selectEquipInCalc('${x.kind}', ${x.id})">选入养成模拟器</button>
          </td>
        </tr>
      `).join("");
  } else if (gCurrentGameDbTab === "suits") {
    const list = (gGameDb.equipment_suits || []).filter((s) => {
      if (!q) return true;
      return `${s.id} ${s.zh_name} ${s.en_name || ""} ${s.effect_desc_zh || ""}`.toLowerCase().includes(q);
    });
    if (badge) badge.textContent = `启示套装 ${list.length} / ${(gGameDb.equipment_suits || []).length}`;
    thead.innerHTML = `
      <tr>
        <th>套装 ID</th>
        <th>启示套装名称</th>
        <th>激活件数 / Affix</th>
        <th>解包实机四件套战斗效果 (effect_desc_zh)</th>
        <th>操作</th>
      </tr>
    `;
    tbody.innerHTML = list.length === 0
      ? `<tr><td colspan="5" class="ctrl-sub">未匹配到启示套装</td></tr>`
      : list.map((s) => `
        <tr>
          <td class="mono"><strong>#${s.id}</strong></td>
          <td>
            <div class="ctrl-name">${escapeHtml(s.zh_name)}</div>
            <div class="ctrl-enum">${escapeHtml(s.en_name || "")}</div>
          </td>
          <td class="mono">4件套 · Affix ${(s.affix_ids || []).join(",")}</td>
          <td>${escapeHtml(s.effect_desc_zh || "")}</td>
          <td>
            <button type="button" class="btn btn-sm btn-primary" onclick="selectSuitInCalc(${s.id})">选入养成模拟器</button>
          </td>
        </tr>
      `).join("");
  } else if (gCurrentGameDbTab === "maps") {
    const list = (gGameDb.maps || []).filter((m) => {
      if (!q) return true;
      return `${m.id} ${m.short_name || ""} ${m.level_path || ""} ${m.tp_command || ""}`.toLowerCase().includes(q);
    });
    if (badge) badge.textContent = `世界地图 ${list.length} / ${(gGameDb.maps || []).length}`;
    thead.innerHTML = `
      <tr>
        <th>Map ID</th>
        <th>关卡简称</th>
        <th>UE5 关卡路径</th>
        <th class="num-col">站立坐标 (X, Y, Z)</th>
        <th>操作</th>
      </tr>
    `;
    tbody.innerHTML = list.length === 0
      ? `<tr><td colspan="5" class="ctrl-sub">未匹配到世界地图坐标</td></tr>`
      : list.map((m, idx) => `
        <tr>
          <td class="mono">${escapeHtml(m.id)}</td>
          <td class="ctrl-name">${escapeHtml(m.short_name || "")}</td>
          <td class="mono cvar-name-cell">${escapeHtml(m.level_path || "")}</td>
          <td class="num-col mono">${Number(m.x || 0).toFixed(0)}, ${Number(m.y || 0).toFixed(0)}, ${Number(m.z || 0).toFixed(0)}</td>
          <td>
            <button type="button" class="btn btn-sm btn-primary" onclick="execMapTeleport(${idx}, '${escapeHtml(String(m.id))}')">复制/发送 SPT.TP 传送</button>
          </td>
        </tr>
      `).join("");
  }
}

function setBossAsAbTarget(archetypeId) {
  const aid = Number(archetypeId);
  const presetMap = {
    9001: "boss_ashley_lv90",
    70101: "boss_memento_lv95",
    71001: "boss_rex_lv90",
    77001: "boss_agilulf_lv90",
    72001: "boss_redback_lv85",
    76001: "boss_soulless_lv90",
    9999004: "dummy_lv90",
  };
  let targetKey = presetMap[aid];
  const bossMeta = (gGameDb?.bosses_and_monsters || []).find((b) => Number(b.archetype_id) === aid);

  if (!targetKey) {
    targetKey = `boss_arch_${aid}`;
    const estHp = Number(bossMeta?.csv_maxhp || (bossMeta?.is_boss ? 2200000 : 950000));
    const estDef = Number(bossMeta?.csv_def || (bossMeta?.is_boss ? 1400 : 1150));
    BOSS_TARGETS[targetKey] = {
      name: `${bossMeta?.zh_name || "实机靶标"} #${aid}`,
      hp: estHp,
      def: estDef,
      res: bossMeta?.is_boss ? 20 : 10,
      archetype_id: aid,
    };
    const sel = document.getElementById("ab-boss-select");
    if (sel && !Array.from(sel.options).some((o) => o.value === targetKey)) {
      const opt = document.createElement("option");
      opt.value = targetKey;
      opt.textContent = `${BOSS_TARGETS[targetKey].name} (解包动态靶标)`;
      sel.appendChild(opt);
    }
  }

  const sel = document.getElementById("ab-boss-select");
  if (sel) sel.value = targetKey;
  switchWorkspace("compare");
  refreshAbCompare(true);
}

async function spawnBossViaGm(archetypeId) {
  const aid = Number(archetypeId);
  const cmd = `npc.spawnArchetype ${aid} 90 1 600 0`;
  await sendQuickGm(cmd);
}

function selectEquipInCalc(kind, itemId) {
  const selId = kind === "motive" ? "calc-motive-select" : "calc-equip-select";
  const sel = document.getElementById(selId);
  if (sel) {
    sel.value = String(itemId);
    runCharacterCalc(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
    toast(`已选入养成模拟器: #${itemId}`);
  }
}

function selectSuitInCalc(suitId) {
  const sel = document.getElementById("calc-suit-select");
  if (sel) {
    sel.value = String(suitId);
    onCalcSuitChange();
    window.scrollTo({ top: 0, behavior: "smooth" });
    toast(`已切换启示四件套: #${suitId}`);
  }
}

async function execMapTeleport(filteredIdx, mapIdStr) {
  const maps = gGameDb?.maps || [];
  const entry = maps.find((m) => String(m.id) === String(mapIdStr)) || maps[filteredIdx];
  if (!entry || !entry.tp_command) return;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(entry.tp_command);
    }
  } catch (_) {}
  await sendQuickGm(entry.tp_command);
}

// ---------- Shipping RVA Runtime Subsystems (/api/v1/runtime_systems*) ----------
async function loadRuntimeSystems(showMsg = false) {
  const res = await apiGet("/api/v1/runtime_systems");
  if (!res || !res.ok) {
    if (showMsg) toast(`读取实机 RVA 子系统失败: ${res?.error || "未连接"}`, "warn");
    return;
  }
  gRuntimeSystems = res;

  const badge = document.getElementById("rt-mode-badge");
  if (badge) {
    const active = Boolean(res.shipping_rva_active);
    badge.className = active ? "tag tag-success" : "tag tag-accent";
    badge.textContent = active ? "Shipping RVA 实机直连" : (res.mode === "mock_sandbox" ? "1:1 沙盒模拟" : "离线预设就绪");
  }

  const setTxt = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  };
  setTxt(
    "rt-team-stamina",
    res.team_stamina !== undefined && res.team_stamina !== null ? Number(res.team_stamina).toFixed(1) : "--"
  );
  setTxt(
    "rt-pursuit-cd",
    res.pursuit_cooldown !== undefined && res.pursuit_cooldown !== null ? `${Number(res.pursuit_cooldown).toFixed(2)}s` : "--"
  );
  setTxt(
    "rt-horse-stamina",
    res.horse_stamina !== undefined && res.horse_stamina !== null
      ? `${Number(res.horse_stamina).toFixed(0)} / ${Number(res.horse_max_stamina || 100).toFixed(0)}`
      : "--"
  );
  setTxt(
    "rt-flying-stamina",
    res.horse_flying_stamina !== undefined && res.horse_flying_stamina !== null
      ? Number(res.horse_flying_stamina).toFixed(0)
      : "--"
  );
  setTxt("rt-containers", `${res.character_containers ?? 0} / ${res.ammo_depot_handlers ?? 0}`);
  setTxt("rt-datatables", `${res.live_combat_datatables ?? 0} 表${res.attack_system_found ? " · AttackSys就绪" : ""}`);

  const syncChk = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.checked = Boolean(val);
  };
  syncChk("sw-rt-team-stamina", res.infinite_team_stamina);
  syncChk("sw-rt-free-chain", res.free_chain_skill);
  syncChk("sw-rt-horse-stamina", res.infinite_horse_stamina);
  syncChk("sw-rt-inf-ult", res.infinite_ultimate);
  syncChk("sw-gmdebug-ini", res.gmdebug_ini_enabled);

  if (showMsg) toast("已刷新 Shipping RVA 队伍资源、连携窗口与坐骑耐力状态");
}

async function setRuntimeSystemFlag(flagKey, enabled) {
  const labels = {
    infinite_team_stamina: "无限小队体力 & 追击零冷却",
    free_chain_skill: "无条件触发连携技 & 支援技窗口",
    infinite_horse_stamina: "飞马与坐骑无限耐力",
    infinite_ultimate: "终结技大招液体锁定满值",
    gmdebug_ini_enabled: "GMDebug.ini 左上角官方调试叠层",
  };
  const res = await apiPost("/api/v1/runtime_systems/set", { [flagKey]: Boolean(enabled) });
  if (res && res.ok) {
    toast(`${enabled ? "已开启" : "已关闭"}: ${labels[flagKey] || flagKey}`);
    await loadRuntimeSystems(false);
    if (flagKey === "infinite_ultimate") await loadAttributes();
  } else {
    toast(`设置失败: ${res?.error || flagKey}`, "err");
  }
}

async function triggerRuntimeAction(payload, successMsg) {
  const res = await apiPost("/api/v1/runtime_systems/set", payload);
  if (res && res.ok) {
    toast(successMsg || "实机控场操作已下发");
    await Promise.all([loadRuntimeSystems(false), loadAttributes()]);
  } else {
    toast(`执行失败: ${res?.error || "请确认进程连接状态"}`, "err");
  }
}

// ---------- Authentic Drop / Gacha & Multi-Crit Presets ----------
async function applyOfficialGachaDropPreset() {
  const gc = gGameDb?.gacha_config || { currency_per_draw: 160, ssr_pity_count: 80, sr_pity_count: 10 };
  const updates = [
    { key: "Global_DropRate_Multiplier", val: 1.0 },
    { key: "Global_DropCount_Multiplier", val: 1.0 },
    { key: "Boss_Legendary_Drop_Prob", val: 1.6 },
    { key: "Boss_Epic_Drop_Prob", val: 10.0 },
    { key: "Boss_Pity_Guarantee_Count", val: Number(gc.ssr_pity_count || 80) },
  ];

  for (const u of updates) {
    const item = gDropRates.find((d) => d.key === u.key);
    if (item) {
      item.value = u.val;
      const wireValue = item.is_prob_key && gProbUsesUnitInterval ? u.val / 100.0 : u.val;
      await apiPost("/api/v1/tables/drop_set", { key: u.key, value: wireValue, locked: true });
    }
  }

  const stEl = document.getElementById("drop-preset-status");
  if (stEl) {
    stEl.textContent = `已套用官方卡池: ${gc.ssr_pity_count}抽 SSR 硬保底 · ${gc.sr_pity_count}抽 SR · 单抽 ${gc.currency_per_draw} 货币 (满保底 ${(gc.ssr_pity_count * gc.currency_per_draw).toLocaleString()} 货币)`;
  }
  renderDropRateControls();
  await runMonteCarloSim();
  toast(`已套用解包官方卡池参数 (${gc.ssr_pity_count}抽SSR保底 / ${gc.currency_per_draw}货币)`);
}

async function applyOfficialMultiCritPreset(tierKey = "P1") {
  const distMap = gGameDb?.combat_common_setting?.MultiCriticalProbDist || {
    P0: [10000, 0, 0, 0, 0],
    P1: [2000, 6500, 1000, 500, 0],
    P2: [0, 2000, 6500, 1000, 500],
  };
  const dist = distMap[tierKey] || distMap.P1;
  const t2Pct = Number(((Number(dist[2] || 0)) / 100.0).toFixed(2));
  const t3Pct = Number((((Number(dist[3] || 0)) + (Number(dist[4] || 0))) / 100.0).toFixed(2));

  const updates = [
    { key: "MultiCrit_Tier2_Prob", val: t2Pct },
    { key: "MultiCrit_Tier3_Prob", val: t3Pct },
  ];

  for (const u of updates) {
    const item = gDropRates.find((d) => d.key === u.key);
    if (item) {
      item.value = u.val;
      const wireValue = item.is_prob_key && gProbUsesUnitInterval ? u.val / 100.0 : u.val;
      await apiPost("/api/v1/tables/drop_set", { key: u.key, value: wireValue, locked: true });
    }
  }

  const stEl = document.getElementById("drop-preset-status");
  if (stEl) {
    stEl.textContent = `DT_AttackCommonSetting 谐振 ${tierKey} 暴击权重 [${dist.join(", ")}] -> 二阶超暴 ${t2Pct}% / 三阶+ ${t3Pct}%`;
  }
  renderDropRateControls();
  await runMonteCarloSim();
  toast(`已套用 DT_AttackCommonSetting 谐振 ${tierKey} 多段暴击分布 (二阶 ${t2Pct}% / 三阶+ ${t3Pct}%)`);
}

// ---------- Live DT_AttackInfo / USPAttackSystem Row-Level Patching ----------
async function onLiveDtHeroChange() {
  await loadLiveDataTables(false);
}

async function loadLiveDataTables(showMsg = false) {
  const charId = parseInt(document.getElementById("ldt-char-select")?.value, 10) || 1001;
  renderHeroOfficialSkills(charId);

  const res = await apiGet(`/api/v1/live_datatables?character_id=${charId}`);
  if (res && res.ok && Array.isArray(res.rows)) {
    gLiveDtState = {
      mode: res.mode || "gamedb_preview",
      character_id: res.character_id || charId,
      table_name: res.table_name || "",
      live_tables: res.live_tables || [],
      rows: res.rows,
    };
  } else {
    const ch = (gGameDb?.characters || []).find((c) => Number(c.id) === charId);
    gLiveDtState = {
      mode: "gamedb_preview",
      character_id: charId,
      table_name: ch?.attack_info_rows?.[0]?.dt_name || "",
      live_tables: [],
      rows: ch?.attack_info_rows || [],
    };
  }

  const badge = document.getElementById("ldt-mode-badge");
  if (badge) {
    const isLive = gLiveDtState.mode === "live_shipping_ram";
    badge.className = isLive ? "tag tag-success" : "tag tag-accent";
    badge.textContent = isLive
      ? `实机 RAM 直连 · ${gLiveDtState.table_name || `Hero#${charId}`}`
      : `解包配表预览 · ${gLiveDtState.table_name || `Hero#${charId}`}`;
  }

  renderLiveDataTablesRows();
  if (showMsg) toast(`已同步 #${charId} DT_AttackInfo 打击配表 (${gLiveDtState.rows.length} 行)`);
}

function renderHeroOfficialSkills(charId) {
  const box = document.getElementById("ldt-official-skills-box");
  if (!box) return;
  const ch = (gGameDb?.characters || []).find((c) => Number(c.id) === Number(charId));
  const skills = ch?.skills || [];
  if (skills.length === 0) {
    box.innerHTML = `<div class="ctrl-sub">选择实机可控英雄以查看解包官方 Lv1 / Lv10 / Lv20 技能 UI 倍率</div>`;
    return;
  }

  box.innerHTML = skills.map((sk) => {
    const multLines = (sk.multipliers || []).slice(0, 3).map(
      (m) => `<div>${escapeHtml(m.label)}: Lv1 <strong>${escapeHtml(m.lv1)}</strong> / Lv10 <strong>${escapeHtml(m.lv10)}</strong> / Lv20 <strong>${escapeHtml(m.lv20)}</strong></div>`
    ).join("");
    return `
      <div class="skill-mult-item">
        <div class="skill-mult-head">
          <span class="ctrl-name">${escapeHtml(sk.zh_name)}</span>
          <span class="tag mono">#${sk.skill_id}</span>
        </div>
        <div class="ctrl-enum">${escapeHtml(sk.en_name || "")}</div>
        <div class="skill-mult-lines">${multLines || "<div>机制型被动 / 状态技能</div>"}</div>
      </div>
    `;
  }).join("");
}

function renderLiveDataTablesRows() {
  const tbody = document.getElementById("ldt-rows-tbody");
  if (!tbody) return;
  const q = (document.getElementById("ldt-row-search")?.value || "").trim().toLowerCase();
  const rows = gLiveDtState.rows || [];

  const filtered = rows
    .map((r, idx) => ({ r, idx }))
    .filter(({ r }) => !q || `${r.net_index} ${r.row_name} ${r.short_tag} ${r.strike_type || ""}`.toLowerCase().includes(q));

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" class="ctrl-sub">暂无匹配的 DT_AttackInfo 打击行</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(({ r, idx }) => {
    const scaleVal = r.damage_scale_mult ?? (r.lv1_damage_scale !== undefined ? Number(r.lv1_damage_scale) : 1.0);
    return `
      <tr class="${r.patched ? "is-modified" : ""}">
        <td class="mono">
          <strong>#${escapeHtml(r.net_index ?? r.row_name)}</strong>
          ${r.patched ? `<span class="tag tag-warning" style="margin-left:4px;">已热改</span>` : ""}
        </td>
        <td>
          <div class="mono">${escapeHtml(r.short_tag || r.row_name)}</div>
          ${r.is_charge ? `<span class="tag tag-accent">蓄力段</span>` : ""}
        </td>
        <td><span class="tag">${escapeHtml(r.strike_type || r.attack_type || "Melee")}</span></td>
        <td class="num-col">
          <input type="number" id="ldt-hit-${idx}" class="num-input input-sm" min="1" step="1" value="${r.expect_hit_count ?? 1}" aria-label="NetIndex ${escapeHtml(r.net_index)} 命中段数" />
        </td>
        <td class="num-col">
          <input type="number" id="ldt-blk-${idx}" class="num-input input-sm" step="5" value="${r.break_block ?? 50}" aria-label="NetIndex ${escapeHtml(r.net_index)} 破格挡值" />
        </td>
        <td class="num-col">
          <input type="number" id="ldt-frc-${idx}" class="num-input input-sm" step="5" value="${r.break_force ?? 30}" aria-label="NetIndex ${escapeHtml(r.net_index)} 破防削韧" />
        </td>
        <td class="num-col">
          <input type="number" id="ldt-prt-${idx}" class="num-input input-sm" step="5" value="${r.body_part_force ?? 10}" aria-label="NetIndex ${escapeHtml(r.net_index)} 部位破坏" />
        </td>
        <td class="num-col">
          <input type="number" id="ldt-scl-${idx}" class="num-input input-sm" step="0.2" min="0.1" value="${Number(scaleVal || 1).toFixed(2)}" aria-label="NetIndex ${escapeHtml(r.net_index)} 伤害倍率缩放" />
        </td>
        <td>
          <button type="button" class="btn btn-sm btn-primary" onclick="patchLiveDtRow(${idx})">热改写入</button>
        </td>
      </tr>
    `;
  }).join("");
}

async function patchLiveDtRow(idx) {
  const row = gLiveDtState.rows[idx];
  if (!row) return;
  const payload = {
    character_id: gLiveDtState.character_id,
    table_name: gLiveDtState.table_name || row.dt_name || "",
    row_name: String(row.row_name ?? row.net_index),
    net_index: Number(row.net_index ?? row.row_name),
    expect_hit_count: parseInt(document.getElementById(`ldt-hit-${idx}`)?.value, 10) || 1,
    break_block: parseInt(document.getElementById(`ldt-blk-${idx}`)?.value, 10) || 0,
    break_force: parseFloat(document.getElementById(`ldt-frc-${idx}`)?.value) || 0,
    body_part_force: parseInt(document.getElementById(`ldt-prt-${idx}`)?.value, 10) || 0,
    damage_scale_mult: parseFloat(document.getElementById(`ldt-scl-${idx}`)?.value) || 1.0,
  };

  const res = await apiPost("/api/v1/live_datatables/patch", payload);
  if (res && res.ok) {
    toast(`已热改写入 BGID #${payload.net_index} (${row.short_tag || payload.row_name})`);
    await loadLiveDataTables(false);
  } else {
    toast(`热改写入失败: ${res?.error || "未知错误"}`, "err");
  }
}

async function applyGlobalLiveDtScale() {
  const mult = parseFloat(document.getElementById("ldt-global-mult")?.value) || 1.0;
  const res = await apiPost("/api/v1/live_datatables/patch", {
    character_id: gLiveDtState.character_id,
    table_name: gLiveDtState.table_name || "",
    damage_scale_mult: mult,
  });
  if (res && res.ok) {
    toast(`已对英雄 #${gLiveDtState.character_id} 全表打击行套用 ${mult.toFixed(2)}x 伤害倍率缩放`);
    await loadLiveDataTables(false);
  } else {
    toast(`整表倍率缩放失败: ${res?.error || "未知错误"}`, "err");
  }
}

async function resetAllLiveDataTables() {
  const res = await apiPost("/api/v1/live_datatables/patch", {
    character_id: gLiveDtState.character_id,
    reset_all: true,
  });
  if (res && res.ok) {
    toast("已还原全部 DT_AttackInfo / USPAttackSystem 内存热改配表至原始值");
    await loadLiveDataTables(false);
  } else {
    toast(`还原配表失败: ${res?.error || "未知错误"}`, "err");
  }
}

// ---------- Unpacked GM / AEUDebugActions Encyclopedia (36 Items) ----------
function syncGmEncycCatChips() {
  document.querySelectorAll("#gm-encyc-cats .chip").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.gmCat === gSelectedGmEncycCat);
  });
}

function selectGmEncycCategory(cat) {
  gSelectedGmEncycCat = cat;
  syncGmEncycCatChips();
  renderGmEncyclopedia();
}

function renderGmEncyclopedia() {
  const tbody = document.getElementById("gm-encyc-tbody");
  const badge = document.getElementById("gm-encyc-count-badge");
  if (!tbody) return;

  const allItems = gGameDb?.gm_encyclopedia || [];
  const q = (document.getElementById("gm-encyc-search")?.value || "").trim().toLowerCase();

  const catNames = {
    combat: "战斗无敌",
    time_move: "流速移动",
    monster: "刷怪控怪",
    diagnostics: "碰撞跳字诊断",
    progression: "角色与道具",
  };
  const statusBadges = {
    cpp_intact: { label: "C++直通", cls: "tag-success" },
    bridge_direct: { label: "内存桥直改", cls: "tag-accent" },
    cvar_intact: { label: "CVar存活", cls: "tag-warning" },
    stripped_net: { label: "内网服务端", cls: "" },
  };

  const list = allItems.filter((item) => {
    if (gSelectedGmEncycCat !== "all" && item.category !== gSelectedGmEncycCat) return false;
    if (q) {
      const hay = `${item.cn_name} ${item.cmd} ${item.workbench_cmd} ${item.cpp_target || ""} ${item.source || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (badge) badge.textContent = `${list.length} / ${allItems.length || 36} 项指令`;

  if (list.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" class="ctrl-sub">${gGameDb ? "未匹配到符合筛选条件的解包 GM 指令" : "正在加载解包 GM 指令百科..."}</td></tr>`;
    return;
  }

  tbody.innerHTML = list.map((item) => {
    const st = statusBadges[item.release_status] || { label: item.release_status || "兼容", cls: "" };
    const safeCmdJs = String(item.workbench_cmd || item.syntax || item.cmd || "").replace(/\\/g, "\\\\").replace(/'/g, "\\'");
    return `
      <tr>
        <td>
          <div class="ctrl-name">${escapeHtml(item.cn_name)}</div>
          <div class="ctrl-enum">${escapeHtml(item.cmd)} · ${escapeHtml(item.cpp_target || "")}</div>
        </td>
        <td>
          <span class="tag">${escapeHtml(catNames[item.category] || item.category)}</span>
          <span class="ctrl-enum">${escapeHtml(item.source || "")}</span>
        </td>
        <td><span class="tag ${st.cls}">${escapeHtml(st.label)}</span></td>
        <td class="mono">${escapeHtml(item.workbench_cmd || item.syntax || "")}</td>
        <td>
          <button type="button" class="btn btn-sm btn-primary" onclick="sendQuickGm('${safeCmdJs}')">执行</button>
        </td>
      </tr>
    `;
  }).join("");
}

window.addEventListener("DOMContentLoaded", initPlatform);
