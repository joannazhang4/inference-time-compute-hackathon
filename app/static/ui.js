/* ============================================================================
   ui.js — icons, brand mark, illustration, shared chrome
   ========================================================================== */
window.App = window.App || {};

App.esc = function (s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
};
App.qs = (s, r) => (r || document).querySelector(s);
App.qsa = (s, r) => Array.from((r || document).querySelectorAll(s));

/* ---------------------------------------------------------------------------
   Icon set (24x24, stroke = currentColor)
   --------------------------------------------------------------------------- */
App._icons = {
  home: '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/>',
  flask: '<path d="M9 3h6"/><path d="M10 3v6.2L4.8 17.6A2 2 0 0 0 6.5 21h11a2 2 0 0 0 1.7-3.4L14 9.2V3"/><path d="M7.4 14.5h9.2"/>',
  microscope: '<path d="M7 21h10"/><path d="M9.5 21a6 6 0 0 0 6-6h-2"/><path d="M8 4.2l4 4-3.2 3.2-4-4z"/><path d="M11.2 7l1.8-1.8"/><path d="M9 13.2l-1.8 1.8"/>',
  clipboard: '<rect x="5" y="4" width="14" height="17" rx="2.5"/><path d="M9 4V3a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v1"/><path d="M8.5 13l2.2 2.2L15.5 10.5"/>',
  bell: '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/>',
  calendar: '<rect x="3" y="4.5" width="18" height="16" rx="2.5"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="8" y1="2.5" x2="8" y2="6"/><line x1="16" y1="2.5" x2="16" y2="6"/>',
  calendarPlus: '<rect x="3" y="4.5" width="18" height="16" rx="2.5"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="8" y1="2.5" x2="8" y2="6"/><line x1="16" y1="2.5" x2="16" y2="6"/><line x1="12" y1="12.2" x2="12" y2="17.2"/><line x1="9.5" y1="14.7" x2="14.5" y2="14.7"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  chart: '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="3" y1="20" x2="21" y2="20"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h3.6l2 2.4H19a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  message: '<path d="M21 11.5a8.4 8.4 0 0 1-9 8.3 9 9 0 0 1-3.6-.7L3 21l1.9-4.4A8.4 8.4 0 0 1 12 3.5a8.5 8.5 0 0 1 9 8z"/>',
  book: '<path d="M2 4h6.5A3.5 3.5 0 0 1 12 7.5V21a2.5 2.5 0 0 0-2.5-2.5H2z"/><path d="M22 4h-6.5A3.5 3.5 0 0 0 12 7.5V21a2.5 2.5 0 0 1 2.5-2.5H22z"/>',
  headset: '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="2.5" y="13.5" width="4" height="6.5" rx="1.8"/><rect x="17.5" y="13.5" width="4" height="6.5" rx="1.8"/><path d="M20 20a3 3 0 0 1-3 2.5h-3"/>',
  help: '<circle cx="12" cy="12" r="9.5"/><path d="M9.3 9.3a3 3 0 0 1 5.5 1c0 2-2.8 2.2-2.8 3.8"/><line x1="12" y1="17.4" x2="12" y2="17.4"/>',
  shield: '<path d="M12 3l7 3v5c0 4.5-3 7.7-7 9-4-1.3-7-4.5-7-9V6z"/><path d="M9 12l2.2 2.2L15 10.5"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.6 6.6 8.4 6 8.4-6"/>',
  lock: '<rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/>',
  eye: '<path d="M1.8 12S5 5.5 12 5.5 22.2 12 22.2 12 19 18.5 12 18.5 1.8 12 1.8 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff: '<path d="M9.9 4.8A10.6 10.6 0 0 1 12 4.5c7 0 10.2 7.5 10.2 7.5a18 18 0 0 1-3.3 4.3M6.6 6.6A18 18 0 0 0 1.8 12s3.2 6.5 10.2 6.5a10.4 10.4 0 0 0 4.3-.9"/><line x1="3" y1="3" x2="21" y2="21"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  chevDown: '<polyline points="6 9 12 15 18 9"/>',
  chevRight: '<polyline points="9 6 15 12 9 18"/>',
  chevLeft: '<polyline points="15 6 9 12 15 18"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  plus: '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
  search: '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.6" y2="16.6"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 9 12 4 17 9"/><line x1="12" y1="4" x2="12" y2="16"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 11 12 16 17 11"/><line x1="12" y1="4" x2="12" y2="16"/>',
  heart: '<path d="M20.8 5.6a5 5 0 0 0-7.1 0L12 7.3l-1.7-1.7a5 5 0 1 0-7.1 7.1L12 21l8.8-8.6a5 5 0 0 0 0-6.8z"/>',
  pencil: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  flag: '<path d="M4 22V4"/><path d="M4 4.5h13l-2 4 2 4H4"/>',
  pill: '<path d="M10.5 20.5 3.5 13.5a4.95 4.95 0 0 1 7-7l7 7a4.95 4.95 0 0 1-7 7z"/><line x1="8.3" y1="8.3" x2="15.7" y2="15.7"/>',
  clock: '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/>',
  pin: '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/>',
  x: '<line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
  refresh: '<polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.5 9a9 9 0 0 1 14.9-3.4L23 10M1 14l4.6 4.4A9 9 0 0 0 20.5 15"/>',
  alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h16.9a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13.5"/><line x1="12" y1="17.4" x2="12" y2="17.4"/>',
  info: '<circle cx="12" cy="12" r="9.5"/><line x1="12" y1="11" x2="12" y2="16.5"/><line x1="12" y1="7.6" x2="12" y2="7.6"/>',
  play: '<polygon points="7 4 20 12 7 20 7 4"/>',
  scale: '<path d="M12 3v18"/><path d="M5 7h14"/><path d="M7 7 4 13a3 3 0 0 0 6 0z"/><path d="M17 7l-3 6a3 3 0 0 0 6 0z"/><path d="M8 21h8"/>',
  sparkle: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
  fileText: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/><line x1="8.5" y1="13" x2="15.5" y2="13"/><line x1="8.5" y1="16.5" x2="13" y2="16.5"/>',
  send: '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
  phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.13 1 .4 1.9.74 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.34 1.8.6 2.8.74a2 2 0 0 1 1.7 2z"/>',
  menu: '<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>',
  leaf: '<path d="M11 20A7 7 0 0 1 4 13C4 7 11 3 20 3c0 9-4 16-9 17z"/><path d="M4 21c4-7 8-9 13-10"/>',
  lightbulb: '<path d="M9 18h6"/><path d="M10 21h4"/><path d="M8.5 14a5 5 0 1 1 7 0c-.8.7-1.3 1.3-1.5 2h-4c-.2-.7-.7-1.3-1.5-2z"/>'
};
App.icon = function (name, opts) {
  opts = opts || {};
  const inner = App._icons[name] || App._icons.info;
  const sz = opts.size || 24, sw = opts.sw || 1.8, cls = opts.cls ? ' class="' + opts.cls + '"' : "";
  return '<svg' + cls + ' width="' + sz + '" height="' + sz + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="' + sw + '" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + inner + '</svg>';
};

