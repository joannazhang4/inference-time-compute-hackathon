/* ============================================================================
   patient.js — participant portal pages
   ========================================================================== */
window.App = window.App || {};

App._pt = function (active, title, subtitle, html) {
  App._set(App.shell("patient", active, title, subtitle, html));
  App.wireChrome("patient");
};

/* shared: trial progress stepper */
App._stepper = function () {
  const line = '<div class="pline" style="left:10%;right:10%"></div>';
  const steps = App.data.trialSteps.map(s =>
    '<div class="pstep ' + (s.state === "done" ? "done" : s.state === "active" ? "active" : "") + '">' +
    '<div class="pc">' + App.icon(s.icon, { size: 24 }) + '</div>' +
    '<div class="pt">' + App.esc(s.name) + '</div><div class="pd">' + App.esc(s.date) + '</div></div>'
  ).join("");
  return '<div class="progress-steps">' + line + steps + '</div>';
};

/* ---------------------------------------------------------------------------
   Home
   --------------------------------------------------------------------------- */
App.renderPatientHome = function () {
  const d = App.data;

  const progressCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>My Trial Progress</h3></div>' +
    App._stepper() +
    '<div class="note-card"><div class="nic">' + App.icon("heart", { size: 20 }) + '</div>' +
    '<div><b>Your participation makes a difference.</b><p>Every step you take helps advance science and improve lives.</p>' +
    '<a class="link" data-link="#/portal/trial" style="margin-top:6px;display:inline-block">Learn more about the study ' + App.icon("chevRight", { size: 14 }) + '</a></div></div>' +
    '</div></div>';

  const a = d.nextAppointment;
  const apptCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Next Appointment</h3></div>' +
    '<div class="appt"><div class="ap-when"><div class="ac">' + App.icon("calendar", { size: 24 }) + '</div>' +
    '<div><b>' + App.esc(a.date) + '</b><span>' + App.esc(a.type) + '</span></div></div>' +
    '<div class="ap-loc">' + App.icon("pin", { size: 18 }) + '<div>' + App.esc(a.place) + '<br>' + App.esc(a.address) + '</div></div>' +
    '<button class="btn btn-primary btn-block" id="apptDetails" style="margin-top:18px">View Appointment Details</button>' +
    '<button class="btn btn-ghost btn-block" id="apptCal" style="margin-top:10px;color:var(--indigo-600)">' + App.icon("calendarPlus", { size: 18 }) + 'Add to calendar</button>' +
    '</div></div></div>';

  const tasks = d.patientTasks.map(t =>
    '<div class="task"><div class="tk-ic" style="background:var(--' + t.tone + '-bg);color:var(--' + t.tone + ')">' + App.icon(t.icon, { size: 20 }) + '</div>' +
    '<div class="tk-main"><b>' + App.esc(t.title) + '</b><span>' + App.esc(t.due) + '</span></div>' +
    '<span class="tk-arrow">' + App.icon("chevRight", { size: 18 }) + '</span></div>'
  ).join("");
  const tasksCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>My Tasks</h3><a class="link" data-link="#/portal/tasks">View all</a></div>' + tasks + '</div></div>';

  const msgs = d.patientMessages.map(m =>
    '<div class="msg"><div class="avatar" style="background:' + (m.color || App.colorFor(m.from)) + '">' + App.esc(m.initials || App.initials(m.from)) + '</div>' +
    '<div class="mw"><div class="mt"><b>' + App.esc(m.from) + '</b><span>' + App.esc(m.time) + '</span></div><p>' + App.esc(m.text) + '</p></div></div>'
  ).join("");
  const msgCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Messages</h3><a class="link" data-link="#/portal/messages">View all</a></div>' + msgs +
    '<div style="margin-top:12px"><a class="link" data-link="#/portal/messages">Have a question? Send us a message.</a></div></div></div>';

  const studyCard =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Study Information</h3></div>' +
    '<div class="study-ill">' + App.illustration() + '</div>' +
    '<p style="font-size:14px;color:var(--ink-2);line-height:1.6">' + App.esc(d.studyInfo) + '</p>' +
    '<a class="link" data-link="#/portal/trial" style="margin-top:12px;display:inline-block">View full study details ' + App.icon("chevRight", { size: 14 }) + '</a></div></div>';

  const privacy =
    '<div class="privacy"><div class="pi">' + App.icon("shield", { size: 22 }) + '</div>' +
    '<div><b>Your privacy is our priority.</b><p>Your personal health information is protected by strict privacy and security measures.</p></div>' +
    '<a class="link" data-link="#/portal/resources">Learn more about privacy ' + App.icon("chevRight", { size: 14 }) + '</a></div>';

  const emergency = '<div class="emergency">For emergency medical concerns, contact the study team or call 911.</div>';

  const html =
    '<div class="grid-2u">' + progressCard + apptCard + '</div>' +
    '<div class="grid-3" style="margin-top:18px">' + tasksCard + msgCard + studyCard + '</div>' +
    '<div style="margin-top:18px">' + privacy + '</div>' +
    '<div style="margin-top:14px">' + emergency + '</div>';

  App._pt("#/portal", "Welcome back, " + App.data.participant.name + "!", "Thank you for being part of our mission to advance medical research.", html);
  App.qs("#apptDetails").addEventListener("click", () => App.go("#/portal/appointments"));
  App.qs("#apptCal").addEventListener("click", () => App.toast("Appointment added to your calendar", "success"));
};

