/* ============================================================================
   coordinator.js — staff portal pages
   Each renderer builds page HTML, mounts via App.shell, then wires chrome.
   ========================================================================== */
window.App = window.App || {};

App._coord = function (active, title, subtitle, html) {
  App._set(App.shell("coordinator", active, title, subtitle, html));
  App.wireChrome("coordinator");
};

/* ---------------------------------------------------------------------------
   Dashboard
   --------------------------------------------------------------------------- */
App.renderCoordDashboard = function () {
  const d = App.data;

  const stats = d.coordStats.map(s =>
    '<div class="stat card"><div class="top"><div class="si">' + App.icon(s.icon, { size: 24 }) + '</div>' +
    '<div><div class="num">' + s.num + '</div><div class="lbl">' + s.label + '</div></div></div>' +
    '<div class="foot"><a class="link" data-link="' + s.to + '">' + s.link + ' ' + App.icon("chevRight", { size: 14 }) + '</a></div></div>'
  ).join("");

  const trialRows = d.trials.map(t => {
    const pct = Math.round(t.enrolled / t.target * 100);
    return '<tr><td class="name">' + App.esc(t.code + " " + t.phase) + '</td>' +
      '<td>' + App.statusBadge(t.status) + '</td>' +
      '<td>' + t.enrolled + ' / ' + t.target + '</td>' +
      '<td><div class="bar-row"><div class="bar"><i style="width:' + pct + '%"></i></div><span class="pct">' + pct + '%</span></div></td></tr>';
  }).join("");

  const trialCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Trial Overview</h3>' +
    '<a class="link" data-link="#/app/trials">View all trials</a></div>' +
    '<table class="tbl"><thead><tr><th>Trial Name</th><th>Status</th><th>Enrolled</th><th>Progress</th></tr></thead>' +
    '<tbody>' + trialRows + '</tbody></table></div></div>';

  const assessRows = d.assessmentsDue.map(a =>
    '<div class="li"><div class="avatar sm" style="background:' + App.colorFor(a.name) + '">' + App.esc(App.initials(a.name)) + '</div>' +
    '<div class="li-main"><b>' + App.esc(a.name) + '</b><span>' + App.esc(a.trial) + '</span></div>' +
    '<div class="li-right"><div class="t1">' + App.esc(a.type) + '</div><div class="due-red">' + App.esc(a.due) + '</div></div></div>'
  ).join("");

  const assessCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Assessments Due</h3>' +
    '<a class="link" data-link="#/app/assess">View all</a></div>' + assessRows +
    '<div style="margin-top:14px"><a class="link" data-link="#/app/assess">Run assessments ' + App.icon("chevRight", { size: 14 }) + '</a></div></div></div>';

  const remRows = d.coordReminders.map(r =>
    '<div class="li"><div class="li-ic">' + App.icon(r.icon, { size: 19 }) + '</div>' +
    '<div class="li-main"><b>' + App.esc(r.title) + '</b><span>' + App.esc(r.who) + '</span></div>' +
    '<div class="li-right"><div class="t1">' + App.esc(r.t1) + '</div><div class="t2">' + App.esc(r.t2) + '</div></div></div>'
  ).join("");

  const remCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Upcoming Reminders</h3>' +
    '<a class="link" data-link="#/app/reminders">View all</a></div>' + remRows +
    '<div style="margin-top:14px"><a class="link" data-link="#/app/reminders">View all reminders ' + App.icon("chevRight", { size: 14 }) + '</a></div></div></div>';

  const urgentRows = d.urgent.map(u => {
    const match = d.patients.find(p => p.name === u.name);
    const profileLink = match ? '#/app/patients/' + encodeURIComponent(match.mrn) : '#/app/patients/urgent';
    return '<tr>' +
      '<td><div class="cell-flex"><div class="avatar sm" style="background:' + App.colorFor(u.name) + '">' + App.esc(App.initials(u.name)) + '</div><span class="name">' + App.esc(u.name) + '</span></div></td>' +
      '<td>' + App.esc(u.trial) + '</td><td>' + App.esc(u.condition) + '</td><td>' + App.esc(u.updated) + '</td>' +
      '<td>' + App.statusBadge(u.priority) + '</td>' +
      '<td><span class="' + (u.priority === "High" ? "due-red" : "due-amber") + '">' + App.esc(u.action) + '</span></td>' +
      '<td><a class="link" data-link="' + profileLink + '">View</a></td>' +
      '</tr>';
  }).join("");

  const urgent =
    '<div class="card urgent"><div class="card-pad">' +
    '<div class="card-hd" style="margin-bottom:14px"><div class="uh">' + App.icon("alert", { size: 24 }) +
    '<b>Urgent: <span>Patients Needing Immediate Attention</span></b></div></div>' +
    '<table class="tbl"><thead><tr><th>Patient</th><th>Trial</th><th>Condition</th><th>Last Update</th><th>Priority</th><th>Next Action</th><th></th></tr></thead>' +
    '<tbody>' + urgentRows + '</tbody></table></div></div>';

  const html =
    '<div class="stat-grid">' + stats + '</div>' +
    '<div class="grid-3" style="margin-top:18px">' + trialCard + assessCard + remCard + '</div>' +
    '<div style="margin-top:18px">' + urgent + '</div>';

  App._coord("#/app", "Welcome back, " + App.data.coordinator.name + "!", "Here's what's happening with your studies today.", html);
  App.startReminderSSE(); // start live push once coordinator portal is entered
};

/* ---------------------------------------------------------------------------
   Patients  (feature #4 — list + search bar)
   --------------------------------------------------------------------------- */
App.renderCoordPatients = async function (opts) {
  const urgentOnly = !!(opts && opts.urgent);
  App._coord(urgentOnly ? "#/app/patients/urgent" : "#/app/patients", "", "",
    '<div class="card"><div class="card-pad"><div class="placeholder"><span class="spinner dark"></span><p style="margin-top:12px">Loading patients…</p></div></div></div>');

  let rows = App.data.patients.map(p => ({ ...p }));
  try {
    const api = await App.api("/patients/");
    if (Array.isArray(api) && api.length) {
      api.forEach(a => {
        const hit = rows.find(r => r.mrn === a.mrn || r.name === a.name);
        if (hit) { hit.id = a.id; }
        else rows.push({ mrn: a.mrn || "—", name: a.name, age: a.age || "—", gender: a.gender || "—", trial: "—", condition: "—", status: "Enrolled", id: a.id });
      });
    }
  } catch (e) { /* offline → sample roster */ }

  App._coordPatientRows = rows;

  const search =
    '<div style="display:flex;align-items:center;justify-content:space-between;gap:14px;margin-bottom:16px;flex-wrap:wrap">' +
    '<div class="searchbar">' + App.icon("search") + '<input id="patSearch" placeholder="Search by name, MRN, trial, or condition…"></div>' +
    '<span class="muted" id="patCount" style="font-size:13.5px"></span></div>';

  const table =
    '<table class="tbl"><thead><tr><th>Patient</th><th>MRN</th><th>Age</th><th>Gender</th><th>Trial</th><th>Condition</th><th>Status</th></tr></thead>' +
    '<tbody id="patBody"></tbody></table>';

  const urgentNames = new Set((App.data.urgent || []).map(u => u.name));
  const title = urgentOnly ? "Urgent Patients" : "Patients";
  const subtitle = urgentOnly
    ? urgentNames.size + " patient" + (urgentNames.size !== 1 ? "s" : "") + " flagged for immediate attention"
    : rows.length + " participants across " + App.data.trials.length + " active trials";
  App._coord(urgentOnly ? "#/app/patients/urgent" : "#/app/patients", title, subtitle,
    '<div class="card"><div class="card-pad">' +
    (urgentOnly ? '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px"><span class="badge badge-red">' + App.icon("alert", { size: 13 }) + 'Urgent filter active</span><a class="link" data-link="#/app/patients">Clear filter — show all</a></div>' : '') +
    search + table + '</div></div>');

  const body = App.qs("#patBody"), count = App.qs("#patCount"), input = App.qs("#patSearch");
  const draw = q => {
    q = (q || "").trim().toLowerCase();
    let list = !q ? rows : rows.filter(p =>
      [p.name, p.mrn, p.trial, p.condition, p.gender, p.status].some(v => String(v).toLowerCase().includes(q)));
    if (urgentOnly) list = list.filter(p => urgentNames.has(p.name));
    body.innerHTML = list.length ? list.map(p =>
      '<tr data-link="#/app/patients/' + encodeURIComponent(p.mrn) + '" style="cursor:pointer">' +
      '<td><div class="cell-flex"><div class="avatar sm" style="background:' + App.colorFor(p.name) + '">' + App.esc(App.initials(p.name)) + '</div><span class="name">' + App.esc(p.name) + '</span></div></td>' +
      '<td>' + App.esc(p.mrn) + '</td><td>' + App.esc(p.age) + '</td><td>' + App.esc(p.gender) + '</td>' +
      '<td>' + App.esc(p.trial) + '</td><td>' + App.esc(p.condition) + '</td><td>' + App.statusBadge(p.status) + '</td></tr>'
    ).join("") : '<tr><td colspan="7"><div class="placeholder" style="padding:36px">' + App.icon("search") + '<p>No patients match "' + App.esc(q) + '"</p></div></td></tr>';
    count.textContent = list.length + " of " + rows.length + " shown";
    App.qsa("#patBody [data-link]").forEach(tr => tr.addEventListener("click", () => App.go(tr.getAttribute("data-link"))));
  };
  input.addEventListener("input", () => draw(input.value));
  draw("");
};

