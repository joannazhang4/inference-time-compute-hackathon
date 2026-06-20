/* ============================================================================
   data.js — sample data + persistent state
   Everything lives on the global `App` namespace.
   ========================================================================== */
window.App = window.App || {};

/* ---- tiny persistent store (localStorage w/ in-memory fallback) ---------- */
App.store = (function () {
  let mem = {};
  const ok = (() => { try { const k = "__t"; localStorage.setItem(k, "1"); localStorage.removeItem(k); return true; } catch (e) { return false; } })();
  return {
    get(key, fallback) {
      try {
        const raw = ok ? localStorage.getItem(key) : mem[key];
        return raw == null ? fallback : JSON.parse(raw);
      } catch (e) { return fallback; }
    },
    set(key, val) {
      try { const s = JSON.stringify(val); ok ? localStorage.setItem(key, s) : (mem[key] = s); } catch (e) { mem[key] = JSON.stringify(val); }
    }
  };
})();

/* ---- avatar palette ------------------------------------------------------ */
App.avatarColors = ["#6366F1", "#0E9488", "#DB2777", "#D97706", "#2563EB", "#7C3AED", "#059669", "#E11D48", "#0891B2", "#9333EA"];
App.colorFor = function (seed) {
  let h = 0; for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  return App.avatarColors[h % App.avatarColors.length];
};
App.initials = function (name) {
  const p = String(name).trim().split(/\s+/);
  return ((p[0] || "")[0] || "") + ((p[1] || "")[0] || "");
};

/* ==========================================================================
   COORDINATOR sample data (matches the dashboard mockup)
   ========================================================================== */
