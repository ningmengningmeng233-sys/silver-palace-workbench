/* ============================================================================
 * Silver Palace Numerical Workbench v3.5 Addons (Modular Zero-Dependency JS)
 * 1. Windows Native Global Hotkeys Modal & Live Trigger Toast Sync
 * 2. Offline LAN QR Code & Mobile Touch Remote Modal
 * 3. Live DPS / Hit Damage Canvas Waveform Chart (with A/B Switch Markers)
 * 4. Authentic 16-Suit Auto Build Optimizer + Fribbels-Style Marginal Upgrade Bars
 * 5. Persistent Memory Address Watchlist (Cheat Table + JSON Import/Export)
 * 6. Preset JSON Import + Snapshot One-Click Rollback & Delete
 * 7. Non-Destructive UE 5.4.1 Engine.ini Graphics & Anti-Stutter Preset Card
 * ============================================================================ */

const V35_STATE = {
  dpsHistory: [],        // [{ ts, hit, dps, slotMarker? }]
  maxPoints: 60,
  chartPaused: false,
  lastHotkeyTs: 0,
  hotkeyBindings: [],
  watchlist: [],
  lastOptResults: [],
  lastCalcDiagnostics: null,
};

// ============================================================================
// 1. LIVE TELEMETRY & A/B MARKER HOOKS (called from app.js)
// ============================================================================
window.onV35Telemetry = function (st) {
  if (!st || !st.ok) return;

  // Sync topbar Hotkey pill
  const hkBtn = document.getElementById("btn-topbar-hotkeys");
  if (hkBtn) {
    const on = Boolean(st.hotkeys_enabled);
    hkBtn.classList.toggle("btn-primary", on);
    hkBtn.classList.toggle("btn-subtle", !on);
    const lbl = document.getElementById("topbar-hk-label");
    if (lbl) lbl.textContent = on ? `热键: 开 (${st.hotkeys_registered || 0})` : "全局热键";
  }

  // Toast when a global hotkey fires inside game
  const ev = st.hotkey_last_event;
  if (ev && ev.timestamp && ev.timestamp > V35_STATE.lastHotkeyTs) {
    const isInitial = V35_STATE.lastHotkeyTs === 0;
    V35_STATE.lastHotkeyTs = ev.timestamp;
    if (!isInitial && ev.source === "hotkey") {
      toast(`[热键 ${ev.combo}] ${ev.message}`, ev.ok ? "ok" : "warn");
      if (typeof refreshAll === "function") refreshAll(false);
    }
  }

  // Record DPS & Hit history for waveform chart
  if (!V35_STATE.chartPaused) {
    const live = st.live || {};
    const liveHit = Number(live.last_hit_damage || 0);
    const liveDps = Number(live.last_dps || 0);
    let hit = liveHit;
    let dps = liveDps;
    if (hit <= 0 && dps <= 0 && typeof computeSnapshotCombatMetrics === "function") {
      const est = computeSnapshotCombatMetrics();
      hit = Number(est.expectedHit || 0);
      dps = Number(est.dps || 0);
    }
    V35_STATE.dpsHistory.push({
      ts: Date.now(),
      hit: Math.max(0, hit),
      dps: Math.max(0, dps),
      isLive: liveHit > 0 || liveDps > 0,
      marker: null,
    });
    if (V35_STATE.dpsHistory.length > V35_STATE.maxPoints) {
      V35_STATE.dpsHistory.shift();
    }
    renderLiveDpsChart();
  }
};

window.onV35AbSwitch = function (slot) {
  if (V35_STATE.dpsHistory.length > 0) {
    V35_STATE.dpsHistory[V35_STATE.dpsHistory.length - 1].marker = `切槽 ${slot}`;
    renderLiveDpsChart();
  }
};

// ============================================================================
// 2. LIVE DPS / HIT WAVEFORM CANVAS CHART (Zero 60fps Idle Burn)
// ============================================================================
function toggleDpsChartPause() {
  V35_STATE.chartPaused = !V35_STATE.chartPaused;
  const btn = document.getElementById("btn-dps-chart-pause");
  if (btn) btn.textContent = V35_STATE.chartPaused ? "继续记录" : "暂停记录";
}

function clearDpsChart() {
  V35_STATE.dpsHistory = [];
  renderLiveDpsChart();
}