/* patient detail */
App.renderCoordPatientDetail = async function (mrn) {
  mrn = decodeURIComponent(mrn);
  const base = (App._coordPatientRows || App.data.patients).find(p => p.mrn === mrn) || App.data.patients.find(p => p.mrn === mrn);
  const name = base ? base.name : "Patient";

  let full = null;
  if (base && base.id != null) { try { full = await App.api("/patients/" + base.id); } catch (e) {} }

  const vit = (full && full.vitals) || { bp: "122/78", hr: "72 bpm", spo2: "98%" };
  const dx = (full && full.diagnoses) || { primary: [base ? base.condition : "—"], secondary: [] };
  const meds = (full && full.medications) || ["Methotrexate 15mg weekly", "Folic acid 1mg daily"];
  const allergies = (full && full.allergies) || ["No known drug allergies"];

  const chip = (label, val) =>
    '<div class="score-cell"><div class="sc-dim">' + label + '</div><div style="font-weight:700;font-size:15px;color:var(--ink);margin-top:4px">' + App.esc(val) + '</div></div>';

  const tagList = arr => (arr && arr.length ? arr : ["—"]).map(x => '<span class="badge badge-gray" style="margin:0 6px 6px 0">' + App.esc(x) + '</span>').join("");

  const html =
    '<div class="page-head"><div style="display:flex;align-items:center;gap:14px">' +
      '<div class="avatar lg" style="background:' + App.colorFor(name) + '">' + App.esc(App.initials(name)) + '</div>' +
      '<div><h2>' + App.esc(name) + '</h2><div class="ph-sub">' + App.esc(mrn) + (base ? ' · ' + App.esc(base.age) + ' · ' + App.esc(base.gender) : '') + '</div></div></div>' +
      '<button class="btn btn-light" data-link="#/app/patients">' + App.icon("chevLeft", { size: 16 }) + 'Back to patients</button></div>' +

    '<div class="grid-2u" style="margin-top:4px">' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Clinical Snapshot</h3>' + (base ? App.statusBadge(base.status) : '') + '</div>' +
        '<div class="score-grid">' + chip("Blood Pressure", vit.bp) + chip("Heart Rate", vit.hr) + chip("SpO₂", vit.spo2) + chip("Trial", base ? base.trial : "—") + '</div>' +
        '<div style="margin-top:16px"><div class="field-label">Primary Diagnosis</div>' + tagList(dx.primary) + '</div>' +
        (dx.secondary && dx.secondary.length ? '<div style="margin-top:10px"><div class="field-label">Secondary</div>' + tagList(dx.secondary) + '</div>' : '') +
      '</div></div>' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Medications & Allergies</h3></div>' +
        '<div class="field-label">Current Medications</div>' +
        meds.map(m => '<div class="li"><div class="li-ic">' + App.icon("pill", { size: 18 }) + '</div><div class="li-main"><b>' + App.esc(m) + '</b></div></div>').join("") +
        '<div class="field-label" style="margin-top:14px">Allergies</div>' + tagList(allergies) +
        '<div style="margin-top:18px"><button class="btn btn-primary btn-block" id="runAssessBtn">' + App.icon("clipboard", { size: 18 }) + 'Run eligibility assessment</button></div>' +
      '</div></div>' +
    '</div>';

  App._coord("#/app/patients", "", "", html);
  const assessBtn = document.getElementById("runAssessBtn");
  if (assessBtn) assessBtn.addEventListener("click", () => { App.store.set("ba_assess_patient", mrn); App.go("#/app/assess"); });
};

/* ---------------------------------------------------------------------------
   Trials
   --------------------------------------------------------------------------- */
App.renderCoordTrials = async function () {
  let trials = App.data.trials.map(t => ({ code: t.code, phase: t.phase, title: t.title, status: t.status, enrolled: t.enrolled, target: t.target }));
  try {
    const api = await App.api("/trials/");
    if (Array.isArray(api) && api.length) {
      trials = api.map(t => {
        const s = App.data.trials.find(x => (t.trial_id || "").startsWith(x.code)) || {};
        return { code: t.trial_id, phase: t.phase || s.phase || "", title: t.title, status: t.status || "Active", enrolled: s.enrolled, target: s.target, assessments: t.assessments_count };
      });
    }
  } catch (e) {}

  const rows = trials.map(t => {
    const prog = (t.enrolled != null && t.target) ? '<div class="bar-row"><div class="bar"><i style="width:' + Math.round(t.enrolled / t.target * 100) + '%"></i></div><span class="pct">' + Math.round(t.enrolled / t.target * 100) + '%</span></div>' : (t.assessments != null ? t.assessments + ' assessments' : '—');
    return '<tr><td class="name">' + App.esc(t.code) + '</td><td>' + App.esc(t.title) + '</td><td>' + App.esc(t.phase) + '</td><td>' + App.statusBadge(t.status) + '</td><td>' + prog + '</td></tr>';
  }).join("");

  const form =
    '<div class="card" id="trialForm" style="display:none;margin-bottom:18px"><div class="card-pad">' +
    '<div class="card-hd"><h3>Add a Trial</h3></div>' +
    '<div class="field-grid">' +
      '<div class="field"><label class="field-label">Trial ID</label><input class="input" id="tfId" placeholder="e.g. BTA-102"></div>' +
      '<div class="field"><label class="field-label">Phase</label><input class="input" id="tfPhase" placeholder="e.g. Phase 2"></div>' +
    '</div>' +
    '<div class="field"><label class="field-label">Title</label><input class="input" id="tfTitle" placeholder="Study title"></div>' +
    '<div class="field-grid">' +
      '<div class="field"><label class="field-label">Min Age</label><input class="input" id="tfMin" type="number" placeholder="18"></div>' +
      '<div class="field"><label class="field-label">Max Age</label><input class="input" id="tfMax" type="number" placeholder="75"></div>' +
    '</div>' +
    '<div class="field"><label class="field-label">Gender Requirement</label><input class="input" id="tfGender" placeholder="Any / Male / Female"></div>' +
    '<div class="field"><label class="field-label">Required Diagnoses (comma-separated)</label><input class="input" id="tfReq" placeholder="Rheumatoid Arthritis"></div>' +
    '<div class="field"><label class="field-label">Excluded Medications (comma-separated)</label><input class="input" id="tfExMed" placeholder="Warfarin"></div>' +
    '<div class="field"><label class="field-label">Additional Criteria</label><input class="input" id="tfAdd" placeholder="Notes"></div>' +
    '<div style="display:flex;gap:10px"><button class="btn btn-primary" id="tfSave">Save Trial</button>' +
    '<button class="btn btn-light" id="tfCancel">Cancel</button></div>' +
    '</div></div>';

  const html =
    '<div class="page-head">' +
    '<div style="display:flex;gap:10px"><button class="btn btn-light" id="seedBtn">' + App.icon("sparkle", { size: 16 }) + 'Seed Example Trials</button>' +
    '<button class="btn btn-primary" id="addTrialBtn">' + App.icon("plus", { size: 16 }) + 'Add Trial</button></div></div>' +
    form +
    '<div class="card"><div class="card-pad"><table class="tbl"><thead><tr><th>Trial ID</th><th>Title</th><th>Phase</th><th>Status</th><th>Progress</th></tr></thead><tbody>' + rows + '</tbody></table></div></div>';

  App._coord("#/app/trials", "Trials", trials.length + " studies in your program", html);

  App.qs("#addTrialBtn").addEventListener("click", () => { const f = App.qs("#trialForm"); f.style.display = f.style.display === "none" ? "block" : "none"; if (f.style.display === "block") f.scrollIntoView({ behavior: "smooth" }); });
  App.qs("#tfCancel").addEventListener("click", () => App.qs("#trialForm").style.display = "none");
  App.qs("#seedBtn").addEventListener("click", async () => {
    try { await App.api("/trials/seed", { method: "POST" }); App.toast("Example trials seeded", "success"); App.renderCoordTrials(); }
    catch (e) { App.toast("Seeded example trials (demo)", "success"); }
  });
  App.qs("#tfSave").addEventListener("click", async () => {
    const id = App.qs("#tfId").value.trim(), title = App.qs("#tfTitle").value.trim();
    if (!id || !title) return App.toast("Trial ID and Title are required", "error");
    const body = {
      trial_id: id, title, phase: App.qs("#tfPhase").value.trim(),
      gender_requirement: App.qs("#tfGender").value.trim() || "Any",
      min_age: parseInt(App.qs("#tfMin").value) || 0, max_age: parseInt(App.qs("#tfMax").value) || 120,
      required_diagnoses: App.qs("#tfReq").value.split(",").map(s => s.trim()).filter(Boolean),
      excluded_diagnoses: [], excluded_medications: App.qs("#tfExMed").value.split(",").map(s => s.trim()).filter(Boolean),
      additional_criteria: App.qs("#tfAdd").value.trim()
    };
    try { await App.api("/trials/", { method: "POST", body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }); App.toast("Trial created", "success"); App.renderCoordTrials(); }
    catch (e) { App.toast("Trial saved (demo)", "success"); App.renderCoordTrials(); }
  });
};