/* ---------------------------------------------------------------------------
   My Trial
   --------------------------------------------------------------------------- */
App.renderPatientTrial = function () {
  const facts = [
    ["flask", "Study", "BTA-101 Phase 2"],
    ["clipboard", "Condition", "Moderate Rheumatoid Arthritis"],
    ["users", "Sponsor", "BetterAhead Therapeutics"],
    ["pin", "Site", "BetterAhead Research Center, Boston, MA"]
  ];
  const factRows = facts.map(f =>
    '<div class="li"><div class="li-ic">' + App.icon(f[0], { size: 19 }) + '</div><div class="li-main"><span>' + f[1] + '</span><b style="display:block">' + App.esc(f[2]) + '</b></div></div>'
  ).join("");

  const html =
    '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Progress</h3></div>' + App._stepper() + '</div></div>' +
    '<div class="grid-2u" style="margin-top:18px">' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>About This Study</h3></div>' +
      '<div class="study-ill">' + App.illustration() + '</div>' +
      '<p style="font-size:14px;color:var(--ink-2);line-height:1.7">' + App.esc(App.data.studyInfo) + ' This study runs over 24 weeks with regular visits to monitor safety, symptoms, and treatment response.</p></div></div>' +
      '<div class="card"><div class="card-pad"><div class="card-hd"><h3>Study Details</h3></div>' + factRows + '</div></div>' +
    '</div>';

  App._pt("#/portal/trial", "My Trial", "Everything about the study you're part of.", html);
};

/* ---------------------------------------------------------------------------
   Appointments
   --------------------------------------------------------------------------- */
App.renderPatientAppointments = function () {
  const calAdded = App.getCalAdded();
  const card = ap => {
    const up = ap.status === "Upcoming";
    const added = calAdded.includes(ap.date);
    return '<div class="card"><div class="card-pad" style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">' +
      '<div class="ac" style="width:50px;height:50px;border-radius:13px;background:var(--indigo-50);color:var(--indigo-600);display:flex;align-items:center;justify-content:center;flex:none">' + App.icon("calendar", { size: 24 }) + '</div>' +
      '<div style="flex:1;min-width:180px"><b style="font-size:16px">' + App.esc(ap.date) + ' · ' + App.esc(ap.time) + '</b>' +
      '<div class="muted" style="font-size:13.5px;margin-top:2px">' + App.esc(ap.type) + ' — ' + App.esc(ap.place) + '</div></div>' +
      '<span class="badge ' + (up ? "badge-blue" : "badge-gray") + '">' + App.esc(ap.status) + '</span>' +
      (up ? '<button class="btn ' + (added ? "btn-soft" : "btn-light") + ' btn-sm" data-cal="' + App.esc(ap.date) + '"' + (added ? ' disabled' : '') + '>' + App.icon(added ? "check" : "calendarPlus", { size: 15 }) + (added ? 'Added to calendar' : 'Add to calendar') + '</button>' : '') +
      '</div></div>';
  };
  const ups = App.data.patientAppointments.filter(a => a.status === "Upcoming");
  const past = App.data.patientAppointments.filter(a => a.status !== "Upcoming");

  const html =
    '<div class="doc-group-label"><span>Upcoming</span><span class="gl-line"></span></div>' +
    '<div style="display:flex;flex-direction:column;gap:12px;margin-bottom:22px">' + ups.map(card).join("") + '</div>' +
    '<div class="doc-group-label"><span>Past</span><span class="gl-line"></span></div>' +
    '<div style="display:flex;flex-direction:column;gap:12px">' + past.map(card).join("") + '</div>';

  App._pt("#/portal/appointments", "Appointments", ups.length + " upcoming · " + past.length + " completed", html);
  App.qsa("[data-cal]").forEach(b => b.addEventListener("click", () => {
    const date = b.getAttribute("data-cal");
    App.addToCalendar(date);
    b.innerHTML = App.icon("check", { size: 15 }) + 'Added to calendar';
    b.className = "btn btn-soft btn-sm";
    b.disabled = true;
    App.toast("Appointment added to your calendar", "success");
  }));
};