App.data = {
  coordinator: { name: "Emily Carter", role: "Study Coordinator", photo: "" },
  participant: { name: "Jessica Taylor", pid: "102938", photo: "" },

  coordStats: [
    { icon: "users", num: "128", label: "Total Patients", link: "View all patients", to: "#/app/patients" },
    { icon: "flask", num: "5", label: "Active Trials", link: "View all trials", to: "#/app/trials" },
    { icon: "clipboard", num: "18", label: "Assessments Due", link: "Run assessments", to: "#/app/assess" },
    { icon: "bell", num: "12", label: "Upcoming Reminders", link: "View reminders", to: "#/app/reminders" }
  ],

  trials: [
    { code: "BTA-101", phase: "Phase 2", title: "BTA-101 in Moderate Rheumatoid Arthritis", status: "Active", enrolled: 62, target: 120, sponsor: "BetterAhead Therapeutics", conditions: ["Rheumatoid Arthritis"] },
    { code: "CARD-201", phase: "Phase 3", title: "CARD-201 for Chronic Heart Failure", status: "Active", enrolled: 34, target: 100, sponsor: "CardioNova", conditions: ["Heart Failure"] },
    { code: "NEU-301", phase: "Phase 1", title: "NEU-301 Safety Study in Early Parkinson's", status: "Active", enrolled: 18, target: 60, sponsor: "NeuroPath Bio", conditions: ["Parkinson's Disease"] },
    { code: "IMM-402", phase: "Phase 2", title: "IMM-402 in Relapsed Lymphoma", status: "Active", enrolled: 9, target: 80, sponsor: "Immuna", conditions: ["Lymphoma"] },
    { code: "ONC-501", phase: "Phase 1", title: "ONC-501 Dose-Escalation in Solid Tumors", status: "Setup", enrolled: 5, target: 40, sponsor: "OncoReach", conditions: ["Solid Tumors"] }
  ],

  assessmentsDue: [
    { name: "John Smith", trial: "BTA-101 Phase 2", type: "Baseline Assessment", due: "Due today", tone: "red" },
    { name: "Maria Rodriguez", trial: "BTA-101 Phase 2", type: "Week 4 Assessment", due: "Due tomorrow", tone: "red" },
    { name: "David Wilson", trial: "CARD-201 Phase 3", type: "Week 12 Assessment", due: "Due in 2 days", tone: "red" },
    { name: "Aisha Lee", trial: "NEU-301 Phase 1", type: "Safety Follow-up", due: "Due in 3 days", tone: "red" }
  ],

  coordReminders: [
    { icon: "pill", title: "Medication Reminder", who: "John Smith", t1: "Today", t2: "9:00 AM" },
    { icon: "calendar", title: "Visit Reminder", who: "Maria Rodriguez", t1: "Tomorrow", t2: "10:00 AM" },
    { icon: "bell", title: "PRO Survey", who: "David Wilson", t1: "May 16", t2: "9:00 AM" },
    { icon: "calendar", title: "Lab Reminder", who: "Aisha Lee", t1: "May 17", t2: "11:00 AM" }
  ],

  urgent: [
    { name: "Robert Brown", trial: "ONC-501 Phase 1", condition: "Grade 3 Neutropenia", updated: "May 14, 2024", priority: "High", action: "Follow up today" },
    { name: "Sarah Lee", trial: "IMM-402 Phase 2", condition: "Severe Infusion Reaction", updated: "May 13, 2024", priority: "High", action: "Review labs" },
    { name: "James Miller", trial: "CARD-201 Phase 3", condition: "Acute Heart Failure", updated: "May 13, 2024", priority: "High", action: "Physician review" },
    { name: "Emily White", trial: "BTA-101 Phase 2", condition: "Severe Hypertension", updated: "May 12, 2024", priority: "Medium", action: "Monitor closely" }
  ],

  /* fuller patient roster for the coordinator Patients tab (fallback when API is offline) */
  patients: [
    { mrn: "MRN-10293", name: "John Smith", age: 54, gender: "Male", trial: "BTA-101 Phase 2", condition: "Rheumatoid Arthritis", status: "Enrolled", priority: "—", updated: "May 12, 2024", phone: "(617) 555-0142", email: "john.smith@email.com" },
    { mrn: "MRN-10318", name: "Maria Rodriguez", age: 47, gender: "Female", trial: "BTA-101 Phase 2", condition: "Rheumatoid Arthritis", status: "Active", priority: "—", updated: "May 12, 2024", phone: "(617) 555-0188", email: "m.rodriguez@email.com" },
    { mrn: "MRN-10357", name: "David Wilson", age: 61, gender: "Male", trial: "CARD-201 Phase 3", condition: "Chronic Heart Failure", status: "Active", priority: "—", updated: "May 11, 2024", phone: "(617) 555-0173", email: "d.wilson@email.com" },
    { mrn: "MRN-10402", name: "Aisha Lee", age: 58, gender: "Female", trial: "NEU-301 Phase 1", condition: "Early Parkinson's", status: "Active", priority: "—", updated: "May 11, 2024", phone: "(617) 555-0119", email: "aisha.lee@email.com" },
    { mrn: "MRN-10477", name: "Robert Brown", age: 66, gender: "Male", trial: "ONC-501 Phase 1", condition: "Grade 3 Neutropenia", status: "Active", priority: "High", updated: "May 14, 2024", phone: "(617) 555-0150", email: "r.brown@email.com" },
    { mrn: "MRN-10489", name: "Sarah Lee", age: 43, gender: "Female", trial: "IMM-402 Phase 2", condition: "Severe Infusion Reaction", status: "Active", priority: "High", updated: "May 13, 2024", phone: "(617) 555-0166", email: "sarah.lee@email.com" },
    { mrn: "MRN-10510", name: "James Miller", age: 70, gender: "Male", trial: "CARD-201 Phase 3", condition: "Acute Heart Failure", status: "Active", priority: "High", updated: "May 13, 2024", phone: "(617) 555-0134", email: "j.miller@email.com" },
    { mrn: "MRN-10533", name: "Emily White", age: 52, gender: "Female", trial: "BTA-101 Phase 2", condition: "Severe Hypertension", status: "Active", priority: "Medium", updated: "May 12, 2024", phone: "(617) 555-0177", email: "e.white@email.com" },
    { mrn: "MRN-10561", name: "Daniel Garcia", age: 49, gender: "Male", trial: "BTA-101 Phase 2", condition: "Rheumatoid Arthritis", status: "Screening", priority: "—", updated: "May 10, 2024", phone: "(617) 555-0102", email: "d.garcia@email.com" },
    { mrn: "MRN-10588", name: "Priya Patel", age: 38, gender: "Female", trial: "NEU-301 Phase 1", condition: "Early Parkinson's", status: "Screening", priority: "—", updated: "May 09, 2024", phone: "(617) 555-0190", email: "p.patel@email.com" },
    { mrn: "MRN-10604", name: "Michael Nguyen", age: 57, gender: "Male", trial: "IMM-402 Phase 2", condition: "Relapsed Lymphoma", status: "Enrolled", priority: "—", updated: "May 09, 2024", phone: "(617) 555-0145", email: "m.nguyen@email.com" },
    { mrn: "MRN-10622", name: "Olivia Martin", age: 45, gender: "Female", trial: "CARD-201 Phase 3", condition: "Chronic Heart Failure", status: "Active", priority: "—", updated: "May 08, 2024", phone: "(617) 555-0128", email: "o.martin@email.com" },
    { mrn: "MRN-10650", name: "William Davis", age: 63, gender: "Male", trial: "ONC-501 Phase 1", condition: "Solid Tumor", status: "Screening", priority: "—", updated: "May 08, 2024", phone: "(617) 555-0111", email: "w.davis@email.com" },
    { mrn: "MRN-10671", name: "Sophia Kim", age: 41, gender: "Female", trial: "BTA-101 Phase 2", condition: "Rheumatoid Arthritis", status: "Completed", priority: "—", updated: "May 06, 2024", phone: "(617) 555-0159", email: "s.kim@email.com" }
  ],

  coordAnnouncements: [
    { type: "alert", title: "New patient assigned", body: "Robert Brown was assigned to ONC-501 Phase 1 and is flagged high priority.", time: "10 minutes ago", unread: true },
    { type: "info", title: "Assessment overdue", body: "John Smith's Baseline Assessment for BTA-101 Phase 2 is due today.", time: "1 hour ago", unread: true },
    { type: "info", title: "Protocol amendment", body: "CARD-201 Phase 3 protocol v2.1 is now active. Please review the updated eligibility criteria.", time: "Yesterday", unread: true },
    { type: "success", title: "Enrollment milestone", body: "BTA-101 Phase 2 has reached 50% of its enrollment target.", time: "2 days ago", unread: false }
  ],

  /* ========================================================================
     PARTICIPANT (patient) sample data
     ====================================================================== */
  trialSteps: [
    { name: "Screening", date: "Apr 10", state: "done", icon: "check" },
    { name: "Baseline", date: "Apr 17", state: "done", icon: "check" },
    { name: "Treatment Period", date: "Week 4 of 24", state: "active", icon: "flask" },
    { name: "Follow-up", date: "Upcoming", state: "todo", icon: "pencil" },
    { name: "Study Complete", date: "Upcoming", state: "todo", icon: "flag" }
  ],

  nextAppointment: {
    date: "May 15, 2024 at 10:00 AM", type: "Study Visit – Week 6",
    place: "BetterAhead Research Center", address: "123 Innovation Drive, Boston, MA"
  },

  patientTasks: [
    { icon: "pencil", tone: "green", title: "Complete Weekly Health Survey", due: "Due May 12, 2024" },
    { icon: "pill", tone: "blue", title: "Record Medication", due: "Due May 13, 2024" },
    { icon: "heart", tone: "violet", title: "Report Any Side Effects", due: "As needed" }
  ],

  patientMessages: [
    { from: "Research Coordinator", initials: "RC", color: "#6366F1", time: "Yesterday", text: "Thank you for completing your survey!", unread: true },
    { from: "Dr. Anderson", initials: "DA", color: "#0E9488", time: "May 8", text: "Your recent lab results are normal. Let us know if you have any questions.", unread: false }
  ],

  studyInfo: "Phase 2 study evaluating the safety and efficacy of BTA-101 in adults with moderate rheumatoid arthritis.",

  patientAppointments: [
    { date: "May 15, 2024", time: "10:00 AM", type: "Study Visit – Week 6", place: "BetterAhead Research Center", status: "Upcoming" },
    { date: "May 29, 2024", time: "10:00 AM", type: "Study Visit – Week 8", place: "BetterAhead Research Center", status: "Upcoming" },
    { date: "Apr 17, 2024", time: "9:30 AM", type: "Baseline Visit", place: "BetterAhead Research Center", status: "Completed" },
    { date: "Apr 10, 2024", time: "11:00 AM", type: "Screening Visit", place: "BetterAhead Research Center", status: "Completed" }
  ],

  patientResources: [
    { icon: "book", title: "About Your Study", desc: "Understand the goals, phases, and what to expect during BTA-101." },
    { icon: "pill", title: "Medication Guide", desc: "How and when to take your study medication, plus storage tips." },
    { icon: "heart", title: "Managing Side Effects", desc: "Common side effects and when to contact your study team." },
    { icon: "shield", title: "Your Rights & Privacy", desc: "How your health information is protected throughout the trial." },
    { icon: "calendar", title: "Visit Schedule", desc: "A full overview of upcoming study visits and assessments." },
    { icon: "headset", title: "Get Support", desc: "Reach a coordinator any time you have a question or concern." }
  ],

  patientAnnouncements: [
    { type: "success", title: "Lab results ready", body: "Your recent lab results are now available in the Documents tab.", time: "2 hours ago", unread: true },
    { type: "info", title: "Upcoming appointment", body: "Reminder: Study Visit – Week 6 on May 15 at 10:00 AM at BetterAhead Research Center.", time: "Yesterday", unread: true },
    { type: "info", title: "New message", body: "Your Research Coordinator sent you a message.", time: "Yesterday", unread: false },
    { type: "warn", title: "Task due soon", body: "Complete your Weekly Health Survey by May 12.", time: "2 days ago", unread: false }
  ]
};