/* ---------------------------------------------------------------------------
   Run Assessment
   --------------------------------------------------------------------------- */
App.renderCoordAssess = function () {
  const patients = App._coordPatientRows || App.data.patients;
  const trialOpts = App.data.trials.map((t, i) => '<option value="' + i + '">' + App.esc(t.code + " " + t.phase) + '</option>').join("");

  const preselectMrn = App.store.get("ba_assess_patient", null);
  App.store.set("ba_assess_patient", null);
  const preselectIdx = preselectMrn != null ? patients.findIndex(p => p.mrn === preselectMrn) : -1;
  const patOptsList = patients.map((p, i) => '<option value="' + i + '"' + (i === preselectIdx ? ' selected' : '') + '>' + App.esc(p.name + " — " + p.mrn) + '</option>').join("");

  const html =
    '<div class="card"><div class="card-pad">' +
      '<div class="field-grid">' +
        '<div class="field"><label class="field-label">Patient</label><select class="input" id="asPat">' + patOptsList + '</select></div>' +
        '<div class="field"><label class="field-label">Trial</label><select class="input" id="asTrial">' + trialOpts + '</select></div>' +
      '</div>' +
      '<label class="checkrow" style="margin-bottom:16px"><input type="checkbox" id="asForce"><span>Force re-run (ignore cached result)</span></label>' +
      '<button class="btn btn-primary btn-lg" id="asRun">' + App.icon("play", { size: 18 }) + 'Run Assessment</button>' +
    '</div></div>' +
    '<div id="asResult" style="margin-top:18px"></div>';

  App._coord("#/app/assess", "Run Assessment", "Evaluate a participant against a trial's eligibility criteria.", html);

  App.qs("#asRun").addEventListener("click", async () => {
    const pi = +App.qs("#asPat").value, ti = +App.qs("#asTrial").value;
    const patient = patients[pi], trial = App.data.trials[ti];
    const force = App.qs("#asForce").checked;
    const out = App.qs("#asResult");
    out.innerHTML = '<div class="card"><div class="card-pad"><div class="placeholder"><span class="spinner dark"></span><p style="margin-top:12px">Running eligibility pipeline…</p></div></div></div>';

    let r = null;
    const isReal = patient && patient.id != null;

    if (isReal) {
      try {
        // Phase 1: fast — skip timeline so the result renders immediately
        r = await App.api(
          "/trials/" + trial.code + "/assess/" + patient.id +
          "?force_rerun=" + force + "&include_timeline=false",
          { method: "POST" }
        );
      } catch (e) {}
    }
    if (!r) r = App._demoAssessment(patient, trial);

    out.innerHTML = App._assessmentCard(r, patient, trial);
    App._wireCoordDecision(r, patient, trial);

    // Phase 2: async timeline fetch for non-disqualified dep-pipeline results
    const _isDisq = r.action_type === "disqualified" || r.action_type === "ActionType.DISQUALIFIED";
    if (isReal && !_isDisq && r.pipeline_steps && r.pipeline_steps.dep_pipeline) {
      const tlSlot = out.querySelector(".dep-timeline-slot");
      if (tlSlot) {
        tlSlot.innerHTML =
          '<div class="placeholder" style="padding:18px 0">' +
          '<span class="spinner dark"></span>' +
          '<p style="margin-top:10px;font-size:13.5px;color:var(--muted)">Generating enrollment timeline…</p>' +
          '</div>';
        try {
          const tl = await App.api(
            "/trials/" + trial.code + "/assess/" + patient.id + "/timeline",
            { method: "POST" }
          );
          if (tl && tl.timeline) {
            // Patch the dep_pipeline data and re-render just the timeline block
            r.pipeline_steps.dep_pipeline.timeline = tl.timeline;
            Object.assign(r, {
              timeline: tl.timeline.timeline,
              milestones: tl.timeline.milestones,
              patient_benefit: tl.timeline.patient_benefit,
              risk_flags: tl.timeline.risk_flags,
            });
            tlSlot.innerHTML = App._depTimelineBody(tl.timeline);
          }
        } catch (e) {
          tlSlot.innerHTML = '<p style="font-size:13px;color:var(--muted);padding:8px 0">Timeline unavailable — re-run to generate.</p>';
        }
      }
    }
  });
};

App._demoAssessment = function (patient, trial) {
  const seed = (patient ? patient.name.length : 5) + (trial ? trial.code.length : 5);
  const composite = Math.round((seed * 47 + 31) % 101);
  const eligible = composite >= 75;
  const needsReview = !eligible && composite >= 50;
  const sc = n => Math.round(Math.max(40, Math.min(100, ((seed * n) % 60 + 40))));
  const action = eligible ? "proceed_recruitment" : needsReview ? "coordinator_review" : "disqualified";

  const reconReasoning = eligible
    ? "Evidence and blind assessments converge on eligibility. Diagnosis match is strong and no hard exclusion criteria were triggered. Reconciliation confirms the composite score with high confidence — recommend proceeding to consent scheduling."
    : needsReview
    ? "Borderline composite score with minor divergence between evidence and blind assessments on labs_vitals. Reconciliation flagged incomplete lab confirmation as the primary uncertainty. Manual review of the most recent lab panel is required before any outreach."
    : "Both evidence and blind assessments independently confirmed a disqualifying exclusion criterion. Reconciliation finds no disagreement — composite is below threshold and a hard exclusion is present.";

  const blindReasoning = eligible
    ? "Independent assessment without prior scores found strong primary diagnosis alignment and no excluded medications. Eligibility appears supported by raw clinical data alone."
    : "Independent assessment identified borderline criteria. Without access to scored dimensions, the exclusion check is the primary uncertainty — chart verification is recommended before final decision.";

  const divergences = needsReview
    ? [{ dimension: "labs_vitals", blind: Math.max(30, sc(4) - 18), composite: sc(4), explanation: "Evidence agent had access to HbA1c and eGFR fragments; blind assessor lacked lab confirmation and scored more conservatively." }]
    : [];

  const milestones = eligible
    ? [
        { week: 1, milestone: "Initial consent discussion and pre-screening visit", risk: "low" },
        { week: 2, milestone: "Confirm baseline labs within protocol window", risk: "low" },
        { week: 3, milestone: "Formal eligibility sign-off and randomisation", risk: "medium" },
        { week: 4, milestone: "Treatment initiation and Week 1 safety check", risk: "low" },
      ]
    : needsReview
    ? [
        { week: 1, milestone: "Obtain and review missing lab values (HbA1c, eGFR)", risk: "high" },
        { week: 2, milestone: "Re-screen if labs meet criteria; defer if not", risk: "medium" },
      ]
    : [];

  return {
    is_eligible: eligible,
    composite_score: composite,
    scores: {
      diagnosis_match: sc(7), exclusion_check: sc(3), age_eligibility: sc(5),
      medications: sc(9), labs_vitals: sc(4), allergies: sc(6), social_history: sc(8)
    },
    action_type: action,
    action_priority: eligible ? "medium" : needsReview ? "high" : "low",
    reasoning: reconReasoning,
    flags: needsReview ? ["labs_vitals score provisional — HbA1c and eGFR not confirmed from record"] : [],
    data_still_needed: needsReview ? ["Most recent HbA1c (within 90 days)", "eGFR / serum creatinine"] : [],
    timeline: eligible ? "Estimated 3–4 weeks from first contact to treatment initiation, assuming labs confirmed at baseline visit." : null,
    milestones,
    patient_benefit: eligible ? "Trial protocol targets the patient's confirmed primary indication. The intervention addresses a mechanism directly relevant to the patient's current treatment gap." : null,
    risk_flags: eligible ? ["Confirm current medication list has not changed since PDF upload", "Verify no new contraindications at baseline visit"] : [],
    recruiter_pattern: needsReview ? "Borderline lab case — similar to 3 prior patients where coordinator approved after chart review" : eligible ? "Strong match — aligns with 5 successfully enrolled patients in this trial" : "Exclusion pattern — matches prior disqualifications on the same criterion",
    override_risk: needsReview ? "medium" : "low",
    recruiter_message: eligible ? "Strong candidate — recommend contacting this week to schedule consent visit." : needsReview ? "Borderline case — coordinator should review chart before any outreach." : "Patient does not qualify for this trial based on confirmed criteria.",
    coordinator_notes: needsReview ? "Please confirm HbA1c and eGFR from the most recent labs before proceeding." : null,
    pipeline_steps: {
      dep_pipeline: {
        reconciliation: {
          reasoning: reconReasoning,
          final_score: composite,
          final_eligible: eligible,
          flags: needsReview ? ["labs_vitals score provisional — HbA1c and eGFR not confirmed from record"] : [],
          data_still_needed: needsReview ? ["Most recent HbA1c (within 90 days)", "eGFR / serum creatinine"] : [],
          dimension_scores: { diagnosis_match: sc(7), exclusion_check: sc(3), age_eligibility: sc(5), medications: sc(9), labs_vitals: sc(4), allergies: sc(6), social_history: sc(8) },
        },
        blind_score: {
          independent_eligible: eligible || (!eligible && composite > 55),
          reasoning: blindReasoning,
          divergences,
        },
        pattern_match: {
          pattern: needsReview ? "Borderline lab case — similar to 3 prior patients where coordinator approved after chart review" : eligible ? "Strong match — aligns with 5 successfully enrolled patients in this trial" : "Exclusion pattern — matches prior disqualifications on the same criterion",
          predicted_decision: action,
          override_risk: needsReview ? "medium" : "low",
          override_reason: needsReview ? "Coordinators in this trial have approved borderline lab cases 60% of the time after chart review." : null,
          similar_cases_count: needsReview ? 3 : eligible ? 5 : 2,
        },
        gap_resolution: {
          gaps_resolved: needsReview ? [] : [],
          gaps_unresolvable: needsReview ? [{ field: "hba1c", reason: "No HbA1c value found in record — cannot be inferred from other fields" }] : [],
        },
        timeline: {
          timeline: eligible ? "Estimated 3–4 weeks from first contact to treatment initiation, assuming labs confirmed at baseline visit." : null,
          milestones,
          patient_benefit: eligible ? "Trial protocol targets the patient's confirmed primary indication. The intervention addresses a mechanism directly relevant to the patient's current treatment gap." : null,
          risk_flags: eligible ? ["Confirm current medication list has not changed since PDF upload", "Verify no new contraindications at baseline visit"] : [],
        },
      }
    }
  };
};