/* ---------------------------------------------------------------------------
   Tasks
   --------------------------------------------------------------------------- */
App.renderPatientTasks = function () {
  const tasks = App.data.patientTasks.concat([
    { icon: "fileText", tone: "blue", title: "Sign Updated Consent (v2.1)", due: "Due May 20, 2024" },
    { icon: "calendar", tone: "violet", title: "Confirm Week 6 Visit", due: "Due May 14, 2024" }
  ]);
  const doneTasks = App.getDoneTasks();
  const rows = tasks.map((t, i) => {
    const done = doneTasks.includes(i);
    return '<div class="task" data-task="' + i + '" style="' + (done ? "opacity:.45" : "") + '">' +
      '<div class="tk-ic" style="background:var(--' + t.tone + '-bg);color:var(--' + t.tone + ')">' + App.icon(done ? "check" : t.icon, { size: 20 }) + '</div>' +
      '<div class="tk-main"><b>' + App.esc(t.title) + '</b><span>' + App.esc(t.due) + '</span></div>' +
      '<button class="btn btn-soft btn-sm" data-done="' + i + '"' + (done ? ' disabled' : '') + '>' + (done ? 'Done' : 'Mark done') + '</button></div>';
  }).join("");

  const html =
    '<div class="card"><div class="card-pad" style="display:flex;flex-direction:column;gap:6px">' + rows + '</div></div>';

  App._pt("#/portal/tasks", "Tasks", tasks.length + " tasks to keep your participation on track.", html);
  App.qsa("[data-done]").forEach(b => b.addEventListener("click", () => {
    const idx = parseInt(b.getAttribute("data-done"), 10);
    App.markTaskDone(idx);
    const row = b.closest(".task");
    row.style.opacity = ".45";
    b.textContent = "Done";
    b.disabled = true;
    const ic = row.querySelector(".tk-ic");
    if (ic) ic.innerHTML = App.icon("check", { size: 20 });
    App.toast("Task marked complete", "success");
  }));
};

/* ---------------------------------------------------------------------------
   Messages
   --------------------------------------------------------------------------- */
App._patientThreads = [
  { from: "Research Coordinator", time: "Yesterday", text: "Thank you for completing your survey! Let us know if you have any questions before your next visit.", unread: true,
    messages: [
      { side: "them", text: "Hi Jessica! Just checking in — how are you feeling after starting Week 4 of the treatment?", time: "May 8, 10:14 AM" },
      { side: "me", text: "Feeling okay, just a little tired some days.", time: "May 8, 2:30 PM" },
      { side: "them", text: "Thank you for completing your survey! Let us know if you have any questions before your next visit.", time: "Yesterday, 9:02 AM" }
    ]
  },
  { from: "Dr. Anderson", time: "May 8", text: "Your recent lab results are normal. Keep up the great work.", unread: false,
    messages: [
      { side: "them", text: "Your recent lab results are normal. Keep up the great work.", time: "May 8, 11:45 AM" }
    ]
  },
  { from: "Scheduling Team", time: "May 5", text: "Your Week 6 visit is confirmed for May 15 at 10:00 AM.", unread: false,
    messages: [
      { side: "them", text: "Your Week 6 visit is confirmed for May 15 at 10:00 AM at BetterAhead Research Center.", time: "May 5, 3:10 PM" }
    ]
  },
  { from: "Study Pharmacy", time: "Apr 30", text: "A refill of your study medication is ready for pickup.", unread: false,
    messages: [
      { side: "them", text: "A refill of your study medication is ready for pickup. Please collect it at your next visit.", time: "Apr 30, 9:00 AM" }
    ]
  }
];