/* ---------------------------------------------------------------------------
   Brand mark — radial teardrop burst
   --------------------------------------------------------------------------- */
App.logoMark = function (size, onDark) {
  size = size || 36;
  const cx = 20, cy = 20;
  const petalCols = onDark
    ? ['#8E93FF', '#A9C7FF', '#6FC0F5', '#8E93FF', '#B8BCFF', '#6FC0F5', '#A9C7FF', '#8E93FF']
    : ['#5046E5', '#7C84F4', '#5DBDF0', '#5046E5', '#9AA0FB', '#5DBDF0', '#7C84F4', '#5046E5'];
  const center = onDark ? '#EAEEFF' : '#1B2240';
  let petals = '';
  for (let i = 0; i < 8; i++) {
    const a = i * 45;
    petals += '<path d="M0 0 C -2.9 -3.8 -2.9 -8.6 0 -10.6 C 2.9 -8.6 2.9 -3.8 0 0 Z" fill="' + petalCols[i] + '" transform="translate(' + cx + ' ' + cy + ') rotate(' + a + ')"/>';
  }
  return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 40 40" fill="none" aria-hidden="true">' +
    petals + '<circle cx="' + cx + '" cy="' + cy + '" r="3.4" fill="' + center + '"/></svg>';
};

/* ---------------------------------------------------------------------------
   Lab glassware illustration (reused on landing / auth / study info)
   --------------------------------------------------------------------------- */