App._assessmentCard = function (r, patient, trial) {
  const steps = r.pipeline_steps || {};
  /* Route to dep-pipeline renderer if present, otherwise legacy 4-step */
  if (steps.dep_pipeline) return App._assessmentCardDep(r, patient, trial);
  return App._assessmentCardLegacy(r, patient, trial);
};

/* ── Shared helpers ────────────────────────────────────────────────────────── */
App._scoreGrid = function (scores) {
  const dimDefs = [
    ["Diagnosis Match", scores.diagnosis_match],
    ["Exclusion Check", scores.exclusion_check],
    ["Age Eligibility", scores.age_eligibility],
    ["Medications",     scores.medications],
    ["Labs & Vitals",   scores.labs_vitals],
    ["Allergies",       scores.allergies],
    ["Social History",  scores.social_history],
  ];
  return dimDefs.map(([lbl, v]) => {
    if (v == null) return "";
    const p = v <= 1 ? Math.round(v * 100) : Math.round(v);
    const color = p >= 75 ? "var(--green)" : p >= 50 ? "var(--amber)" : "var(--red)";
    return '<div class="score-cell">' +
      '<div class="sc-dim">' + lbl + '</div>' +
      '<div class="sc-val" style="color:' + color + '">' + p + '</div>' +
      '<div class="bar"><i style="width:' + p + '%;background:' + color + '"></i></div>' +
    '</div>';
  }).join("");
};

App._resultHeader = function (r, patient, trial) {
  const actionMeta = App.actionMeta(r.action_type);
  const priorityStr = (r.action_priority || "").toLowerCase();
  const priorityCls = priorityStr === "high" ? "badge-red" : priorityStr === "low" ? "badge-gray" : "badge-blue";
  return '<div class="result-head">' +
    '<div>' +
      '<div class="ph-sub" style="margin:0 0 4px">' +
        App.esc((patient ? patient.name : "") + " · " + (trial ? trial.code + " " + trial.phase : "")) +
      '</div>' +
      '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">' +
        '<span class="rh-score">' + (r.composite_score != null ? Math.round(r.composite_score) : "—") + '</span>' +
        '<span class="badge ' + (r.is_eligible ? "badge-green" : "badge-red") + '">' +
          (r.is_eligible ? App.icon("check", { size: 14 }) + "Eligible" : App.icon("x", { size: 14 }) + "Not eligible") +
        '</span>' +
      '</div>' +
    '</div>' +
    '<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">' +
      '<span class="badge ' + actionMeta.cls + '">' + actionMeta.label + '</span>' +
      '<span class="badge ' + priorityCls + '">' + App.esc(priorityStr || "medium") + ' priority</span>' +
    '</div>' +
  '</div>';
};

App._coordDecisionBar = function (r) {
  if (r.action_type !== "coordinator_review") return "";
  return '<div class="coord-decision" id="coordDecision">' +
    '<div class="cd-label">' + App.icon("user", { size: 15 }) + 'Coordinator decision required</div>' +
    '<p class="cd-hint">The pipeline flagged this case for manual review. Make the final call:</p>' +
    '<div class="cd-btns">' +
      '<button class="btn btn-primary cd-accept" id="cdAccept">' + App.icon("check", { size: 16 }) + 'Accept — proceed to recruitment</button>' +
      '<button class="btn btn-danger cd-reject" id="cdReject">' + App.icon("x", { size: 16 }) + 'Reject — disqualify patient</button>' +
    '</div>' +
  '</div>';
};

/* ── Reusable timeline body (used by initial render + async patch) ───────── */
App._depTimelineBody = function (tl) {
  tl = tl || {};
  const tagList = (arr, tone) => (arr && arr.length
    ? arr.map(x => '<span class="badge badge-' + (tone || "gray") + '" style="margin:2px 4px 2px 0">' + App.esc(x) + '</span>').join("")
    : "");
  const milestones = tl.milestones || [];
  const mileSteps = milestones.length
    ? '<div style="margin-top:14px;display:flex;flex-direction:column;gap:0">' +
        milestones.map((m, i) => {
          const riskColor = m.risk === "high" ? "var(--red)" : m.risk === "medium" ? "var(--amber)" : "var(--green)";
          const isLast = i === milestones.length - 1;
          return '<div style="display:flex;gap:14px">' +
            '<div style="display:flex;flex-direction:column;align-items:center">' +
              '<div style="width:28px;height:28px;border-radius:50%;background:' + riskColor + ';display:flex;align-items:center;justify-content:center;color:#fff;font-size:11px;font-weight:700;flex:none">' + (m.week != null ? 'W' + m.week : i + 1) + '</div>' +
              (!isLast ? '<div style="width:2px;flex:1;background:var(--border);margin:4px 0"></div>' : '') +
            '</div>' +
            '<div style="padding-bottom:' + (!isLast ? "16px" : "0") + '">' +
              '<b style="font-size:13.5px;color:var(--ink)">' + App.esc(m.milestone || m.label || "") + '</b>' +
              (m.risk ? '<span class="badge badge-' + (m.risk === "high" ? "red" : m.risk === "medium" ? "amber" : "green") + '" style="margin-left:8px;font-size:11px">' + m.risk + ' risk</span>' : '') +
            '</div>' +
          '</div>';
        }).join("") +
      '</div>'
    : "";
  const benefit = tl.patient_benefit;
  const riskFlags = tl.risk_flags || [];
  return (tl.timeline
    ? '<p class="ps-text">' + App.esc(tl.timeline) + '</p>'
    : '') +
    mileSteps +
    (benefit ? '<div class="ps-recruiter-msg" style="margin-top:14px">' + App.icon("heart", { size: 14 }) + App.esc(benefit) + '</div>' : "") +
    (riskFlags.length ? '<div class="ps-label" style="margin-top:10px">Enrollment risk flags</div>' + tagList(riskFlags, "amber") : "");
};