App._openPatientThread = function (idx) {
  const t = App._patientThreads[idx];
  const bubbles = t.messages.map(m =>
    '<div style="display:flex;flex-direction:column;align-items:' + (m.side === "me" ? "flex-end" : "flex-start") + '">' +
    (m.side === "them" ? '<div class="msg-from">' + App.esc(t.from) + '</div>' : '') +
    '<div class="msg-bubble ' + m.side + '">' + App.esc(m.text) + '</div>' +
    '<div style="font-size:11px;color:var(--muted);margin-top:3px">' + App.esc(m.time) + '</div>' +
    '</div>'
  ).join("");

  App.modal(
    '<div class="modal-hd">' +
    '<div style="display:flex;align-items:center;gap:10px">' +
    '<div class="avatar" style="background:' + App.colorFor(t.from) + ';width:36px;height:36px;font-size:13px">' + App.esc(App.initials(t.from)) + '</div>' +
    '<h3>' + App.esc(t.from) + '</h3></div>' +
    '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", { size: 16 }) + '</button></div>' +
    '<div class="modal-body">' +
    '<div class="msg-thread">' + bubbles + '</div>' +
    '<div class="msg-compose">' +
    '<input class="input" id="msgReplyInput" placeholder="Type a reply…">' +
    '<button class="btn btn-primary btn-sm" id="msgSendBtn">' + App.icon("send", { size: 14 }) + 'Send</button>' +
    '</div></div>'
  );

  document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
  document.getElementById("msgSendBtn").addEventListener("click", () => {
    const inp = document.getElementById("msgReplyInput");
    const val = inp ? inp.value.trim() : "";
    if (!val) return App.toast("Please type a message first", "error");
    const thread = document.querySelector(".msg-thread");
    if (thread) {
      const bubble = document.createElement("div");
      bubble.style.cssText = "display:flex;flex-direction:column;align-items:flex-end";
      bubble.innerHTML = '<div class="msg-bubble me">' + App.esc(val) + '</div><div style="font-size:11px;color:var(--muted);margin-top:3px">Just now</div>';
      thread.appendChild(bubble);
      thread.scrollTop = thread.scrollHeight;
    }
    inp.value = "";
    App.toast("Message sent", "success");
  });
};

App._openPatientCompose = function () {
  App.modal(
    '<div class="modal-hd"><h3>' + App.icon("send", { size: 18 }) + ' New Message</h3>' +
    '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", { size: 16 }) + '</button></div>' +
    '<div class="modal-body">' +
    '<div class="field"><label class="field-label">To</label>' +
    '<select class="input" id="msgTo">' +
    '<option>Research Coordinator</option><option>Dr. Anderson</option><option>Scheduling Team</option><option>Study Pharmacy</option>' +
    '</select></div>' +
    '<div class="field"><label class="field-label">Message</label>' +
    '<textarea class="input" id="msgBody" rows="4" placeholder="Type your message here…"></textarea></div>' +
    '</div>' +
    '<div class="modal-footer">' +
    '<button class="btn btn-light" id="modalCloseBtn2">Cancel</button>' +
    '<button class="btn btn-primary" id="msgSendBtn">' + App.icon("send", { size: 16 }) + 'Send</button>' +
    '</div>'
  );
  document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
  document.getElementById("modalCloseBtn2").addEventListener("click", App.closeModal);
  document.getElementById("msgSendBtn").addEventListener("click", () => {
    const body = document.getElementById("msgBody");
    if (!body || !body.value.trim()) return App.toast("Please write a message before sending", "error");
    App.toast("Message sent", "success");
    App.closeModal();
  });
};

App.renderPatientMessages = function () {
  const threads = App._patientThreads;
  const list = threads.map((t, i) =>
    '<div class="thread' + (t.unread ? " unread" : "") + '" data-thread-idx="' + i + '" style="cursor:pointer">' +
    '<div class="avatar" style="background:' + App.colorFor(t.from) + '">' + App.esc(App.initials(t.from)) + '</div>' +
    '<div class="tw"><div class="th-top"><b>' + App.esc(t.from) + '</b><span>' + App.esc(t.time) + '</span></div><p>' + App.esc(t.text) + '</p></div>' +
    (t.unread ? '<span class="dot" style="background:var(--indigo-600);align-self:center"></span>' : '') + '</div>'
  ).join("");

  const html =
    '<div style="display:flex;justify-content:flex-end;margin-bottom:4px">' +
    '<button class="btn btn-primary" id="ptNewMsg">' + App.icon("send", { size: 16 }) + 'Send a message</button></div>' +
    '<div style="display:flex;flex-direction:column;gap:12px">' + list + '</div>';

  App._pt("#/portal/messages", "Messages", "Your conversations with the study team.", html);
  App.qs("#ptNewMsg").addEventListener("click", () => App._openPatientCompose());
  App.qsa("[data-thread-idx]").forEach(el => {
    el.addEventListener("click", () => {
      const idx = parseInt(el.getAttribute("data-thread-idx"), 10);
      App._openPatientThread(idx);
    });
  });
};