App.illustration = function () {
  return `
<svg viewBox="0 0 340 250" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <ellipse cx="170" cy="222" rx="150" ry="16" fill="#D9D5F4" opacity=".55"/>
  <!-- leaves -->
  <g stroke="#8CC6A0" stroke-width="2.2" stroke-linecap="round" fill="#BFE3C9">
    <path d="M96 150c-22-6-34-26-34-50 26 2 44 18 44 44z"/>
    <path d="M62 100c20 6 32 22 34 42" fill="none"/>
    <path d="M250 132c20-8 30-28 28-52-24 4-40 22-40 46z"/>
    <path d="M278 84c-18 8-28 24-30 44" fill="none"/>
  </g>
  <!-- test-tube rack -->
  <g>
    <rect x="58" y="120" width="86" height="10" rx="4" fill="#B6AEF2"/>
    <rect x="58" y="196" width="86" height="12" rx="4" fill="#9C92EC"/>
    <g>
      <rect x="70" y="108" width="16" height="92" rx="8" fill="#EDEBFB" stroke="#C7C1F4" stroke-width="2"/>
      <rect x="70" y="150" width="16" height="50" rx="8" fill="#8E84EC"/>
      <rect x="93" y="108" width="16" height="92" rx="8" fill="#EDEBFB" stroke="#C7C1F4" stroke-width="2"/>
      <rect x="93" y="158" width="16" height="42" rx="8" fill="#A99EF0"/>
      <rect x="116" y="108" width="16" height="92" rx="8" fill="#EDEBFB" stroke="#C7C1F4" stroke-width="2"/>
      <rect x="116" y="142" width="16" height="58" rx="8" fill="#7A6FE6"/>
    </g>
  </g>
  <!-- erlenmeyer flask -->
  <g>
    <path d="M196 96h44v18l30 70a14 14 0 0 1-13 19h-78a14 14 0 0 1-13-19l30-70z" fill="#EDEBFB" stroke="#C7C1F4" stroke-width="2.4"/>
    <path d="M170 150h96l11 26a14 14 0 0 1-13 19h-92a14 14 0 0 1-13-19z" fill="#8E84EC"/>
    <circle cx="200" cy="178" r="5" fill="#fff" opacity=".7"/>
    <circle cx="224" cy="166" r="3.4" fill="#fff" opacity=".7"/>
    <circle cx="236" cy="184" r="4" fill="#fff" opacity=".6"/>
    <rect x="194" y="88" width="48" height="10" rx="5" fill="#B6AEF2"/>
  </g>
  <!-- small vial -->
  <g>
    <rect x="250" y="150" width="26" height="58" rx="9" fill="#EDEBFB" stroke="#C7C1F4" stroke-width="2"/>
    <rect x="250" y="176" width="26" height="32" rx="9" fill="#A99EF0"/>
    <rect x="253" y="142" width="20" height="10" rx="4" fill="#9C92EC"/>
  </g>
</svg>`;
};

/* ---------------------------------------------------------------------------
   Brand row (light wordmark) for landing/auth
   --------------------------------------------------------------------------- */
App.brandRow = function () {
  return '<div class="brand-row">' + App.logoMark(40, false) +
    '<div class="wm"><b>BetterAhead</b><span>CLINICAL RESEARCH</span></div></div>';
};

/* ---------------------------------------------------------------------------
   Nav configs
   --------------------------------------------------------------------------- */