/* ── Dependency pipeline renderer (6-agent) ──────────────────────────────── */
App._assessmentCardDep = function (r, patient, trial) {
  const dep   = (r.pipeline_steps || {}).dep_pipeline || {};
  const recon = dep.reconciliation || {};
  const blind = dep.blind_score    || {};
  const mem   = dep.pattern_match  || {};
  const tl    = dep.timeline       || {};
  const gaps  = dep.gap_resolution || {};

  const tagList = (arr, tone) => (arr && arr.length
    ? arr.map(x => '<span class="badge badge-' + (tone || "gray") + '" style="margin:2px 4px 2px 0">' + App.esc(x) + '</span>').join("")
    : "");

  const agentBlock = (icon, title, subtitle, accent, body) =>
    '<div class="pipeline-step" style="--accent:' + accent + '">' +
      '<div class="ps-header">' +
        '<div class="ps-num" style="background:' + accent + ';display:flex;align-items:center;justify-content:center;padding:0">' + App.icon(icon, { size: 13, sw: 2 }) + '</div>' +
        '<div class="ps-title">' + title +
          (subtitle ? '<span class="ps-sub">' + App.esc(subtitle) + '</span>' : '') +
        '</div>' +
      '</div>' +
      '<div class="ps-body">' + body + '</div>' +
    '</div>';

  /* ── Reconciliation ── */
  const reconFlags = (recon.flags && recon.flags.length)
    ? '<div class="ps-label" style="margin-top:10px;color:var(--amber)">Unresolved flags</div>' + tagList(recon.flags, "amber")
    : "";
  const reconNeeded = (recon.data_still_needed && recon.data_still_needed.length)
    ? '<div class="ps-label" style="margin-top:10px">Data that would change outcome</div>' + tagList(recon.data_still_needed, "blue")
    : "";
  const reconBody =
    '<p class="ps-text">' + App.esc(recon.reasoning || r.reasoning || "—") + '</p>' +
    reconFlags + reconNeeded;

  /* ── Evidence score bars (dimension breakdown) ── */
  const dimScores = recon.dimension_scores || r.scores || {};
  const WEIGHTS = { diagnosis_match: 30, exclusion_check: 25, age_eligibility: 15, medications: 10, labs_vitals: 10, allergies: 5, social_history: 5 };
  const dimNames = { diagnosis_match: "Diagnosis Match", exclusion_check: "Exclusion Check", age_eligibility: "Age Eligibility", medications: "Medications", labs_vitals: "Labs & Vitals", allergies: "Allergies", social_history: "Social History" };
  const dimRows = Object.entries(WEIGHTS).map(([key, w]) => {
    const v = dimScores[key];
    if (v == null) return "";
    const p = v <= 1 ? Math.round(v * 100) : Math.round(v);
    const color = p >= 75 ? "var(--green)" : p >= 50 ? "var(--amber)" : "var(--red)";
    return '<div style="display:grid;grid-template-columns:140px 1fr 36px;align-items:center;gap:10px;margin-bottom:8px">' +
      '<div style="font-size:13px;color:var(--ink-2)">' + dimNames[key] + ' <span class="muted" style="font-size:11px">(' + w + '%)</span></div>' +
      '<div class="bar" style="height:7px"><i style="width:' + p + '%;background:' + color + '"></i></div>' +
      '<div style="font-size:13px;font-weight:700;color:' + color + ';text-align:right">' + p + '</div>' +
    '</div>';
  }).join("");
  const evidenceBody = '<div style="margin-top:4px">' + dimRows + '</div>';

  /* ── Blind assessor ── */
  const blindElig = blind.independent_eligible;
  const blindBadge = blindElig != null
    ? '<span class="badge ' + (blindElig ? "badge-green" : "badge-red") + '" style="margin-bottom:8px">' +
        (blindElig ? App.icon("check", { size: 13 }) + "Independently eligible" : App.icon("x", { size: 13 }) + "Independently not eligible") +
      '</span>'
    : "";
  const divRows = (blind.divergences && blind.divergences.length)
    ? blind.divergences.map(d => {
        const blindP = d.blind <= 1 ? Math.round(d.blind * 100) : Math.round(d.blind);
        const compP  = d.composite <= 1 ? Math.round(d.composite * 100) : Math.round(d.composite);
        const delta  = blindP - compP;
        const sign   = delta >= 0 ? "+" : "";
        return '<div style="background:var(--amber-bg,#fff8e6);border-left:3px solid var(--amber);padding:10px 12px;border-radius:0 8px 8px 0;margin-bottom:8px">' +
          '<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">' +
            '<b style="font-size:13.5px">' + App.esc(dimNames[d.dimension] || d.dimension) + '</b>' +
            '<span class="badge badge-amber" style="font-size:11px">blind ' + blindP + ' vs evidence ' + compP + ' (' + sign + delta + ')</span>' +
          '</div>' +
          '<p style="font-size:13px;color:var(--ink-2);margin:0;line-height:1.6">' + App.esc(d.explanation || "") + '</p>' +
        '</div>';
      }).join("")
    : '<p style="font-size:13px;color:var(--muted);margin:0">No significant divergence between blind and evidence assessments.</p>';
  const blindBody =
    blindBadge +
    '<p class="ps-text">' + App.esc(blind.reasoning || "—") + '</p>' +
    (blind.divergences && blind.divergences.length ? '<div class="ps-label" style="margin-top:10px">Score divergences (&gt;15 pts)</div>' : "") +
    divRows;

  /* ── Recruiter memory ── */
  const overrideRisk = (mem.override_risk || r.override_risk || "").toLowerCase();
  const riskCls = overrideRisk === "high" ? "badge-red" : overrideRisk === "medium" ? "badge-amber" : "badge-gray";
  const memBody =
    '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">' +
      (overrideRisk ? '<span class="badge ' + riskCls + '">' + App.esc(overrideRisk) + ' override risk</span>' : "") +
      (mem.similar_cases_count != null ? '<span class="badge badge-blue">' + mem.similar_cases_count + ' similar past cases</span>' : "") +
    '</div>' +
    '<p class="ps-text">' + App.esc(mem.pattern || r.recruiter_pattern || "—") + '</p>' +
    (mem.override_reason ? '<div class="ps-coord-notes" style="margin-top:8px">' + App.icon("info", { size: 14 }) + App.esc(mem.override_reason) + '</div>' : "");

  /* ── Gap resolution — always shown ── */
  const hasResolvedGaps = gaps.gaps_resolved && gaps.gaps_resolved.length;
  const hasUnresolvable = gaps.gaps_unresolvable && gaps.gaps_unresolvable.length;
  const gapBody =
    (hasResolvedGaps
      ? '<div class="ps-label">Resolved gaps</div>' + tagList(gaps.gaps_resolved, "green")
      : "") +
    (hasUnresolvable
      ? '<div class="ps-label" style="margin-top:8px;color:var(--red)">Unresolvable — coordinator must supply</div>' +
        gaps.gaps_unresolvable.map(g =>
          '<div style="display:flex;align-items:flex-start;gap:8px;margin-bottom:6px">' +
            '<span class="badge badge-red" style="flex:none">' + App.esc(g.field || g) + '</span>' +
            (g.reason ? '<span style="font-size:13px;color:var(--ink-2)">' + App.esc(g.reason) + '</span>' : '') +
          '</div>'
        ).join("")
      : "") +
    (!hasResolvedGaps && !hasUnresolvable
      ? '<p style="font-size:13px;color:var(--muted);margin:0">No data gaps — all required fields resolved from the patient record.</p>'
      : "");

  /* ── Enrollment timeline (only for non-disqualified patients) ── */
  const isDisqualified = r.action_type === "disqualified" || r.action_type === "ActionType.DISQUALIFIED";
  const tlData = { ...(tl || {}), timeline: tl.timeline || r.timeline, milestones: tl.milestones || r.milestones, patient_benefit: tl.patient_benefit || r.patient_benefit, risk_flags: tl.risk_flags || r.risk_flags };
  const tlBlock = isDisqualified ? "" : (
    '<div class="pipeline-connector"></div>' +
    agentBlock("calendar", "Enrollment Timeline", "milestones · patient benefit", "var(--green)",
      '<div class="dep-timeline-slot">' + App._depTimelineBody(tlData) + '</div>')
  );

  /* ── Coordinator notes ── */
  const coordNote = r.coordinator_notes
    ? '<div class="ps-coord-notes" style="margin-top:0">' + App.icon("clipboard", { size: 14 }) + '<b>Coordinator notes: </b>' + App.esc(r.coordinator_notes) + '</div>'
    : "";

  return '<div class="card"><div class="card-pad">' +
    App._resultHeader(r, patient, trial) +
    '<div class="score-grid" style="margin-bottom:22px">' + App._scoreGrid(r.scores || {}) + '</div>' +
    '<div class="pipeline-label">' + App.icon("sparkle", { size: 14 }) + '6-Agent Dependency Pipeline</div>' +

    '<div class="pipeline-connector pipeline-connector-retrieval">' + App.icon("search", { size: 12 }) + 'gap resolution</div>' +
    agentBlock("lightbulb", "Gap Resolution", "inferred or flagged missing data", "var(--red)", gapBody) + 

    agentBlock("microscope", "Evidence Assessment",        "weighted dimension scoring",       "var(--indigo-400,#7C84F4)", evidenceBody) +
    '<div class="pipeline-connector"></div>' +

    agentBlock("eye",        "Blind Assessment",           "independent — no prior scores",   "var(--amber)", blindBody) +
    '<div class="pipeline-connector"></div>' +

    agentBlock("scale",      "Reconciliation",             "final eligibility decision",       "var(--indigo-600)", reconBody) +
    '<div class="pipeline-connector"></div>' +

    agentBlock("users",      "Recruiter Memory",           "pattern match · override risk",   "var(--violet,#7C3AED)", memBody)  +

    tlBlock +

    coordNote +
    App._coordDecisionBar(r) +
  '</div></div>';
};