/* ---------------------------------------------------------------------------
   Documents — feature #1: checklist of what coordinators want
   --------------------------------------------------------------------------- */
App.renderPatientDocuments = function () {
  const docs = App.getDocs();
  const requiredTotal = docs.filter(d => d.required).length;
  const requiredDone = docs.filter(d => d.required && d.status === "completed").length;
  const frac = requiredTotal ? requiredDone / requiredTotal : 0;
  const C = 2 * Math.PI * 30;

  const ring =
    '<div class="ring-num"><svg width="70" height="70" viewBox="0 0 70 70">' +
    '<circle cx="35" cy="35" r="30" fill="none" stroke="#EAECF5" stroke-width="7"/>' +
    '<circle cx="35" cy="35" r="30" fill="none" stroke="var(--indigo-600)" stroke-width="7" stroke-linecap="round" stroke-dasharray="' + C.toFixed(1) + '" stroke-dashoffset="' + (C * (1 - frac)).toFixed(1) + '"/>' +
    '</svg><b>' + requiredDone + '/' + requiredTotal + '</b></div>';

  const summary =
    '<div class="card" style="margin-bottom:18px"><div class="card-pad"><div class="doc-summary">' + ring +
    '<div class="ds-text"><b>' + (frac === 1 ? "All required documents received 🎉" : requiredDone + " of " + requiredTotal + " required documents complete") + '</b>' +
    '<p>This is the checklist your study coordinator needs from you. Upload each item below — items still needed are listed first.</p></div></div></div></div>';

  // order: required+incomplete first, then completed, then optional
  const statusRank = s => s === "pending" ? 0 : s === "in_review" ? 1 : 2;
  const needed = docs.filter(d => d.required && d.status !== "completed").sort((a, b) => statusRank(a.status) - statusRank(b.status));
  const done = docs.filter(d => d.status === "completed");
  const optional = docs.filter(d => !d.required && d.status !== "completed");

  const statusBadge = s => s === "completed" ? '<span class="badge badge-green">' + App.icon("check", { size: 13 }) + 'Completed</span>'
    : s === "in_review" ? '<span class="badge badge-amber">' + App.icon("clock", { size: 13 }) + 'In review</span>'
    : '<span class="badge badge-gray">Required</span>';
  const checkIcon = s => s === "completed" ? App.icon("check", { size: 18 }) : s === "in_review" ? App.icon("clock", { size: 18 }) : "";

  const item = (d, n) =>
    '<div class="doc-item ' + d.status + '">' +
    '<div class="dnum">' + n + '</div>' +
    '<div class="dcheck ' + d.status + '">' + checkIcon(d.status) + '</div>' +
    '<div class="dmain"><b>' + App.esc(d.title) + (d.required ? '' : ' <span class="muted" style="font-weight:600;font-size:12px">(optional)</span>') + '</b><p>' + App.esc(d.desc) + (d.date ? ' · ' + App.esc(d.date) : '') + '</p></div>' +
    '<div class="dright">' + (d.status === "completed" ? statusBadge(d.status) : (d.status === "in_review" ? statusBadge(d.status) : '<span class="badge ' + (d.required ? "badge-gray" : "badge-violet") + '">' + (d.required ? "Required" : "Optional") + '</span>')) +
    (d.status !== "completed" ? '<button class="btn btn-primary btn-sm" data-upload="' + d.id + '">' + App.icon("upload", { size: 15 }) + (d.status === "in_review" ? "Re-upload" : "Upload") + '</button>' : '<button class="btn btn-light btn-sm" data-view="' + d.id + '">' + App.icon("eye", { size: 15 }) + 'View</button>') +
    '</div></div>';

  let n = 0;
  const group = (label, arr) => arr.length ? '<div class="doc-group-label"><span>' + label + '</span><span class="gl-line"></span></div>' +
    '<div style="display:flex;flex-direction:column;gap:12px;margin-bottom:20px">' + arr.map(d => item(d, ++n)).join("") + '</div>' : "";

  const html =
    summary +
    group("Still needed", needed) +
    group("Completed", done) +
    group("Optional", optional) +
    '<input type="file" id="docFile" accept=".pdf,.docx,.jpg,.png" hidden>';

  App._pt("#/portal/documents", "Documents", "Track and submit the documents your coordinator needs.", html);

  const fileInput = App.qs("#docFile");
  let pendingId = null;
  App.qsa("[data-upload]").forEach(b => b.addEventListener("click", () => { pendingId = b.getAttribute("data-upload"); fileInput.value = ""; fileInput.click(); }));
  App.qsa("[data-view]").forEach(b => b.addEventListener("click", () => App.toast("Opening document (demo)", "info")));
  fileInput.addEventListener("change", () => {
    if (!pendingId || !fileInput.files || !fileInput.files[0]) return;
    const docs2 = App.getDocs();
    const t = docs2.find(d => d.id === pendingId);
    if (t) { t.status = "in_review"; t.date = "Submitted just now"; App.saveDocs(docs2); }
    App.toast("Uploaded — your coordinator will review it shortly", "success");
    App.renderPatientDocuments();
  });
};