/* ==========================================================================
   Documents checklist — what coordinators want from the patient.
   Ordered list; state persists in the store.
   ========================================================================== */
App.defaultDocs = [
  { id: "consent", title: "Signed Informed Consent Form", desc: "The most recent consent form, signed and dated.", required: true, status: "completed", date: "Submitted Apr 9, 2024" },
  { id: "photoid", title: "Government-issued Photo ID", desc: "Driver's license or passport for identity verification.", required: true, status: "completed", date: "Submitted Apr 9, 2024" },
  { id: "history", title: "Medical History Summary", desc: "Past conditions, surgeries, and hospitalizations.", required: true, status: "completed", date: "Submitted Apr 10, 2024" },
  { id: "emergency", title: "Emergency Contact Form", desc: "A contact we can reach in case of an emergency.", required: true, status: "completed", date: "Submitted Apr 10, 2024" },
  { id: "insurance", title: "Insurance Information", desc: "Front and back of your insurance card.", required: true, status: "pending", date: "" },
  { id: "meds", title: "Current Medication List", desc: "All medications and supplements you take regularly.", required: true, status: "pending", date: "" },
  { id: "labs", title: "Recent Lab Results", desc: "Bloodwork from within the last 30 days, if available.", required: true, status: "pending", date: "" },
  { id: "referral", title: "Primary Care Physician Referral", desc: "Optional — helpful for coordinating your care.", required: false, status: "pending", date: "" }
];