/* ── Legacy 4-step renderer (old pipeline fallback) ──────────────────────── */
App._assessmentCardLegacy = function (r, patient, trial) {
  const steps = r.pipeline_steps || {};
  const a1i  = steps.a1_initial || {};
  const crit = steps.critique   || {};
  const a1ref = steps.a1_refined || {};
  const a2f  = steps.a2_final   || {};

  const tagList = (arr, tone) => (arr && arr.length
    ? arr.map(x => '<span class="badge badge-' + (tone || "gray") + '" style="margin:2px 4px 2px 0">' + App.esc(x) + '</span>').join("")
    : "");

  const correctionChips = corrs => {
    if (!corrs || !Object.keys(corrs).length) return "";
    return '<div style="margin-top:10px;display:flex;flex-wrap:wrap;gap:6px">' +
      Object.entries(corrs).map(([k, v]) => {
        const delta = (v.corrected_score || 0) - (v.agent1_score || 0);
        const sign = delta >= 0 ? "+" : "";
        const cls = delta >= 0 ? "badge-green" : "badge-red";
        return '<span class="badge ' + cls + '">' + App.esc(k.replace(/_/g, " ")) + ' ' + sign + delta + '</span>';
      }).join("") + '</div>';
  };

  const stepsList = arr => (arr && arr.length
    ? '<ol style="margin:8px 0 0 16px;padding:0;font-size:13.5px;color:var(--ink-2);line-height:1.7">' +
        arr.map(s => '<li>' + App.esc(s) + '</li>').join("") + '</ol>'
    : "");

  const agentStep = (num, icon, title, subtitle, body, accent) =>
    '<div class="pipeline-step" style="--accent:' + accent + '">' +
      '<div class="ps-header">' +
        '<div class="ps-num" style="background:' + accent + '">' + num + '</div>' +
        '<div class="ps-title">' + App.icon(icon, { size: 15 }) + title +
          (subtitle ? '<span class="ps-sub">' + App.esc(subtitle) + '</span>' : '') +
        '</div>' +
      '</div>' +
      '<div class="ps-body">' + body + '</div>' +
    '</div>';

  const s1Body =
    '<p class="ps-text">' + App.esc(a1i.reasoning || "—") + '</p>' +
    (a1i.key_inclusion_factors && a1i.key_inclusion_factors.length ? '<div class="ps-label">Inclusion signals</div>' + tagList(a1i.key_inclusion_factors, "green") : "") +
    (a1i.data_gaps && a1i.data_gaps.length ? '<div class="ps-label" style="margin-top:8px">Data gaps identified</div>' + tagList(a1i.data_gaps, "amber") : "");

  const critFlags = crit.critical_flags && crit.critical_flags.length
    ? '<div class="ps-label" style="margin-top:8px;color:var(--red)">Critical flags</div>' + tagList(crit.critical_flags, "red") : "";
  const s2Body =
    '<p class="ps-text">' + App.esc(crit.reasoning || "—") + '</p>' +
    correctionChips(crit.score_corrections) +
    (crit.data_gaps && crit.data_gaps.length ? '<div class="ps-label" style="margin-top:8px">Gaps to retrieve</div>' + tagList(crit.data_gaps, "amber") : "") +
    critFlags;

  const s3Body =
    '<p class="ps-text">' + App.esc(a1ref.reasoning || "—") + '</p>' +
    (a1ref.key_inclusion_factors && a1ref.key_inclusion_factors.length ? '<div class="ps-label">Updated inclusion signals</div>' + tagList(a1ref.key_inclusion_factors, "green") : "") +
    (a1ref.data_gaps && a1ref.data_gaps.length ? '<div class="ps-label" style="margin-top:8px">Remaining gaps</div>' + tagList(a1ref.data_gaps, "amber") : "");

  const confBadge = a2f.confidence ? '<span class="badge badge-blue" style="margin-left:8px">' + App.esc(a2f.confidence) + ' confidence</span>' : "";
  const s4Body =
    '<p class="ps-text">' + App.esc(a2f.reasoning || "—") + '</p>' +
    correctionChips(a2f.score_corrections) +
    (a2f.recruiter_message ? '<div class="ps-recruiter-msg">' + App.icon("send", { size: 14 }) + App.esc(a2f.recruiter_message) + '</div>' : "") +
    ((r.coordinator_notes || a2f.coordinator_notes) ? '<div class="ps-coord-notes">' + App.icon("clipboard", { size: 14 }) + '<b>Coordinator notes: </b>' + App.esc(r.coordinator_notes || a2f.coordinator_notes) + '</div>' : "") +
    (a2f.next_steps && a2f.next_steps.length ? '<div class="ps-label" style="margin-top:10px">Recommended next steps</div>' + stepsList(a2f.next_steps) : "");

  return '<div class="card"><div class="card-pad">' +
    App._resultHeader(r, patient, trial) +
    '<div class="score-grid" style="margin-bottom:22px">' + App._scoreGrid(r.scores || {}) + '</div>' +
    '<div class="pipeline-label">' + App.icon("sparkle", { size: 14 }) + '2-Agent Pipeline · 4 steps</div>' +
    agentStep(1, "microscope", "Agent 1 — Initial Assessment", "top-K retrieval · focused context", s1Body, "var(--indigo-600)") +
    '<div class="pipeline-connector"></div>' +
    agentStep(2, "scale", "Agent 2 — Critique", "identifies data gaps", s2Body, "var(--amber)") +
    '<div class="pipeline-connector pipeline-connector-retrieval">' + App.icon("search", { size: 12 }) + 'gap-filling retrieval</div>' +
    agentStep(3, "microscope", "Agent 1 — Refinement", "gap-filling context applied", s3Body, "var(--indigo-600)") +
    '<div class="pipeline-connector"></div>' +
    agentStep(4, "flag", "Agent 2 — Final Verdict" + confBadge, "recommended action", s4Body, "var(--green)") +
    App._coordDecisionBar(r) +
  '</div></div>';
};

App._wireCoordDecision = function (r, patient, trial) {
  const bar = document.getElementById("coordDecision");
  if (!bar) return;

  const resolve = (accepted) => {
    const name   = patient ? patient.name : "Patient";
    const code   = trial   ? trial.code + " " + trial.phase : "trial";
    const icon   = accepted ? App.icon("check", { size: 18 }) : App.icon("x", { size: 18 });
    const label  = accepted ? "Accepted — proceeding to recruitment" : "Rejected — patient disqualified";
    const cls    = accepted ? "cd-resolved cd-resolved-accept" : "cd-resolved cd-resolved-reject";
    const note   = accepted
      ? "You have overridden the pipeline recommendation and approved " + name + " for " + code + ". Contact the patient to schedule the consent visit."
      : "You have overridden the pipeline recommendation and disqualified " + name + " from " + code + ". This decision has been recorded.";

    bar.innerHTML =
      '<div class="' + cls + '">' +
        '<div class="cd-res-icon">' + icon + '</div>' +
        '<div>' +
          '<div class="cd-res-label">' + label + '</div>' +
          '<div class="cd-res-note">' + App.esc(note) + '</div>' +
        '</div>' +
      '</div>';

    App.toast(accepted ? "Decision recorded — patient accepted for recruitment." : "Decision recorded — patient disqualified.", accepted ? "success" : "info");
  };

  document.getElementById("cdAccept").addEventListener("click", () => resolve(true));
  document.getElementById("cdReject").addEventListener("click", () => resolve(false));
};

/* ---------------------------------------------------------------------------
   Reminders
   --------------------------------------------------------------------------- */