App.coordNav = [
  { icon: "home", label: "Dashboard", to: "#/app" },
  { icon: "users", label: "Patients", to: "#/app/patients" },
  { icon: "flask", label: "Trials", to: "#/app/trials" },
  { icon: "clipboard", label: "Run Assessment", to: "#/app/assess" },
  { icon: "bell", label: "Reminders", to: "#/app/reminders" },
  { sep: true },
  { icon: "chart", label: "Reports", to: "#/app/reports" },
  { icon: "folder", label: "Documents", to: "#/app/documents" },
  { icon: "message", label: "Messages", to: "#/app/messages" }
];
App.patientNav = [
  { icon: "home", label: "Home", to: "#/portal" },
  { icon: "flask", label: "My Trial", to: "#/portal/trial" },
  { icon: "calendar", label: "Appointments", to: "#/portal/appointments" },
  { icon: "clipboard", label: "Tasks", to: "#/portal/tasks" },
  { icon: "message", label: "Messages", to: "#/portal/messages" },
  { icon: "folder", label: "Documents", to: "#/portal/documents" },
  { icon: "book", label: "Resources", to: "#/portal/resources" },
  { icon: "headset", label: "Support", to: "#/portal/support" }
];

/* ---------------------------------------------------------------------------
   Sidebar (role: 'coordinator' | 'patient')
   --------------------------------------------------------------------------- */
App.sidebar = function (role, active) {
  const nav = role === "coordinator" ? App.coordNav : App.patientNav;
  const liveCount = (role === "coordinator" && App._reminderBadge > 0)
    ? App._reminderBadge : 0;
  const items = nav.map(n => {
    if (n.sep) return '<div class="nav-sep"></div>';
    const on = n.to === active ? " active" : "";
    const badge = (n.to === "#/app/reminders" && liveCount > 0)
      ? '<span style="margin-left:auto;background:#ef4444;color:#fff;border-radius:99px;font-size:11px;font-weight:700;min-width:18px;height:18px;display:inline-flex;align-items:center;justify-content:center;padding:0 5px">' + liveCount + '</span>'
      : '';
    return '<a class="nav-item' + on + '" data-link="' + n.to + '">' + App.icon(n.icon, { size: 20 }) + '<span>' + n.label + '</span>' + badge + '</a>';
  }).join("");

  const person = role === "coordinator" ? App.data.coordinator : App.data.participant;
  const avatar = '<div class="avatar lg" style="background:' + App.colorFor(person.name) + '">' + App.esc(App.initials(person.name)) + '</div>';
  const sub = role === "coordinator" ? App.esc(person.role) : "Participant ID: " + App.esc(person.pid);

  const accountTo = role === "coordinator" ? "#/app/account" : "#/portal/account";
  const settingsTo = role === "coordinator" ? "#/app/settings" : "#/portal/settings";

  return '' +
    '<aside class="sidebar" id="sidebar">' +
      '<div class="brand">' + App.logoMark(38, true) +
        '<div class="wm"><b>BetterAhead</b><span>CLINICAL RESEARCH</span></div></div>' +
      '<nav class="nav">' + items + '</nav>' +
      '<div class="spacer"></div>' +
      '<div class="profile">' +
        '<div class="profile-menu">' +
          '<a data-link="' + accountTo + '">' + App.icon("user", { size: 18 }) + 'My account</a>' +
          '<a data-link="' + settingsTo + '">' + App.icon("settings", { size: 18 }) + 'Settings</a>' +
          '<div class="sep"></div>' +
          '<a data-link="#/">' + App.icon("logout", { size: 18 }) + 'Log out</a>' +
        '</div>' +
        '<div class="who" tabindex="0">' + avatar +
          '<div class="meta"><b>' + App.esc(person.name) + '</b><span>' + sub + '</span></div>' +
          '<span class="chev">' + App.icon("chevDown", { size: 18 }) + '</span>' +
        '</div>' +
        '<div class="logout" data-link="#/">' + App.icon("logout", { size: 19 }) + '<span>Log out</span></div>' +
      '</div>' +
    '</aside>';
};