/* ---------------------------------------------------------------------------
   Resources
   --------------------------------------------------------------------------- */
App._resourceContent = {
  "About Your Study": {
    icon: "book",
    sections: [
      { heading: "Study Goals", body: "BTA-101 is a Phase 2 clinical trial investigating the safety and efficacy of BTA-101 in adults with moderate-to-severe rheumatoid arthritis. The goal is to determine whether BTA-101 reduces joint inflammation and improves quality of life compared to standard care." },
      { heading: "What to Expect", body: "You will attend scheduled study visits over approximately 12 weeks. At each visit, your coordinator will check your vitals, review symptoms, and collect lab samples. Some visits may require imaging or additional questionnaires." },
      { heading: "Study Phases", body: "The study is divided into a Screening Phase (2 weeks), Treatment Phase (8 weeks), and Follow-Up Phase (2 weeks). Your coordinator will walk you through each stage in advance." }
    ]
  },
  "Medication Guide": {
    icon: "pill",
    sections: [
      { heading: "How to Take Your Medication", body: "Take your study medication as directed by your coordinator — typically once daily with food. Do not skip doses without consulting the study team." },
      { heading: "Storage", body: "Store medication at room temperature (59–77°F / 15–25°C), away from moisture and direct sunlight. Keep out of reach of children." },
      { heading: "Missed Doses", body: "If you miss a dose, take it as soon as you remember — unless it's almost time for your next dose. Do not double up. Contact your coordinator if you miss more than 2 consecutive doses." }
    ]
  },
  "Managing Side Effects": {
    icon: "heart",
    sections: [
      { heading: "Common Side Effects", body: "Some participants experience mild fatigue, headache, or nausea during the first two weeks. These typically resolve on their own. Stay hydrated and rest as needed." },
      { heading: "When to Contact the Study Team", body: "Contact your coordinator immediately if you experience: severe or persistent vomiting, difficulty breathing, chest pain, allergic reactions (rash, swelling), or any side effect that feels serious or unusual." },
      { heading: "Emergency Contacts", body: "Study line: (617) 555-0100, Mon–Fri 8am–6pm. For after-hours emergencies, call 911 or go to your nearest emergency department." }
    ]
  },
  "Your Rights & Privacy": {
    icon: "shield",
    sections: [
      { heading: "Your Rights as a Participant", body: "You have the right to withdraw from the study at any time without penalty. Participation is completely voluntary. You are entitled to receive information about the study and ask questions at any time." },
      { heading: "How Your Data Is Protected", body: "Your personal and health data are stored securely and shared only with your care team and authorized regulatory bodies. Your identity is never shared publicly." },
      { heading: "HIPAA & Confidentiality", body: "All information collected is protected under HIPAA regulations. Data is de-identified for research reporting purposes. You may request a copy of your data at any time." }
    ]
  },
  "Visit Schedule": {
    icon: "calendar",
    sections: [
      { heading: "Upcoming Visits", body: "Your study schedule includes visits at: Screening (Week 0), Baseline (Week 1), Mid-Study (Week 4), End of Treatment (Week 8), and Follow-Up (Week 10 & 12). Check the Appointments tab for exact dates and times." },
      { heading: "What to Bring", body: "Bring a photo ID, your current medication list, and any health updates since your last visit. Wear comfortable clothing in case of physical assessments." },
      { heading: "Rescheduling", body: "If you need to reschedule a visit, contact your coordinator at least 48 hours in advance. Most visits have a ±3 day window of flexibility." }
    ]
  },
  "Get Support": {
    icon: "headset",
    sections: [
      { heading: "Contact Your Study Team", body: "Your study coordinator is available Monday–Friday, 8am–6pm. Call (617) 555-0100 or send a message through the Messages tab." },
      { heading: "Travel & Reimbursement", body: "BetterAhead provides travel reimbursement for eligible study visits. Submit your receipts through the Documents tab or ask your coordinator for the reimbursement form." },
      { heading: "Additional Resources", body: "Visit the Support tab for FAQs, live chat, and emergency guidance. We're here to help every step of the way." }
    ]
  }
};