App.renderCoordReminders = async function () {
  App._coord("#/app/reminders", "Reminders", "Loading…",
    '<div class="card"><div class="card-pad"><div class="placeholder"><span class="spinner dark"></span><p style="margin-top:12px">Loading reminders…</p></div></div></div>');

  let due = null, upcoming = null;
  try { due = await App.api("/reminders/due"); } catch (e) {}
  try { upcoming = await App.api("/reminders/upcoming?days_ahead=14"); } catch (e) {}

  const norm = (x, fallbackIcon) => ({
    id: x.id, title: x.reminder_type || x.title || "Reminder",
    who: x.patient_name || x.who || "", t1: x.due_label || x.t1 || "", t2: x.due_time || x.t2 || "", icon: fallbackIcon
  });

  const dueList = (Array.isArray(due) && due.length ? due.map(d => norm(d, "bell")) :
    App.data.coordReminders.slice(0, 2).map((r, i) => ({ ...r, id: "demo-due-" + i })));
  const upList = (Array.isArray(upcoming) && upcoming.length ? upcoming.map(d => norm(d, "calendar")) :
    App.data.coordReminders.map((r, i) => ({ ...r, id: "demo-up-" + i })));

  const done = App.getRemindersDone();
  const isDone = id => done[id] != null;
  const rowStyled = (r, withFire) => {
    const d = isDone(r.id);
    return '<div class="li" id="rem-' + App.esc(r.id) + '" style="' + (d ? 'opacity:.4;pointer-events:none' : '') + '">' +
      '<div class="li-ic">' + App.icon(r.icon || "bell", { size: 19 }) + '</div>' +
      '<div class="li-main"><b>' + App.esc(r.title) + '</b><span>' + App.esc(r.who) + '</span></div>' +
      '<div class="li-right" style="display:flex;align-items:center;gap:8px">' +
        '<div style="text-align:right"><div class="t1">' + App.esc(r.t1) + '</div><div class="t2">' + App.esc(r.t2) + '</div></div>' +
        (withFire ? '<button class="btn btn-soft btn-sm" data-act="fire" data-id="' + App.esc(r.id) + '">Send</button>' : '') +
        '<button class="btn btn-light btn-sm" data-act="complete" data-id="' + App.esc(r.id) + '">Done</button>' +
        '<button class="btn btn-light btn-sm" data-act="dismiss" data-id="' + App.esc(r.id) + '">' + App.icon("x", { size: 14 }) + '</button>' +
      '</div></div>';
  };

  const html =
    '<div class="grid-2">' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Due Now</h3></div>' + (dueList.map(r => rowStyled(r, true)).join("") || '<div class="empty">Nothing due right now.</div>') + '</div></div>' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Upcoming</h3></div>' + upList.map(r => rowStyled(r, false)).join("") + '</div></div>' +
    '</div>';

  // Clear the live badge — coordinator is now reviewing reminders
  App._reminderBadge = 0;
  App._coord("#/app/reminders", "Reminders", dueList.length + " due now · " + upList.length + " upcoming", html);

  App.qsa("[data-act]").forEach(b => b.addEventListener("click", async () => {
    const id = b.getAttribute("data-id"), act = b.getAttribute("data-act");
    const verb = { fire: "fire", complete: "complete", dismiss: "dismiss" }[act];
    if (!String(id).startsWith("demo")) { try { await App.api("/reminders/" + id + "/" + verb, { method: "POST" }); } catch (e) {} }
    App.markReminderDone(id, act);
    App.toast(act === "fire" ? "Reminder sent" : act === "complete" ? "Marked complete" : "Reminder dismissed", "success");
    const li = b.closest(".li"); if (li) { li.style.opacity = ".4"; li.style.pointerEvents = "none"; }
  }));
};

/* ---------------------------------------------------------------------------
   Reports (styled to match — not in mockups)
   --------------------------------------------------------------------------- */