function renderLiveDpsChart() {
  const canvas = document.getElementById("live-dps-canvas");
  if (!canvas) return;
  const pts = V35_STATE.dpsHistory;

  const peakDps = pts.reduce((m, p) => Math.max(m, p.dps), 0);
  const avgDps = pts.length ? pts.reduce((s, p) => s + p.dps, 0) / pts.length : 0;
  const curDps = pts.length ? pts[pts.length - 1].dps : 0;
  const peakHit = pts.reduce((m, p) => Math.max(m, p.hit), 0);

  const setT = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
  setT("chart-dps-cur", Math.round(curDps).toLocaleString());
  setT("chart-dps-peak", Math.round(peakDps).toLocaleString());
  setT("chart-dps-avg", Math.round(avgDps).toLocaleString());
  setT("chart-hit-peak", Math.round(peakHit).toLocaleString());

  const rect = canvas.getBoundingClientRect();
  const cssW = Math.max(320, Math.floor(rect.width || 680));
  const cssH = 156;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  if (canvas.width !== cssW * dpr || canvas.height !== cssH * dpr) {
    canvas.width = cssW * dpr;
    canvas.height = cssH * dpr;
  }

  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const isLight = document.documentElement.getAttribute("data-theme") === "light";
  const gridCol = isLight ? "rgba(15, 23, 42, 0.08)" : "rgba(148, 163, 184, 0.12)";
  const txtCol = isLight ? "#475569" : "#94a3b8";
  const dpsCol = "#3b82f6";
  const hitCol = "#10b981";
  const markCol = "#f59e0b";

  const padL = 58, padR = 14, padT = 16, padB = 22;
  const plotW = cssW - padL - padR;
  const plotH = cssH - padT - padB;

  const maxV = Math.max(100, peakDps * 1.15, peakHit * 1.15);

  // Horizontal grid lines
  ctx.strokeStyle = gridCol;
  ctx.fillStyle = txtCol;
  ctx.font = "11px ui-monospace, SFMono-Regular, Consolas, monospace";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 3; i++) {
    const y = padT + (plotH * i) / 3;
    const val = maxV * (1 - i / 3);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(cssW - padR, y);
    ctx.stroke();
    const lbl = val >= 1e6 ? (val / 1e6).toFixed(1) + "M" : val >= 1e3 ? (val / 1e3).toFixed(1) + "K" : String(Math.round(val));
    ctx.fillText(lbl, padL - 6, y);
  }

  if (pts.length < 2) {
    ctx.textAlign = "center";
    ctx.fillText("等待遥测采样数据（开启游戏或 1:1 沙盒后自动绘制实时波形）...", padL + plotW / 2, padT + plotH / 2);
    return;
  }

  const xOf = (idx) => padL + (idx / Math.max(1, V35_STATE.maxPoints - 1)) * plotW;
  const yOf = (val) => padT + plotH - (Math.min(maxV, val) / maxV) * plotH;

  // Area fill under DPS
  ctx.beginPath();
  pts.forEach((p, idx) => {
    const x = xOf(idx), y = yOf(p.dps);
    if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.lineTo(xOf(pts.length - 1), padT + plotH);
  ctx.lineTo(xOf(0), padT + plotH);
  ctx.closePath();
  ctx.fillStyle = "rgba(59, 130, 246, 0.14)";
  ctx.fill();

  // Hit damage dashed line
  ctx.save();
  ctx.strokeStyle = hitCol;
  ctx.lineWidth = 1.6;
  ctx.setLineDash([4, 3]);
  ctx.beginPath();
  pts.forEach((p, idx) => {
    const x = xOf(idx), y = yOf(p.hit);
    if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
  ctx.restore();

  // DPS solid line
  ctx.strokeStyle = dpsCol;
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  pts.forEach((p, idx) => {
    const x = xOf(idx), y = yOf(p.dps);
    if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // A/B switch vertical markers
  ctx.textAlign = "center";
  pts.forEach((p, idx) => {
    if (!p.marker) return;
    const x = xOf(idx);
    ctx.save();
    ctx.strokeStyle = markCol;
    ctx.lineWidth = 1.4;
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(x, padT);
    ctx.lineTo(x, padT + plotH);
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = markCol;
    ctx.fillText(p.marker, x, padT - 6);
  });
}

// ============================================================================
// 3. OFFLINE QR CODE & PHONE REMOTE MODAL
// ============================================================================
async function openQrRemoteModal() {
  const modal = document.getElementById("v35-qr-modal");
  if (!modal) return;
  modal.hidden = false;
  const svgBox = document.getElementById("qr-svg-box");
  if (svgBox) svgBox.innerHTML = `<div class="ctrl-sub">正在离线生成二维码...</div>`;

  const res = await apiGet("/api/v1/network/qr");
  if (!res || !res.ok) {
    if (svgBox) svgBox.innerHTML = `<div class="ctrl-sub">二维码生成失败</div>`;
    return;
  }
  if (svgBox) svgBox.innerHTML = res.remote_qr_svg;
  const urlInp = document.getElementById("qr-remote-url");
  if (urlInp) urlInp.value = res.remote_url;
  const fullInp = document.getElementById("qr-lan-url");
  if (fullInp) fullInp.value = res.lan_url;

  const warn = document.getElementById("qr-lan-status");
  if (warn) {
    if (res.is_lan_bound) {
      warn.className = "tag tag-success";
      warn.textContent = `局域网共享已就绪 (${res.lan_ip}:${res.port}) · 手机同 Wi-Fi 直接扫码`;
    } else {
      warn.className = "tag tag-warning";
      warn.textContent = "当前仅本机监听 (127.0.0.1)：手机扫码前请改用「局域网共享模式启动.bat」";
    }
  }
}

function closeQrRemoteModal() {
  const modal = document.getElementById("v35-qr-modal");
  if (modal) modal.hidden = true;
}

function copyTextInput(id, label) {
  const el = document.getElementById(id);
  if (!el) return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(el.value).then(() => toast(`已复制 ${label}`)).catch(() => {
      el.select(); document.execCommand("copy"); toast(`已复制 ${label}`);
    });
  } else {
    el.select(); document.execCommand("copy"); toast(`已复制 ${label}`);
  }
}

// ============================================================================
// 4. WINDOWS NATIVE GLOBAL HOTKEYS MODAL
// ============================================================================
async function openHotkeysModal() {
  const modal = document.getElementById("v35-hk-modal");
  if (!modal) return;
  modal.hidden = false;
  await refreshHotkeysModal();
}

function closeHotkeysModal() {
  const modal = document.getElementById("v35-hk-modal");
  if (modal) modal.hidden = true;
}

async function refreshHotkeysModal() {
  const res = await apiGet("/api/v1/hotkeys");
  if (!res || !res.ok) return;
  V35_STATE.hotkeyBindings = res.bindings || [];

  const sw = document.getElementById("sw-global-hotkeys");
  if (sw) sw.checked = Boolean(res.enabled);
  const badge = document.getElementById("hk-status-badge");
  if (badge) {
    badge.className = res.enabled ? "tag tag-success" : "tag";
    badge.textContent = res.enabled ? `已注册 ${res.registered_count} 组系统全局热键` : "全局热键已暂停";
  }

  const tbody = document.getElementById("hk-bindings-tbody");
  if (!tbody) return;
  tbody.innerHTML = V35_STATE.hotkeyBindings.map((b, i) => `
    <tr>
      <td><strong>${escapeHtml(b.label)}</strong><div class="ctrl-enum">${escapeHtml(b.action)}</div></td>
      <td>
        <input type="text" class="mono" id="hk-combo-${i}" value="${escapeHtml(b.combo)}" style="width:140px" />
      </td>
      <td>
        <label class="switch-label">
          <input type="checkbox" class="switch-input" id="hk-en-${i}" ${b.enabled ? "checked" : ""} />
          <span class="switch-track" aria-hidden="true"></span>
        </label>
      </td>
      <td>
        ${b.registered
          ? `<span class="tag tag-success">生效中</span>`
          : (b.error ? `<span class="tag tag-danger">${escapeHtml(b.error)}</span>` : `<span class="tag">待启用</span>`)}
      </td>
      <td>
        <button type="button" class="btn btn-sm btn-subtle" onclick="testTriggerHotkey('${escapeHtml(b.action)}')">测试执行</button>
      </td>
    </tr>
  `).join("");
}

async function saveHotkeysConfig() {
  const enabled = Boolean(document.getElementById("sw-global-hotkeys")?.checked);
  const bindings = V35_STATE.hotkeyBindings.map((b, i) => ({
    action: b.action,
    combo: (document.getElementById(`hk-combo-${i}`)?.value || b.combo).trim(),
    enabled: Boolean(document.getElementById(`hk-en-${i}`)?.checked),
  }));
  const res = await apiPost("/api/v1/hotkeys", { enabled, bindings });
  if (res && res.ok) {
    toast(res.enabled ? `全局热键已保存并生效 (${res.registered_count} 组)` : "已保存热键配置并暂停监听");
    await refreshHotkeysModal();
    if (typeof pollTelemetry === "function") pollTelemetry();
  } else {
    toast("保存热键失败", "err");
  }
}

async function testTriggerHotkey(action) {
  const res = await apiPost("/api/v1/hotkeys/trigger", { action, source: "ui" });
  if (res && res.ok) {
    toast(res.message || `已执行 ${action}`);
    if (typeof refreshAll === "function") await refreshAll(false);
  } else {
    toast(res.message || res.error || "执行失败", "warn");
  }
}

// ============================================================================
// 5. AUTO BUILD OPTIMIZER & FRIBBELS-STYLE MARGINAL UPGRADE DIAGNOSTIC
// ============================================================================
function renderSubstatDiagnostics(diag, containerId = "calc-diag-box") {
  const box = document.getElementById(containerId);
  if (!box) return;
  if (!diag || !Array.isArray(diag.upgrades) || diag.upgrades.length === 0) {
    box.innerHTML = "";
    return;
  }
  const maxGain = Math.max(1, ...diag.upgrades.map((u) => Math.max(0, Number(u.gain_pct || 0))));
  box.innerHTML = `
    <div class="v35-diag-head">
      <strong>副词条边际收益排行（下一条堆什么提升最大）</strong>
      <span class="tag tag-accent">首选推荐: ${escapeHtml(diag.top_priority || "--")}</span>
    </div>
    <div class="ctrl-sub" style="margin-bottom:8px">${escapeHtml(diag.crit_ratio_advice || "")}</div>
    <div class="v35-bar-list">
      ${diag.upgrades.map((u, idx) => {
        const pct = Math.max(0, Number(u.gain_pct || 0));
        const w = Math.min(100, (pct / maxGain) * 100).toFixed(1);
        return `
          <div class="v35-bar-row">
            <span class="v35-bar-lbl">${escapeHtml(u.label)}</span>
            <div class="v35-bar-track"><div class="v35-bar-fill ${idx === 0 ? "top" : ""}" style="width:${w}%"></div></div>
            <span class="mono v35-bar-val">+${pct.toFixed(2)}%</span>
          </div>
        `;
      }).join("")}
    </div>
  `;
}

async function runAutoBuildOptimizer() {
  const btn = document.getElementById("btn-run-optimizer");
  if (btn) btn.disabled = true;
  const outBox = document.getElementById("opt-results-box");
  if (outBox) outBox.innerHTML = `<div class="control-row"><span class="ctrl-sub">正在遍历全量专武 × 主装备 × 16 套启示组合求解...</span></div>`;

  try {
    const payload = {
      character_id: parseInt(document.getElementById("calc-char-select")?.value, 10) || 1001,
      char_level: parseInt(document.getElementById("calc-char-lv")?.value, 10) || 80,
      motive_level: parseInt(document.getElementById("calc-motive-lv")?.value, 10) || 80,
      motive_refine: parseInt(document.getElementById("calc-motive-refine")?.value, 10) || 1,
      objective: document.getElementById("opt-objective")?.value || "dps",
      include_suit_buff: Boolean(document.getElementById("chk-calc-suit-buff")?.checked ?? true),
      abn_elem_master: parseFloat(document.getElementById("calc-abn-master")?.value) || 120,
      team_element_count: parseInt(document.getElementById("calc-team-elem")?.value, 10) || 3,
      min_rarity: parseInt(document.getElementById("opt-min-rarity")?.value, 10) || 4,
      top_n: 5,
    };

    const res = await apiPost("/api/v1/character_optimize", payload);
    if (!res || !res.ok) {
      if (outBox) outBox.innerHTML = `<div class="control-row"><span class="ctrl-sub">求解失败: ${escapeHtml(res?.error || "unknown")}</span></div>`;
      return;
    }

    V35_STATE.lastOptResults = res.results || [];
    const meta = document.getElementById("opt-meta-badge");
    if (meta) meta.textContent = `已评估 ${Number(res.evaluated_combinations || 0).toLocaleString()} 套组合 · Top ${V35_STATE.lastOptResults.length}`;

    renderSubstatDiagnostics(res.diagnostics, "opt-diag-box");

    if (!outBox) return;
    if (V35_STATE.lastOptResults.length === 0) {
      outBox.innerHTML = `<div class="control-row"><span class="ctrl-sub">未找到符合条件的配装组合。</span></div>`;
      return;
    }

    outBox.innerHTML = V35_STATE.lastOptResults.map((r, idx) => {
      const p = r.panel || {};
      return `
        <div class="v35-opt-row">
          <div class="v35-opt-rank">#${r.rank}</div>
          <div class="v35-opt-info">
            <div class="v35-opt-title">
              <strong>${escapeHtml(r.motive_name)}</strong>
              <span class="ctrl-enum">+</span>
              <strong>${escapeHtml(r.main_equip_name)}</strong>
              <span class="ctrl-enum">+</span>
              <span class="tag tag-accent">${escapeHtml(r.suit_name)}</span>
            </div>
            <div class="v35-opt-stats mono">
              DPS <strong>${Math.round(r.game_time_dps).toLocaleString()}</strong> ·
              期望伤害 ${Math.round(r.expected_hit).toLocaleString()} ·
              ATK ${Math.round(p.atk || 0).toLocaleString()} ·
              暴击 ${Number(p.crit_chance_pct || 0).toFixed(1)}% / 暴伤 ${Number(p.crit_dmg_pct || 0).toFixed(1)}% ·
              增伤 +${Number(p.dmg_add_pct || 0).toFixed(1)}% ·
              EHP ${Math.round(r.ehp || 0).toLocaleString()}
            </div>
            <div class="ctrl-sub">${escapeHtml(r.suit_buff_note || "")}</div>
          </div>
          <div class="workspace-actions">
            <button type="button" class="btn btn-sm" onclick="applyOptBuild(${idx}, false)">填入模拟器</button>
            <button type="button" class="btn btn-sm btn-primary" onclick="applyOptBuild(${idx}, true)">一键写实机内存</button>
          </div>
        </div>
      `;
    }).join("");
    toast(`自动配装求解完成：评估 ${Number(res.evaluated_combinations || 0).toLocaleString()} 套组合`);
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function applyOptBuild(idx, writeLive) {
  const item = V35_STATE.lastOptResults[idx];
  if (!item) return;
  const setSel = (id, v) => { const el = document.getElementById(id); if (el) el.value = String(v); };
  setSel("calc-motive-select", item.motive_id);
  setSel("calc-equip-select", item.main_equip_id);
  setSel("calc-suit-select", item.suit_id);
  if (typeof updateCalcSuitBanner === "function") updateCalcSuitBanner();
  if (typeof runCharacterCalc === "function") {
    await runCharacterCalc(Boolean(writeLive));
  }
  if (!writeLive) {
    toast(`已将 Top #${item.rank} 配装填入上方养成模拟器`);
  }
}

// ============================================================================
// 6. PERSISTENT MEMORY WATCHLIST (CHEAT TABLE)
// ============================================================================
async function loadMemWatchlist() {
  const res = await apiGet("/api/v1/mem/watchlist");
  if (!res || !res.ok) return;
  V35_STATE.watchlist = res.items || [];
  renderMemWatchlist();
}

function renderMemWatchlist() {
  const badge = document.getElementById("watchlist-count-badge");
  if (badge) badge.textContent = `已收藏: ${V35_STATE.watchlist.length}`;
  const tbody = document.getElementById("watchlist-table-body");
  if (!tbody) return;
  if (V35_STATE.watchlist.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6"><span class="ctrl-sub">暂无收藏地址。在下方扫描命中表点击「★ 收藏」或在手动地址栏点击「加入收藏夹」即可持久化保存。</span></td></tr>`;
    return;
  }
  tbody.innerHTML = V35_STATE.watchlist.map((w) => `
    <tr>
      <td><input type="text" id="wl-lbl-${w.id}" value="${escapeHtml(w.label)}" style="width:140px" /></td>
      <td class="mono">${escapeHtml(w.address)}</td>
      <td class="mono">${escapeHtml(w.value_type)}</td>
      <td><input type="number" step="any" class="num-input" id="wl-val-${w.id}" value="${escapeHtml(w.last_value)}" style="width:110px" /></td>
      <td>
        <label class="switch-label">
          <input type="checkbox" class="switch-input" id="wl-lock-${w.id}" ${w.locked ? "checked" : ""} onchange="applyWatchItem(${w.id})" />
          <span class="switch-track" aria-hidden="true"></span>
          <span>60Hz锁</span>
        </label>
      </td>
      <td>
        <div class="workspace-actions">
          <button type="button" class="btn btn-sm btn-primary" onclick="applyWatchItem(${w.id})">写入</button>
          <button type="button" class="btn btn-sm btn-danger" onclick="deleteWatchItem(${w.id})">删除</button>
        </div>
      </td>
    </tr>
  `).join("");
}

async function bookmarkMemAddress(address, valueType, curVal) {
  const label = window.prompt("给这个内存地址起个备注名（例如：金币、相机FOV、当前体力）：", `地址 ${String(address).slice(-6)}`);
  if (label === null) return;
  const res = await apiPost("/api/v1/mem/watchlist", {
    address,
    label: label.trim() || `地址 ${String(address).slice(-6)}`,
    value_type: valueType || "int32",
    last_value: curVal !== undefined && curVal !== null ? String(curVal) : "",
    locked: false,
  });
  if (res && res.ok) {
    toast(`已收藏地址 ${address}`);
    await loadMemWatchlist();
  } else {
    toast(`收藏失败: ${res?.error || "unknown"}`, "err");
  }
}

async function bookmarkManualAddress() {
  const addr = (document.getElementById("mem-manual-addr")?.value || "").trim();
  const val = (document.getElementById("mem-manual-val")?.value || "").trim();
  const vtype = document.getElementById("mem-type")?.value || "int32";
  if (!addr) {
    toast("请先输入十六进制内存地址", "warn");
    return;
  }
  await bookmarkMemAddress(addr, vtype, val);
}

async function applyWatchItem(id) {
  const item = V35_STATE.watchlist.find((x) => x.id === id);
  if (!item) return;
  const label = (document.getElementById(`wl-lbl-${id}`)?.value || item.label).trim();
  const val = (document.getElementById(`wl-val-${id}`)?.value || item.last_value).trim();
  const locked = Boolean(document.getElementById(`wl-lock-${id}`)?.checked);
  if (val === "") {
    toast("请先填写要写入的数值", "warn");
    return;
  }
  const res = await apiPost("/api/v1/mem/watchlist/apply", {
    address: item.address,
    label,
    value_type: item.value_type,
    value: val,
    locked,
  });
  if (res && res.ok) {
    toast(`已写入 ${label} (${item.address}) = ${val}${locked ? " [60Hz冻结]" : ""}`);
    await loadMemWatchlist();
  } else {
    toast(`写入失败: ${res?.error || res?.write_result?.error || "请先连接游戏进程"}`, "warn");
  }
}

async function deleteWatchItem(id) {
  await fetch(`/api/v1/mem/watchlist?id=${id}`, { method: "DELETE" });
  toast("已从收藏夹移除");
  await loadMemWatchlist();
}

function exportWatchlistJson() {
  const blob = new Blob([JSON.stringify(V35_STATE.watchlist, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `silver_palace_watchlist_${Date.now()}.json`;
  a.click();
  toast("已导出内存收藏夹 JSON 表");
}

function triggerImportWatchlist() {
  const inp = document.getElementById("watchlist-import-file");
  if (inp) { inp.value = ""; inp.click(); }
}

async function handleImportWatchlistFile(ev) {
  const file = ev.target?.files?.[0];
  if (!file) return;
  try {
    const raw = JSON.parse(await file.text());
    const items = Array.isArray(raw) ? raw : (Array.isArray(raw.items) ? raw.items : null);
    if (!items) { toast("JSON 格式不正确（需要数组或含 items 字段）", "err"); return; }
    const res = await apiPost("/api/v1/mem/watchlist/import", { items });
    if (res && res.ok) {
      toast(`导入完成：新增/更新 ${res.imported} 条，跳过 ${res.skipped} 条`);
      await loadMemWatchlist();
    }
  } catch (e) {
    toast(`导入解析失败: ${e.message}`, "err");
  }
}

// ============================================================================
// 7. PRESETS JSON IMPORT & SNAPSHOT ONE-CLICK RESTORE / DELETE
// ============================================================================
function triggerImportPresets() {
  const inp = document.getElementById("presets-import-file");
  if (inp) { inp.value = ""; inp.click(); }
}

async function handleImportPresetsFile(ev) {
  const file = ev.target?.files?.[0];
  if (!file) return;
  try {
    const raw = JSON.parse(await file.text());
    const list = Array.isArray(raw) ? raw : (Array.isArray(raw.presets) ? raw.presets : null);
    if (!list) { toast("预设 JSON 格式无效（需为数组）", "err"); return; }
    const res = await apiPost("/api/v1/presets/import", { presets: list });
    if (res && res.ok) {
      toast(`预设导入成功：新增 ${res.imported} 套，更新 ${res.updated} 套，跳过 ${res.skipped} 套`);
      if (typeof loadPresets === "function") await loadPresets();
    } else {
      toast(`预设导入失败: ${res?.error || "unknown"}`, "err");
    }
  } catch (e) {
    toast(`JSON 文件解析失败: ${e.message}`, "err");
  }
}

async function restoreSnapshot(snapId) {
  const res = await apiPost("/api/v1/snapshots/restore", {
    snapshot_id: snapId,
    entity_id: gCurrentEntityId,
    restore_locks: true,
  });
  if (res && res.ok) {
    toast(`已回滚恢复至快照「${res.snapshot_name}」（还原 ${res.restored_attrs} 项属性）`);
    if (typeof refreshAll === "function") await refreshAll(false);
  } else {
    toast(`快照回滚失败: ${res?.error || "unknown"}`, "err");
  }
}

async function deleteSnapshot(snapId) {
  await fetch(`/api/v1/snapshots?id=${snapId}`, { method: "DELETE" });
  toast("已删除该快照");
  if (typeof loadSnapshots === "function") await loadSnapshots();
}

// ============================================================================
// 8. NON-DESTRUCTIVE ENGINE.INI GRAPHICS & ANTI-STUTTER PRESETS
// ============================================================================
async function loadEngineIniStatus() {
  const res = await apiGet("/api/v1/engine_ini/status");
  if (!res || !res.ok) return;
  const banner = document.getElementById("engine-ini-status-banner");
  if (banner) {
    if (res.installed) {
      banner.innerHTML = `<span class="tag tag-success">已启用预设: ${escapeHtml(res.active_preset)}</span> <span class="mono">${escapeHtml(res.engine_ini_path)}</span>`;
    } else {
      banner.innerHTML = `<span class="tag">未修改 (原版纯净)</span> <span class="mono">${escapeHtml(res.engine_ini_path || "待定位游戏目录")}</span>`;
    }
  }
  const grid = document.getElementById("engine-ini-presets-grid");
  if (grid && Array.isArray(res.presets)) {
    grid.innerHTML = res.presets.map((p) => {
      const active = res.installed && res.active_preset === p.id;
      return `
        <div class="v35-ini-card ${active ? "active" : ""}">
          <div class="v35-ini-top">
            <strong>${escapeHtml(p.name)}</strong>
            <span class="tag ${active ? "tag-success" : "tag-accent"}">${escapeHtml(p.fps_impact)}</span>
          </div>
          <div class="ctrl-sub" style="margin:6px 0 10px">${escapeHtml(p.summary)}</div>
          <button type="button" class="btn btn-sm ${active ? "btn-success" : "btn-primary"}" onclick="applyEngineIniPreset('${escapeHtml(p.id)}')">
            ${active ? "当前生效 · 重新写入" : "一键写入此预设"}
          </button>
        </div>
      `;
    }).join("");
  }
}

async function applyEngineIniPreset(presetId) {
  const res = await apiPost("/api/v1/engine_ini/apply", { preset_id: presetId });
  if (res && res.ok) {
    toast(`已无损写入 Engine.ini 预设：${res.applied_preset || presetId}（重启游戏后生效）`);
    await loadEngineIniStatus();
  } else {
    toast(`写入 Engine.ini 失败: ${res?.error || "请先确认上方游戏目录路径"}`, "err");
  }
}

async function unmountEngineIniTweaks() {
  const res = await apiPost("/api/v1/engine_ini/unmount", {});
  if (res && res.ok) {
    toast("已无损移除 Engine.ini 标记块，恢复原版画质配置");
    await loadEngineIniStatus();
  } else {
    toast(`卸载失败: ${res?.error || "unknown"}`, "err");
  }
}

// ============================================================================
// BOOTSTRAP HOOK
// ============================================================================
window.addEventListener("DOMContentLoaded", () => {
  setTimeout(() => {
    loadMemWatchlist();
    loadEngineIniStatus();
    renderLiveDpsChart();
  }, 350);
  window.addEventListener("resize", () => {
    if (V35_STATE.dpsHistory.length > 0) renderLiveDpsChart();
  });
});