App.renderPatientResources = function () {
  const cards = App.data.patientResources.map(r =>
    '<div class="card res-card" data-res="' + App.esc(r.title) + '" style="cursor:pointer">' +
    '<div class="ri">' + App.icon(r.icon, { size: 24 }) + '</div>' +
    '<b>' + App.esc(r.title) + '</b><p>' + App.esc(r.desc) + '</p>' +
    '<div style="margin-top:10px;font-size:13px;color:var(--indigo-600);font-weight:600">Read more ' + App.icon("chevRight", { size: 13 }) + '</div>' +
    '</div>'
  ).join("");

  App._pt("#/portal/resources", "Resources", "Guides and answers to help you through the study.",
    '<div class="res-grid">' + cards + '</div>');

  App.qsa("[data-res]").forEach(c => c.addEventListener("click", () => {
    const key = c.getAttribute("data-res");
    const content = App._resourceContent[key];
    if (!content) return;
    const body = content.sections.map(s =>
      '<div style="margin-bottom:18px"><div style="font-weight:700;font-size:15px;margin-bottom:6px;color:var(--ink)">' + App.esc(s.heading) + '</div>' +
      '<div style="font-size:14px;line-height:1.7;color:var(--muted)">' + App.esc(s.body) + '</div></div>'
    ).join("");
    App.modal(
      '<div class="modal-hd"><div style="display:flex;align-items:center;gap:10px">' +
      '<div style="width:36px;height:36px;border-radius:10px;background:var(--indigo-50);color:var(--indigo-600);display:flex;align-items:center;justify-content:center">' + App.icon(content.icon, { size: 18 }) + '</div>' +
      '<h3>' + App.esc(key) + '</h3></div>' +
      '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", { size: 16 }) + '</button></div>' +
      '<div class="modal-body">' + body + '</div>'
    );
    document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
  }));
};

/* ---------------------------------------------------------------------------
   Support
   --------------------------------------------------------------------------- */
App.renderPatientSupport = function () {
  const opt = (ic, title, desc, btn, act) =>
    '<div class="card"><div class="card-pad" style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">' +
    '<div class="ri" style="margin:0;width:48px;height:48px;border-radius:13px;background:var(--indigo-50);color:var(--indigo-600);display:flex;align-items:center;justify-content:center;flex:none">' + App.icon(ic, { size: 24 }) + '</div>' +
    '<div style="flex:1;min-width:200px"><b style="font-size:15.5px">' + title + '</b><div class="muted" style="font-size:13.5px;margin-top:3px">' + desc + '</div></div>' +
    '<button class="btn btn-primary" data-support="' + act + '">' + btn + '</button></div></div>';

  const html =
    '<div style="display:flex;flex-direction:column;gap:12px">' +
      opt("message", "Message your study team", "Get answers from your coordinator, usually within one business day.", App.icon("send", { size: 16 }) + "Send a message", "msg") +
      opt("phone", "Call the study line", "Reach the BetterAhead Research Center at (617) 555-0100, Mon–Fri 8am–6pm.", App.icon("phone", { size: 16 }) + "Call now", "call") +
      opt("headset", "Participant support", "Questions about scheduling, travel, or reimbursement.", App.icon("help", { size: 16 }) + "Get help", "help") +
    '</div>' +
    '<div class="emergency" style="margin-top:18px">For emergency medical concerns, contact the study team or call 911.</div>';

  App._pt("#/portal/support", "Support", "We're here whenever you need us.", html);
  App.qsa("[data-support]").forEach(b => {
    b.addEventListener("click", () => {
      const act = b.getAttribute("data-support");
      if (act === "msg") {
        App._openPatientCompose();
      } else if (act === "call") {
        App.toast("Study line: (617) 555-0100 — Mon–Fri 8am–6pm", "info");
      } else if (act === "help") {
        App.showFaq();
      }
    });
  });
};

/* ---------------------------------------------------------------------------
   Settings — feature #3: notifications on/off + text-to-remind
   --------------------------------------------------------------------------- */