App.renderCoordReports = function () {
  const d = App.data;
  const totalEnrolled = d.trials.reduce((s, t) => s + t.enrolled, 0);
  const totalTarget = d.trials.reduce((s, t) => s + t.target, 0);

  const stat = (ic, num, lbl) =>
    '<div class="stat card"><div class="top"><div class="si">' + App.icon(ic, { size: 24 }) + '</div>' +
    '<div><div class="num">' + num + '</div><div class="lbl">' + lbl + '</div></div></div></div>';

  const bars = d.trials.map(t => {
    const pct = Math.round(t.enrolled / t.target * 100);
    return '<div style="margin-bottom:16px"><div style="display:flex;justify-content:space-between;font-size:13.5px;margin-bottom:6px"><b>' + App.esc(t.code + " " + t.phase) + '</b><span class="muted">' + t.enrolled + ' / ' + t.target + ' (' + pct + '%)</span></div>' +
      '<div class="bar" style="height:10px"><i style="width:' + pct + '%"></i></div></div>';
  }).join("");

  const html =
    '<div class="page-head">' +
    '<button class="btn btn-light" id="repExport">' + App.icon("download", { size: 16 }) + 'Export CSV</button></div>' +
    '<div class="stat-grid">' + stat("users", totalEnrolled, "Total Enrolled") + stat("flask", d.trials.length, "Active Trials") +
      stat("clipboard", "18", "Assessments This Month") + stat("chart", Math.round(totalEnrolled / totalTarget * 100) + "%", "Avg. Enrollment") + '</div>' +
    '<div class="grid-2u" style="margin-top:18px">' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Enrollment by Trial</h3></div>' + bars + '</div></div>' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Study Activity</h3></div>' +
        '<div class="li"><div class="li-ic">' + App.icon("check", { size: 19 }) + '</div><div class="li-main"><b>12 assessments completed</b><span>This week</span></div></div>' +
        '<div class="li"><div class="li-ic">' + App.icon("user", { size: 19 }) + '</div><div class="li-main"><b>6 new participants screened</b><span>This week</span></div></div>' +
        '<div class="li"><div class="li-ic">' + App.icon("calendar", { size: 19 }) + '</div><div class="li-main"><b>24 visits scheduled</b><span>Next 14 days</span></div></div>' +
        '<div class="li"><div class="li-ic">' + App.icon("alert", { size: 19 }) + '</div><div class="li-main"><b>4 urgent flags</b><span>Awaiting review</span></div></div>' +
      '</div></div>' +
    '</div>';

  App._coord("#/app/reports", "Reports", "A snapshot of enrollment and study activity.", html);
  App.qs("#repExport").addEventListener("click", () => {
    const rows = [["Trial ID", "Phase", "Title", "Status", "Enrolled", "Target", "Progress %"]];
    d.trials.forEach(t => rows.push([t.code, t.phase, t.title, t.status, t.enrolled, t.target, Math.round(t.enrolled / t.target * 100) + "%"]));
    const csv = rows.map(r => r.map(c => '"' + String(c).replace(/"/g, '""') + '"').join(",")).join("\n");
    const a = document.createElement("a");
    a.href = "data:text/csv;charset=utf-8," + encodeURIComponent(csv);
    a.download = "trial_report_" + new Date().toISOString().slice(0, 10) + ".csv";
    a.click();
  });
};

/* ---------------------------------------------------------------------------
   Documents (coordinator library — styled to match)
   --------------------------------------------------------------------------- */
App.renderCoordDocuments = function () {
  const docs = [
    { icon: "fileText", title: "Master Protocol — BTA-101 v2.1", meta: "PDF · 2.4 MB · Updated May 2, 2024", badge: ["Active", "green"] },
    { icon: "shield", title: "Informed Consent Form Template", meta: "DOCX · 180 KB · Updated Apr 18, 2024", badge: ["Active", "green"] },
    { icon: "clipboard", title: "Case Report Form (CRF)", meta: "PDF · 920 KB · Updated Apr 10, 2024", badge: ["Active", "green"] },
    { icon: "flask", title: "Lab Manual & Specimen Handling", meta: "PDF · 1.1 MB · Updated Mar 28, 2024", badge: ["Active", "green"] },
    { icon: "alert", title: "Safety Reporting SOP", meta: "PDF · 640 KB · Updated Mar 14, 2024", badge: ["Review", "amber"] },
    { icon: "book", title: "Investigator Brochure", meta: "PDF · 3.6 MB · Updated Feb 20, 2024", badge: ["Archived", "gray"] }
  ];
  const rows = docs.map(d =>
    '<div class="doc-item"><div class="dcheck completed" style="background:var(--indigo-50);color:var(--indigo-600)">' + App.icon(d.icon, { size: 18 }) + '</div>' +
    '<div class="dmain"><b>' + App.esc(d.title) + '</b><p>' + App.esc(d.meta) + '</p></div>' +
    '<div class="dright"><span class="badge badge-' + d.badge[1] + '">' + d.badge[0] + '</span>' +
    '<button class="btn btn-light btn-sm" data-dl="' + App.esc(d.title) + '">' + App.icon("download", { size: 15 }) + 'Download</button></div></div>'
  ).join("");

  const html =
    '<div class="page-head">' +
    '<button class="btn btn-primary" id="docUpload">' + App.icon("upload", { size: 16 }) + 'Upload Document</button>' +
    '<input type="file" id="docFileInput" style="display:none" multiple></div>' +
    '<div style="display:flex;flex-direction:column;gap:12px">' + rows + '</div>';

  App._coord("#/app/documents", "Documents", "Study documents shared across your team.", html);
  App.qs("#docUpload").addEventListener("click", () => App.qs("#docFileInput").click());
  App.qs("#docFileInput").addEventListener("change", function () {
    if (!this.files.length) return;
    const names = Array.from(this.files).map(f => f.name).join(", ");
    App.toast("Uploaded: " + names, "success");
    this.value = "";
  });
  App.qsa("[data-dl]").forEach(b => b.addEventListener("click", () => {
    const title = b.getAttribute("data-dl");
    const csv = '"Document Title"\n"' + title.replace(/"/g, '""') + '"';
    const a = document.createElement("a");
    a.href = "data:text/plain;charset=utf-8," + encodeURIComponent(title + "\n(Demo download — actual file not available in this environment)");
    a.download = title.replace(/[^a-z0-9]/gi, "_").toLowerCase() + ".txt";
    a.click();
    App.toast("Downloading: " + title, "info");
  }));
};

/* ---------------------------------------------------------------------------
   Messages (coordinator — thread list)
   --------------------------------------------------------------------------- */
App.renderCoordMessages = function () {
  const threads = [
    { name: "John Smith", time: "10 min ago", text: "Thanks — I'll bring my updated medication list to the next visit.", unread: true },
    { name: "Maria Rodriguez", time: "1 hr ago", text: "Can we reschedule my Week 4 assessment to the afternoon?", unread: true },
    { name: "David Wilson", time: "Yesterday", text: "Lab results uploaded. Let me know if you need anything else.", unread: false },
    { name: "Aisha Lee", time: "May 14", text: "Feeling much better this week, no new side effects to report.", unread: false },
    { name: "Robert Brown", time: "May 13", text: "Following up on the neutropenia flag from last visit.", unread: false }
  ];
  const list = threads.map(t =>
    '<div class="thread' + (t.unread ? " unread" : "") + '" data-thread="' + App.esc(t.name) + '">' +
    '<div class="avatar" style="background:' + App.colorFor(t.name) + '">' + App.esc(App.initials(t.name)) + '</div>' +
    '<div class="tw"><div class="th-top"><b>' + App.esc(t.name) + '</b><span>' + App.esc(t.time) + '</span></div>' +
    '<p>' + App.esc(t.text) + '</p></div>' + (t.unread ? '<span class="dot" style="background:var(--indigo-600);align-self:center"></span>' : '') + '</div>'
  ).join("");

  const unreadCount = threads.filter(t => t.unread).length;
  const html =
    '<div class="page-head">' +
    '<button class="btn btn-primary" id="newMsg">' + App.icon("plus", { size: 16 }) + 'New Message</button></div>' +
    '<div style="display:flex;flex-direction:column;gap:12px">' + list + '</div>';

  const coordThreadData = threads;
  App._coord("#/app/messages", "Messages", unreadCount + " unread conversation" + (unreadCount !== 1 ? "s" : ""), html);
  App.qs("#newMsg").addEventListener("click", () => {
    App.modal(
      '<div class="modal-hd"><h3>' + App.icon("send", { size: 18 }) + ' New Message</h3>' +
      '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", { size: 16 }) + '</button></div>' +
      '<div class="modal-body">' +
      '<div class="field"><label class="field-label">To (Patient)</label>' +
      '<select class="input" id="msgTo">' + App.data.patients.map(p => '<option>' + App.esc(p.name) + '</option>').join("") + '</select></div>' +
      '<div class="field"><label class="field-label">Message</label><textarea class="input" id="msgBody" rows="4" placeholder="Type your message…"></textarea></div>' +
      '</div>' +
      '<div class="modal-footer"><button class="btn btn-light" id="modalCloseBtn2">Cancel</button>' +
      '<button class="btn btn-primary" id="msgSendBtn">' + App.icon("send", { size: 16 }) + 'Send</button></div>'
    );
    document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
    document.getElementById("modalCloseBtn2").addEventListener("click", App.closeModal);
    document.getElementById("msgSendBtn").addEventListener("click", () => {
      const body = document.getElementById("msgBody");
      if (!body || !body.value.trim()) return App.toast("Please write a message first", "error");
      App.toast("Message sent", "success"); App.closeModal();
    });
  });
  App.qsa("[data-thread]").forEach(t => t.addEventListener("click", () => {
    const name = t.getAttribute("data-thread");
    const thread = coordThreadData.find(x => x.name === name);
    if (!thread) return;
    App.modal(
      '<div class="modal-hd">' +
      '<div style="display:flex;align-items:center;gap:10px">' +
      '<div class="avatar" style="background:' + App.colorFor(name) + ';width:36px;height:36px;font-size:13px">' + App.esc(App.initials(name)) + '</div>' +
      '<h3>' + App.esc(name) + '</h3></div>' +
      '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", { size: 16 }) + '</button></div>' +
      '<div class="modal-body">' +
      '<div class="msg-thread"><div style="display:flex;flex-direction:column;align-items:flex-start">' +
      '<div class="msg-from">' + App.esc(name) + '</div>' +
      '<div class="msg-bubble them">' + App.esc(thread.text) + '</div>' +
      '<div style="font-size:11px;color:var(--muted);margin-top:3px">' + App.esc(thread.time) + '</div>' +
      '</div></div>' +
      '<div class="msg-compose"><input class="input" id="msgReplyInput" placeholder="Type a reply…">' +
      '<button class="btn btn-primary btn-sm" id="msgSendBtn">' + App.icon("send", { size: 14 }) + 'Send</button></div>' +
      '</div>'
    );
    document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
    document.getElementById("msgSendBtn").addEventListener("click", () => {
      const inp = document.getElementById("msgReplyInput");
      if (!inp || !inp.value.trim()) return;
      const thread = document.querySelector(".msg-thread");
      const bubble = document.createElement("div");
      bubble.style.cssText = "display:flex;flex-direction:column;align-items:flex-end;margin-top:10px";
      bubble.innerHTML = '<div class="msg-bubble me">' + App.esc(inp.value.trim()) + '</div>' +
        '<div style="font-size:11px;color:var(--muted);margin-top:3px">Just now</div>';
      thread.appendChild(bubble);
      thread.scrollTop = thread.scrollHeight;
      inp.value = "";
    });
  }));
};

/* ---------------------------------------------------------------------------
   Settings (coordinator)
   --------------------------------------------------------------------------- */
App.renderCoordSettings = function () {
  const s = App.getSettings();
  const rowToggle = (id, title, desc, on) =>
    '<div class="settings-row"><div class="sr-text"><b>' + title + '</b><p>' + desc + '</p></div>' +
    '<label class="switch"><input type="checkbox" id="' + id + '"' + (on ? " checked" : "") + '><span class="track"></span></label></div>';

  const html =
    '<div class="card" style="max-width:760px"><div class="card-pad"><div class="card-hd"><h3>Notifications</h3></div>' +
      rowToggle("cNotif", "In-app notifications", "Show announcements and alerts inside the dashboard.", s.notifications) +
      rowToggle("cEmail", "Email notifications", "Receive a daily digest and urgent alerts by email.", s.email) +
      rowToggle("cAppt", "Assessment & visit reminders", "Be reminded about upcoming assessments and visits.", s.appointmentReminders) +
    '</div></div>' +
    '<div class="card" style="max-width:760px;margin-top:18px"><div class="card-pad"><div class="card-hd"><h3>Preferences</h3></div>' +
      '<div class="settings-row"><div class="sr-text"><b>Display name</b><p>Shown across the staff portal.</p></div>' +
      '<input class="input" id="cName" value="' + App.esc(App.data.coordinator.name) + '" style="max-width:240px"></div>' +
    '</div></div>' +
    '<div style="max-width:760px;margin-top:18px"><button class="btn btn-primary" id="cSave">Save changes</button></div>';

  App._coord("#/app/settings", "Settings", "Manage your notifications and preferences.", html);
  App.qs("#cSave").addEventListener("click", () => {
    s.notifications = App.qs("#cNotif").checked; s.email = App.qs("#cEmail").checked; s.appointmentReminders = App.qs("#cAppt").checked;
    App.saveSettings(s); App.toast("Settings saved", "success");
  });
};

/* ---------------------------------------------------------------------------
   Account (coordinator)
   --------------------------------------------------------------------------- */
App.renderCoordAccount = function () {
  const c = App.data.coordinator;
  const html =
    '<div class="card" style="max-width:680px"><div class="card-pad">' +
      '<div style="display:flex;align-items:center;gap:16px;margin-bottom:22px">' +
        '<div class="avatar lg" style="background:' + App.colorFor(c.name) + '">' + App.esc(App.initials(c.name)) + '</div>' +
        '<div><b style="font-size:17px">' + App.esc(c.name) + '</b><div class="muted" style="font-size:13.5px">' + App.esc(c.role) + '</div></div></div>' +
      '<div class="field-grid">' +
        '<div class="field"><label class="field-label">Full Name</label><input class="input" id="acName" value="' + App.esc(c.name) + '"></div>' +
        '<div class="field"><label class="field-label">Role</label><input class="input" value="' + App.esc(c.role) + '"></div>' +
      '</div>' +
      '<div class="field"><label class="field-label">Email</label><input class="input" value="emily.carter@betterahead.org"></div>' +
      '<div class="field"><label class="field-label">Phone</label><input class="input" value="(617) 555-0100"></div>' +
      '<button class="btn btn-primary" id="acSave">Save changes</button>' +
    '</div></div>';

  App._coord("#/app/account", "My Account", "Your profile details.", html);
  App.qs("#acSave").addEventListener("click", () => App.toast("Profile updated", "success"));
};