/* ---------------------------------------------------------------------------
   Topbar (greeting + notifications + help)
   --------------------------------------------------------------------------- */
App.topbar = function (role, title, subtitle) {
  const list = role === "coordinator" ? App.data.coordAnnouncements : App.data.patientAnnouncements;
  const readState = App.getNotifState(role);
  const count = readState.filter(Boolean).length;
  const items = list.map((a, i) => {
    const unread = readState[i];
    return '<div class="np-item' + (unread ? " unread" : "") + '" data-notif-idx="' + i + '" style="cursor:pointer">' +
      '<div class="np-ic ' + a.type + '">' + App.icon(a.type === "success" ? "check" : a.type === "alert" ? "alert" : a.type === "warn" ? "clock" : "info", { size: 18 }) + '</div>' +
      '<div class="np-body"><b>' + App.esc(a.title) + '</b><p>' + App.esc(a.body) + '</p><div class="np-time">' + App.esc(a.time) + '</div></div>' +
      (unread ? '<span class="np-unread-dot"></span>' : "") +
      '</div>';
  }).join("");

  const bubble = count ? '<span class="nbubble">' + count + '</span>' : "";
  const greet = title ? '<div class="greet"><h1>' + App.esc(title) + '</h1>' + (subtitle ? '<p>' + App.esc(subtitle) + '</p>' : '') + '</div>' : '';

  const helpBtn = role === "patient"
    ? '<button class="icon-btn" id="helpFaqBtn">' + App.icon("help", { size: 22 }) + '<span>Help</span></button>'
    : '<button class="icon-btn" id="helpFaqBtn">' + App.icon("help", { size: 22 }) + '<span>Help</span></button>';

  return '' +
    '<header class="topbar">' +
      '<div style="display:flex;align-items:flex-start;gap:14px">' +
        '<button class="menu-btn" id="menuBtn" aria-label="Open menu">' + App.icon("menu", { size: 22 }) + '</button>' +
        greet +
      '</div>' +
      '<div class="tools">' +
        '<div class="pop-anchor" id="notifAnchor">' +
          '<button class="icon-btn" id="notifBtn" aria-haspopup="true">' + App.icon("bell", { size: 22 }) + bubble + '<span>Notifications</span></button>' +
          '<div class="notif-pop" id="notifPop" role="dialog" aria-label="Announcements">' +
            '<div class="np-hd"><b>Announcements</b><span class="link" id="notifMarkAll">Mark all read</span></div>' +
            '<div class="np-list">' + (items || '<div class="empty">You\'re all caught up.</div>') + '</div>' +
            '<div class="np-ft"><span class="muted" style="font-size:13px">That\'s everything for now</span></div>' +
          '</div>' +
        '</div>' +
        helpBtn +
      '</div>' +
    '</header>';
};

/* ---------------------------------------------------------------------------
   Modal helper
   --------------------------------------------------------------------------- */
App.modal = function (html) {
  let bd = document.getElementById("modalBackdrop");
  if (!bd) { bd = document.createElement("div"); bd.id = "modalBackdrop"; document.body.appendChild(bd); }
  bd.className = "modal-backdrop";
  bd.innerHTML = '<div class="modal" id="modalBox">' + html + '</div>';
  bd.addEventListener("click", e => { if (e.target === bd) App.closeModal(); }, { once: false });
  bd.style.display = "flex";
};

App.closeModal = function () {
  const bd = document.getElementById("modalBackdrop");
  if (bd) bd.style.display = "none";
};