App.getDocs = function () {
  const saved = App.store.get("ba_docs", null);
  if (!saved) return App.defaultDocs.map(d => ({ ...d }));
  // merge saved status onto the canonical list so titles/desc stay current
  return App.defaultDocs.map(d => {
    const s = saved.find(x => x.id === d.id);
    return s ? { ...d, status: s.status, date: s.date } : { ...d };
  });
};
App.saveDocs = function (docs) {
  App.store.set("ba_docs", docs.map(d => ({ id: d.id, status: d.status, date: d.date })));
};

/* ==========================================================================
   Settings (patient) — persisted
   ========================================================================== */
App.defaultSettings = {
  notifications: true,        // master in-app notifications
  email: true,                // email notifications
  sms: false,                 // text-to-remind
  phone: "",                  // SMS phone number
  smsTime: "08:00",           // daily reminder time
  appointmentReminders: true,
  taskReminders: true
};
App.getSettings = function () { return { ...App.defaultSettings, ...App.store.get("ba_settings", {}) }; };
App.saveSettings = function (s) { App.store.set("ba_settings", s); };

/* read-state for notification bubbles, persisted per role */
App.getNotifState = function (role) {
  const def = (role === "coordinator" ? App.data.coordAnnouncements : App.data.patientAnnouncements).map(a => a.unread);
  return App.store.get("ba_notif_" + role, def);
};
App.markNotifRead = function (role) {
  const list = (role === "coordinator" ? App.data.coordAnnouncements : App.data.patientAnnouncements).map(() => false);
  App.store.set("ba_notif_" + role, list);
};
App.markOneNotifRead = function (role, index) {
  const state = App.getNotifState(role);
  state[index] = false;
  App.store.set("ba_notif_" + role, state);
};
App.unreadCount = function (role) { return App.getNotifState(role).filter(Boolean).length; };