App.renderPatientSettings = function () {
  const s = App.getSettings();
  const rowToggle = (id, title, desc, on) =>
    '<div class="settings-row"><div class="sr-text"><b>' + title + '</b><p>' + desc + '</p></div>' +
    '<label class="switch"><input type="checkbox" id="' + id + '"' + (on ? " checked" : "") + '><span class="track"></span></label></div>';

  const html =

    '<div class="card" style="max-width:760px"><div class="card-pad"><div class="card-hd"><h3>Notifications</h3></div>' +
      rowToggle("ptNotif", "Notifications", "Turn all in-app notifications on or off.", s.notifications) +
      rowToggle("ptEmail", "Email notifications", "Get study updates and reminders by email.", s.email) +
    '</div></div>' +

    '<div class="card" style="max-width:760px;margin-top:18px"><div class="card-pad"><div class="card-hd"><h3>Reminders</h3></div>' +
      '<div class="settings-row"><div class="sr-text"><b>Text me reminders</b><p>Receive appointment and task reminders by SMS text message.</p></div>' +
      '<label class="switch"><input type="checkbox" id="ptSms"' + (s.sms ? " checked" : "") + '><span class="track"></span></label></div>' +
      '<div id="smsFields" style="display:' + (s.sms ? "block" : "none") + '">' +
        '<div class="inline-field"><div style="flex:1"><label class="field-label">Mobile number</label>' +
        '<input class="input" id="ptPhone" type="tel" placeholder="(555) 123-4567" value="' + App.esc(s.phone) + '"></div>' +
        '<div><label class="field-label">Daily reminder time</label><input class="input" id="ptTime" type="time" value="' + App.esc(s.smsTime) + '"></div></div>' +
      '</div>' +
      rowToggle("ptAppt", "Appointment reminders", "Remind me before upcoming study visits.", s.appointmentReminders) +
      rowToggle("ptTask", "Task reminders", "Remind me when tasks like surveys are due.", s.taskReminders) +
    '</div></div>' +

    '<div style="max-width:760px;margin-top:18px"><button class="btn btn-primary" id="ptSave">Save changes</button></div>';

  App._pt("#/portal/settings", "Settings", "Choose how and when we keep you informed.", html);

  const smsToggle = App.qs("#ptSms"), smsFields = App.qs("#smsFields");
  smsToggle.addEventListener("change", () => { smsFields.style.display = smsToggle.checked ? "block" : "none"; });

  App.qs("#ptSave").addEventListener("click", () => {
    s.notifications = App.qs("#ptNotif").checked;
    s.email = App.qs("#ptEmail").checked;
    s.sms = smsToggle.checked;
    s.phone = App.qs("#ptPhone") ? App.qs("#ptPhone").value.trim() : s.phone;
    s.smsTime = App.qs("#ptTime") ? App.qs("#ptTime").value : s.smsTime;
    s.appointmentReminders = App.qs("#ptAppt").checked;
    s.taskReminders = App.qs("#ptTask").checked;
    if (s.sms && !s.phone) return App.toast("Add a mobile number to receive text reminders", "error");
    App.saveSettings(s);
    App.toast("Settings saved" + (s.sms ? " — we'll text you reminders" : ""), "success");
  });
};

/* ---------------------------------------------------------------------------
   Account
   --------------------------------------------------------------------------- */
App.renderPatientAccount = function () {
  const p = App.data.participant;
  const html =
    '<div class="card" style="max-width:680px"><div class="card-pad">' +
      '<div style="display:flex;align-items:center;gap:16px;margin-bottom:22px">' +
        '<div class="avatar lg" style="background:' + App.colorFor(p.name) + '">' + App.esc(App.initials(p.name)) + '</div>' +
        '<div><b style="font-size:17px">' + App.esc(p.name) + '</b><div class="muted" style="font-size:13.5px">Participant ID: ' + App.esc(p.pid) + '</div></div></div>' +
      '<div class="field-grid">' +
        '<div class="field"><label class="field-label">First Name</label><input class="input" value="Jessica"></div>' +
        '<div class="field"><label class="field-label">Last Name</label><input class="input" value="Taylor"></div>' +
      '</div>' +
      '<div class="field"><label class="field-label">Email</label><input class="input" value="jessica.taylor@email.com"></div>' +
      '<div class="field"><label class="field-label">Phone</label><input class="input" value="(617) 555-0199"></div>' +
      '<div class="field"><label class="field-label">Date of Birth</label><input class="input" type="date" value="1986-03-12"></div>' +
      '<button class="btn btn-primary" id="ptAcSave">Save changes</button>' +
    '</div></div>';

  App._pt("#/portal/account", "My Account", "Your participant profile.", html);
  App.qs("#ptAcSave").addEventListener("click", () => App.toast("Profile updated", "success"));
};