App._faqData = [
  { q: "How do I take my study medication?", a: "Follow the instructions provided in your Medication Guide. Take the medication at the same time each day with a full glass of water unless directed otherwise. If you miss a dose, contact your study coordinator." },
  { q: "What should I do if I experience side effects?", a: "Report any side effects using the 'Report Any Side Effects' task in your Tasks tab. For urgent symptoms, contact the study team directly via the Support tab or call (617) 555-0100." },
  { q: "How do I reschedule an appointment?", a: "Message the Scheduling Team through the Messages tab, or call the study line at (617) 555-0100, Monday–Friday 8am–6pm." },
  { q: "Where can I find my lab results?", a: "Lab results are shared in your Documents tab once they are ready. You will also receive a notification when new results are available." },
  { q: "Who do I contact in an emergency?", a: "For medical emergencies, call 911 immediately. For non-emergency study concerns, reach the study team via the Support tab or at (617) 555-0100." },
  { q: "How is my personal information protected?", a: "Your information is protected under strict HIPAA-compliant privacy and security measures. We never share your identifiable data without your consent. See the Resources tab for full details." }
];

App._faqDataCoord = [
  { q: "How do I run an eligibility assessment for a patient?", a: "Go to the Run Assessment tab, select a patient and a trial from the dropdowns, then click Run Assessment. The 2-agent pipeline will evaluate eligibility and return a composite score, pipeline reasoning across 4 steps, and a recommended action." },
  { q: "What do the assessment outcomes mean?", a: "Proceed with recruitment: the patient is eligible — contact them to begin consent. Coordinator review: the score is borderline or flags are present — use the Accept/Reject buttons to make the final call. Follow-up: the patient may qualify after a specific interval. Disqualified: the patient does not meet criteria at this time." },
  { q: "How is the composite eligibility score calculated?", a: "The score is a weighted average across seven dimensions: diagnosis match (30%), exclusion check (25%), age eligibility (15%), medications (10%), labs & vitals (10%), allergies (5%), and social history (5%). A patient is eligible only if the composite is ≥ 75 and the exclusion check is ≥ 70." },
  { q: "What should I do when a case is flagged for coordinator review?", a: "Read the Agent 2 Final Verdict section for clinical reasoning and coordinator notes. Review the score grid for dimension-level detail. Then use the Accept or Reject button at the bottom of the assessment card to record your decision. Your choice is logged and the status updates immediately." },
  { q: "How do I add a new patient to the system?", a: "Upload the patient's PDF medical record from the Documents tab or via the CLI. The system uses Docling to extract structured data automatically. Once processed, the patient appears in the Patients tab and is available for assessment." },
  { q: "Why does a patient's assessment show 'demo' data instead of real results?", a: "If a patient was not loaded from the database (e.g. their ID is missing), the system uses deterministic demo data so you can still explore the interface. Load the patient from a PDF first — then run the assessment — to get real pipeline output." },
  { q: "How do reminders work?", a: "Reminders are auto-created when an assessment recommends a follow-up. They appear in the Reminders tab grouped by due date. You can also check the Dashboard for items due today. Overdue reminders are highlighted in red." },
  { q: "Can I re-run an assessment after new records are uploaded?", a: "Yes. In the Run Assessment tab, check the 'Force re-run' checkbox before clicking Run Assessment. This bypasses the cached result and runs the full 2-agent pipeline fresh against the latest patient data." },
  { q: "How do I message a patient?", a: "Go to the Messages tab and click New Message. Select the patient from the dropdown (all enrolled patients are listed), type your message, and click Send. You can also reply to existing threads by clicking any conversation in the list." },
  { q: "Who do I contact if I encounter a technical issue?", a: "Use the Messages tab to contact your site administrator, or email support at support@betterahead.io. For urgent system issues affecting patient safety, call the 24/7 helpline at (617) 555-0200." }
];

App.showFaq = function (role) {
  const data = role === "coordinator" ? App._faqDataCoord : App._faqData;
  const items = data.map((f, i) =>
    '<div class="faq-item" data-faq="' + i + '">' +
    '<div class="faq-q">' + App.esc(f.q) + '<span class="faq-chev">' + App.icon("chevDown", { size: 16 }) + '</span></div>' +
    '<div class="faq-a">' + App.esc(f.a) + '</div>' +
    '</div>'
  ).join("");

  App.modal(
    '<div class="modal-hd"><h3>' + App.icon("help", { size: 20 }) + ' Frequently Asked Questions</h3>' +
    '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", { size: 16 }) + '</button></div>' +
    '<div class="modal-body">' + items + '</div>'
  );

  document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
  document.querySelectorAll("[data-faq]").forEach(el => {
    el.addEventListener("click", () => el.classList.toggle("open"));
  });
};