/* task completion state */
App.getDoneTasks = function () { return App.store.get("ba_tasks_done", []); };
App.markTaskDone = function (idx) {
  const d = App.getDoneTasks();
  if (!d.includes(idx)) { d.push(idx); App.store.set("ba_tasks_done", d); }
};

/* calendar add state */
App.getCalAdded = function () { return App.store.get("ba_cal_added", []); };
App.addToCalendar = function (date) {
  const d = App.getCalAdded();
  if (!d.includes(date)) { d.push(date); App.store.set("ba_cal_added", d); }
};

/* reminder action state */
App.getRemindersDone = function () { return App.store.get("ba_rem_done", {}); };
App.markReminderDone = function (id, act) {
  const d = App.getRemindersDone();
  d[id] = act;
  App.store.set("ba_rem_done", d);
};

/* registered accounts (for sign-in validation) */
App.registerEmail = function (email) {
  const list = App.store.get("ba_registered", []);
  const e = email.trim().toLowerCase();
  if (!list.includes(e)) { list.push(e); App.store.set("ba_registered", list); }
};
App.isRegistered = function (email) {
  const list = App.store.get("ba_registered", []);
  return list.includes(email.trim().toLowerCase());
};

/* current logged-in user */
App.saveCurrentUser = function (info) { App.store.set("ba_user", info); };
App.getCurrentUser = function () { return App.store.get("ba_user", null); };
App.loadCurrentUser = function () {
  const u = App.getCurrentUser();
  if (!u) return;
  if (u.role === "coordinator" || u.role === "coord") {
    if (u.name) App.data.coordinator.name = u.name;
    if (u.jobPosition) App.data.coordinator.role = u.jobPosition;
    if (u.company) App.data.coordinator.company = u.company;
  } else {
    if (u.name) App.data.participant.name = u.name;
    if (u.pid) App.data.participant.pid = u.pid;
  }
};

/* ---------------------------------------------------------------------------
   Live reminder badge + SSE client
   --------------------------------------------------------------------------- */
App._reminderBadge = 0;   // count of unacknowledged live reminders
App._reminderSSE   = null; // active EventSource

App.startReminderSSE = function () {
  if (App._reminderSSE) return; // already running
  try {
    const es = new EventSource("/reminders/events");
    App._reminderSSE = es;

    es.addEventListener("reminder", function (e) {
      let data = {};
      try { data = JSON.parse(e.data); } catch (_) {}

      if (data.event === "new") {
        App._reminderBadge++;
        // Refresh the sidebar badge without a full re-render
        const navItem = document.querySelector('.nav-item[data-link="#/app/reminders"]');
        if (navItem) {
          let dot = navItem.querySelector(".rem-live-badge");
          if (!dot) {
            dot = document.createElement("span");
            dot.className = "rem-live-badge";
            dot.style.cssText = "margin-left:auto;background:#ef4444;color:#fff;border-radius:99px;font-size:11px;font-weight:700;min-width:18px;height:18px;display:inline-flex;align-items:center;justify-content:center;padding:0 5px";
            navItem.appendChild(dot);
          }
          dot.textContent = App._reminderBadge;
        }
        const name = data.patient_name ? " for " + data.patient_name : "";
        App.toast("New follow-up reminder" + name + " — review in Reminders.", "info");
      }

      if (data.event === "completed") {
        App._reminderBadge = Math.max(0, App._reminderBadge - 1);
        const navItem = document.querySelector('.nav-item[data-link="#/app/reminders"]');
        if (navItem) {
          const dot = navItem.querySelector(".rem-live-badge");
          if (dot) { if (App._reminderBadge > 0) dot.textContent = App._reminderBadge; else dot.remove(); }
        }
      }
    });

    es.onerror = function () {
      // Browser auto-reconnects on error; clear our reference so it can restart
      if (es.readyState === EventSource.CLOSED) {
        App._reminderSSE = null;
      }
    };
  } catch (_) {}
};

App.stopReminderSSE = function () {
  if (App._reminderSSE) { App._reminderSSE.close(); App._reminderSSE = null; }
};
