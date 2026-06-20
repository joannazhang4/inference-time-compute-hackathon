/* ============================================================================
   app.js — hash router, shared helpers, bootstrap
   Loaded last; all other files have registered their renderers on App.
   ========================================================================== */
window.App = window.App || {};

/* mount helper (also defined in landing.js; keep a safe fallback) */
App._set = App._set || function (html) { App.qs("#app").innerHTML = html; window.scrollTo(0, 0); };

/* ---- API helper (graceful: throws on failure so callers can fall back) ---- */
App.api = async function (path, opts) {
  const res = await fetch(path, opts || {});
  if (!res.ok) throw new Error("HTTP " + res.status);
  const ct = res.headers.get("content-type") || "";
  return ct.includes("application/json") ? res.json() : res.text();
};

/* ---- status / priority badge ---- */
App.statusBadge = function (s) {
  if (s == null || s === "—" || s === "") return '<span class="badge badge-gray">—</span>';
  const map = {
    Active: "badge-green", Setup: "badge-gray", Screening: "badge-amber",
    Enrolled: "badge-blue", Completed: "badge-violet",
    High: "badge-red", Medium: "badge-amber", Low: "badge-blue"
  };
  return '<span class="badge ' + (map[s] || "badge-gray") + '">' + App.esc(s) + '</span>';
};

/* ---- assessment action → label + tone ---- */
App.actionMeta = function (type) {
  const m = {
    proceed_recruitment: { cls: "badge-green", label: "Proceed with recruitment" },
    coordinator_review: { cls: "badge-amber", label: "Coordinator review" },
    follow_up_weeks: { cls: "badge-blue", label: "Schedule follow-up" },
    disqualified: { cls: "badge-red", label: "Disqualified" }
  };
  return m[type] || { cls: "badge-gray", label: type ? String(type).replace(/_/g, " ") : "Review" };
};

/* ---- navigation ---- */
App.go = function (hash) {
  if (!hash) hash = "#/";
  if (location.hash === hash) App.route();
  else location.hash = hash;
};

/* ---- router ---- */
App.route = function () {
  const raw = (location.hash || "#/").replace(/^#/, "");          // e.g. /app/patients/MRN-1
  const parts = raw.split("/").filter(Boolean);                    // ["app","patients","MRN-1"]
  const p0 = parts[0], p1 = parts[1], p2 = parts[2];

  try {
    // public
    if (!p0) return App.renderLanding();
    if (p0 === "signin") return App.renderSignin();
    if (p0 === "signup") return p1 === "2" ? App.renderSignup2() : App.renderSignup();
    if (p0 === "participants") return App.renderParticipants();
    if (p0 === "researchers") return App.renderResearchers();
    if (p0 === "about") return App.renderAbout();
    if (p0 === "resources") return App.renderPublicResources();
    if (p0 === "contact") return App.renderContact();
    if (p0 === "terms") { history.back(); return App.showTermsModal(); }
    if (p0 === "privacy") { history.back(); return App.showPrivacyModal(); }

    // coordinator portal
    if (p0 === "app") {
      if (!p1) return App.renderCoordDashboard();
      if (p1 === "patients") return p2 === "urgent" ? App.renderCoordPatients({ urgent: true }) : p2 ? App.renderCoordPatientDetail(p2) : App.renderCoordPatients();
      if (p1 === "trials") return App.renderCoordTrials();
      if (p1 === "assess") return App.renderCoordAssess();
      if (p1 === "reminders") return App.renderCoordReminders();
      if (p1 === "reports") return App.renderCoordReports();
      if (p1 === "documents") return App.renderCoordDocuments();
      if (p1 === "messages") return App.renderCoordMessages();
      if (p1 === "settings") return App.renderCoordSettings();
      if (p1 === "account") return App.renderCoordAccount();
      return App.renderCoordDashboard();
    }

    // patient portal
    if (p0 === "portal") {
      if (!p1) return App.renderPatientHome();
      if (p1 === "trial") return App.renderPatientTrial();
      if (p1 === "appointments") return App.renderPatientAppointments();
      if (p1 === "tasks") return App.renderPatientTasks();
      if (p1 === "messages") return App.renderPatientMessages();
      if (p1 === "documents") return App.renderPatientDocuments();
      if (p1 === "resources") return App.renderPatientResources();
      if (p1 === "support") return App.renderPatientSupport();
      if (p1 === "settings") return App.renderPatientSettings();
      if (p1 === "account") return App.renderPatientAccount();
      return App.renderPatientHome();
    }

    return App.renderLanding();
  } catch (err) {
    console.error("Route error:", err);
    App.qs("#app").innerHTML = '<div class="placeholder" style="min-height:60vh">' + App.icon("alert") +
      '<p>Something went wrong rendering this page.</p>' +
      '<button class="btn btn-primary" style="margin-top:14px" onclick="App.go(\'#/\')">Back to home</button></div>';
  }
};

/* ---- boot ---- */
window.addEventListener("hashchange", App.route);
document.addEventListener("DOMContentLoaded", function () {
  App.loadCurrentUser();
  if (!location.hash) location.hash = "#/";
  App.route();
});