/* shell wrapper combining sidebar + main column */
App.shell = function (role, active, title, subtitle, pageHtml) {
  return '<div class="shell">' + App.sidebar(role, active) +
    '<div class="main">' + App.topbar(role, title, subtitle) +
    '<div class="page">' + pageHtml + '</div></div></div>' +
    '<div class="scrim" id="scrim"></div>';
};

/* ---------------------------------------------------------------------------
   Toast
   --------------------------------------------------------------------------- */
App.toast = function (msg, type) {
  let el = document.getElementById("toast");
  if (!el) { el = document.createElement("div"); el.id = "toast"; document.body.appendChild(el); }
  const ic = type === "success" ? App.icon("check", { size: 18 }) : type === "error" ? App.icon("alert", { size: 18 }) : App.icon("info", { size: 18 });
  el.innerHTML = ic + "<span>" + App.esc(msg) + "</span>";
  el.classList.add("show");
  clearTimeout(App._toastT);
  App._toastT = setTimeout(() => el.classList.remove("show"), 3200);
};

/* ---------------------------------------------------------------------------
   Wire up shared chrome after each portal render
   --------------------------------------------------------------------------- */
App.wireChrome = function (role) {
  // delegated link navigation
  App.qsa("[data-link]").forEach(el => {
    el.addEventListener("click", e => { e.preventDefault(); App.go(el.getAttribute("data-link")); });
  });

  // notifications popover
  const btn = document.getElementById("notifBtn");
  const pop = document.getElementById("notifPop");
  if (btn && pop) {
    btn.addEventListener("click", e => {
      e.stopPropagation();
      pop.classList.toggle("open");
    });
    document.addEventListener("click", e => {
      if (!pop.contains(e.target) && e.target !== btn && !btn.contains(e.target)) pop.classList.remove("open");
    });
    const markAll = document.getElementById("notifMarkAll");
    if (markAll) markAll.addEventListener("click", () => {
      App.markNotifRead(role);
      App.qsa("#notifPop .np-item").forEach(it => { it.classList.remove("unread"); const d = App.qs(".np-unread-dot", it); if (d) d.remove(); });
      const b = App.qs("#notifBtn .nbubble"); if (b) b.remove();
      App.toast("All announcements marked as read", "success");
    });

    // per-item read on click
    App.qsa("#notifPop .np-item[data-notif-idx]").forEach(item => {
      item.addEventListener("click", () => {
        const idx = parseInt(item.getAttribute("data-notif-idx"), 10);
        if (item.classList.contains("unread")) {
          App.markOneNotifRead(role, idx);
          item.classList.remove("unread");
          const dot = App.qs(".np-unread-dot", item);
          if (dot) dot.remove();
          const bubble = App.qs("#notifBtn .nbubble");
          if (bubble) {
            const newCount = App.unreadCount(role);
            if (newCount > 0) bubble.textContent = newCount;
            else bubble.remove();
          }
        }
      });
    });
  }

  // FAQ help button
  const faqBtn = document.getElementById("helpFaqBtn");
  if (faqBtn) faqBtn.addEventListener("click", () => App.showFaq(role));

  // mobile menu
  const menuBtn = document.getElementById("menuBtn");
  const sidebar = document.getElementById("sidebar");
  const scrim = document.getElementById("scrim");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => { sidebar.classList.add("open"); scrim && scrim.classList.add("show"); });
    if (scrim) scrim.addEventListener("click", () => { sidebar.classList.remove("open"); scrim.classList.remove("show"); });
    App.qsa("#sidebar [data-link]").forEach(a => a.addEventListener("click", () => { sidebar.classList.remove("open"); scrim && scrim.classList.remove("show"); }));
  }
};
