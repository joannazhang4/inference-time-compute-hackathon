/* ============================================================================
   landing.js — public pages: landing, sign in, sign up (2 steps)
   ========================================================================== */
window.App = window.App || {};

/* generic [data-link] binder for non-portal pages */
App.wireLinks = function (root) {
  App.qsa("[data-link]", root).forEach(el => {
    el.addEventListener("click", e => { e.preventDefault(); App.go(el.getAttribute("data-link")); });
  });
};

/* password show/hide toggles (any [data-eye] trailing button) */
App._wireAuthFooter = function () {
  const t = document.getElementById("footerTerms"), p = document.getElementById("footerPrivacy");
  if (t) t.addEventListener("click", App.showTermsModal);
  if (p) p.addEventListener("click", App.showPrivacyModal);
};

App._wireEyes = function (root) {
  App.qsa("[data-eye]", root).forEach(btn => {
    btn.addEventListener("click", () => {
      const wrap = btn.closest(".input-wrap");
      const inp = App.qs(".input", wrap);
      const show = inp.type === "password";
      inp.type = show ? "text" : "password";
      btn.innerHTML = App.icon(show ? "eyeOff" : "eye", { size: 18 });
    });
  });
};

App._set = function (html) { App.qs("#app").innerHTML = html; window.scrollTo(0, 0); };

/* ---------------------------------------------------------------------------
   Feature ring (hero, right side)
   --------------------------------------------------------------------------- */
App._ring = function () {
  const ringSvg =
    '<svg class="ring-svg" viewBox="0 0 520 520" fill="none">' +
      '<circle cx="260" cy="252" r="196" stroke="#C9CCF2" stroke-width="1.6" stroke-dasharray="2 9" stroke-linecap="round"/>' +
      '<circle cx="260" cy="252" r="150" stroke="#DADCF5" stroke-width="1.2" stroke-dasharray="2 10" stroke-linecap="round" opacity=".7"/>' +
      '<circle cx="150" cy="300" r="120" stroke="#E4E2F6" stroke-width="1" opacity=".5"/>' +
    '</svg>';
  const node = (cls, ic, title, desc) =>
    '<div class="fnode ' + cls + '"><div class="fn-ic">' + App.icon(ic, { size: 26 }) +
    '</div><b>' + title + '</b><p>' + desc + '</p></div>';
  return '<div class="ring">' + ringSvg +
    '<div class="core">' + App.illustration() + '</div>' +
    node("top", "heart", "Better Health", "New treatments and better outcomes") +
    node("left", "microscope", "Innovative Research", "Cutting-edge studies driving medical advancements") +
    node("right", "users", "Stronger Together", "A community dedicated to making a difference") +
    '</div>';
};

/* ---------------------------------------------------------------------------
   Landing page
   --------------------------------------------------------------------------- */
App.renderLanding = function () {
  const nav =
    '<div class="lnav">' +
      App.brandRow() +
      '<div class="links">' +
        '<a data-link="#/participants">For Participants</a>' +
        '<a data-link="#/researchers">For Researchers</a>' +
        '<a data-link="#/about">About Us</a>' +
        '<a data-link="#/resources">Resources</a>' +
        '<a data-link="#/contact">Contact</a>' +
      '</div>' +
      '<div class="right">' +
        '<span class="help" data-link="#/signin">' + App.icon("help", { size: 20 }) + 'Help</span>' +
        '<button class="btn btn-outline btn-sm" data-link="#/signin">Log in</button>' +
        '<button class="btn btn-primary btn-sm" data-link="#/signup">Sign up</button>' +
      '</div>' +
    '</div>';

  const hero =
    '<div class="hero">' +
      '<div>' +
        '<h1>Advancing research.<br>Improving lives.</h1>' +
        '<p class="lead">BetterAhead Clinical Research connects volunteers with innovative clinical studies that drive medical breakthroughs and improve health outcomes for future generations.</p>' +
        '<div class="cta">' +
          '<button class="btn btn-primary btn-lg" id="ctaParticipant">Join as a Participant</button>' +
          '<button class="btn btn-outline btn-lg" id="ctaResearcher">Partner as a Researcher</button>' +
        '</div>' +
        '<div class="trust"><div class="ts">' + App.icon("shield", { size: 22 }) + '</div>' +
          '<div><b>Your data is secure and protected.</b>' +
          '<p>We follow industry-leading security standards to keep your information safe.</p></div>' +
        '</div>' +
      '</div>' +
      App._ring() +
    '</div>';

  const stat = (ic, num, lbl, sub) =>
    '<div class="istat"><div class="ii">' + App.icon(ic, { size: 24 }) + '</div>' +
    '<div><div class="num">' + num + '</div><div class="lbl">' + lbl + '</div><div class="sub">' + sub + '</div></div></div>';

  const impact =
    '<div class="impact"><div class="card"><h3>Making an impact together</h3>' +
      '<div class="stats4">' +
        stat("users", "15,000+", "Participants", "People like you advancing research") +
        stat("flask", "120+", "Active Studies", "Innovative clinical trials currently enrolling") +
        stat("clipboard", "50+", "Conditions Studied", "Research across a wide range of health conditions") +
        stat("bell", "98%", "Participant Satisfaction", "Based on recent participant feedback") +
      '</div></div></div>';

  const news =
    '<div class="news"><div class="nbar">' +
      '<div class="ni">' + App.icon("mail", { size: 22 }) + '</div>' +
      '<div class="ntext"><b>Stay informed</b><p>Get the latest updates on new studies and research opportunities.</p></div>' +
      '<div class="nform"><input class="input" id="newsEmail" type="email" placeholder="Enter your email">' +
        '<button class="btn btn-primary" id="newsBtn">Subscribe</button></div>' +
    '</div></div>';

  App._set('<div class="land">' + nav + hero + impact + news + '</div>');
  App.wireLinks();
  App.qs("#ctaParticipant").addEventListener("click", () => { App._signupRole = "patient"; App.go("#/signup"); });
  App.qs("#ctaResearcher").addEventListener("click", () => { App._signupRole = "coordinator"; App.go("#/signup"); });
  App.qs("#newsBtn").addEventListener("click", () => {
    const v = App.qs("#newsEmail").value.trim();
    if (!v || !/.+@.+\..+/.test(v)) return App.toast("Please enter a valid email address", "error");
    App.qs("#newsEmail").value = "";
    App.toast("Thanks! You're subscribed to study updates.", "success");
  });
};

/* ---------------------------------------------------------------------------
   Shared auth scaffold (aside + footer)
   --------------------------------------------------------------------------- */
App._authAside = function () {
  return '<aside class="auth-aside">' +
    '<div class="aglow"></div>' +
    '<div class="ab">' + App.brandRow() +
      '<h2>Advancing research.<br>Improving lives.</h2>' +
      '<p class="ap">BetterAhead Clinical Research is dedicated to bringing new treatments to patients through innovative clinical trials.</p>' +
    '</div>' +
    '<div class="aill">' + App.illustration() + '</div>' +
    '<div class="atrust"><div class="ts">' + App.icon("shield", { size: 20 }) + '</div>' +
      '<div><b>Your data is secure and protected.</b>' +
      '<p>We follow industry-leading security standards to keep your information safe.</p></div>' +
    '</div>' +
  '</aside>';
};
App._authFooter = function () {
  return '<div class="auth-footer"><div class="row1"><a id="footerPrivacy" style="cursor:pointer">Privacy Policy</a><a id="footerTerms" style="cursor:pointer">Terms of Use</a></div>' +
    '<div>© 2024 BetterAhead Clinical Research. All rights reserved.</div></div>';
};

/* ---------------------------------------------------------------------------
   Sign in
   --------------------------------------------------------------------------- */
App.renderSignin = function () {
  const card =
    '<div class="auth-card">' +
      '<h2>Welcome back</h2><div class="sub">Sign in to access your account</div>' +
      '<div class="field"><label class="field-label">Email</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("mail") + '</span>' +
        '<input class="input" id="siEmail" type="email" placeholder="Enter your email"></div></div>' +
      '<div class="field"><label class="field-label">Password</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("lock") + '</span>' +
        '<input class="input" id="siPass" type="password" placeholder="Enter your password">' +
        '<button class="ic-trail" data-eye type="button" aria-label="Show password">' + App.icon("eye") + '</button></div></div>' +
      '<div class="forgot"><a class="link" id="siForgot">Forgot password?</a></div>' +
      '<button class="btn btn-primary btn-block btn-lg" id="siBtn">Sign in</button>' +
      '<div class="or">or</div>' +
      '<div class="auth-alt">Don\'t have an account? <a data-link="#/signup">Sign up here</a></div>' +
    '</div>';

  App._set('<div class="auth">' + App._authAside() +
    '<div class="auth-main">' + card + App._authFooter() + '</div></div>');
  App.wireLinks(); App._wireEyes(); App._wireAuthFooter();
  App.qs("#siForgot").addEventListener("click", () => App.toast("Password reset link sent (demo)", "info"));
  App.qs("#siBtn").addEventListener("click", async () => {
    const email = App.qs("#siEmail").value.trim().toLowerCase();
    const pass  = App.qs("#siPass").value;
    if (!email) return App.toast("Please enter your email address", "error");
    if (!pass)  return App.toast("Please enter your password", "error");

    const btn = App.qs("#siBtn");
    btn.disabled = true; btn.textContent = "Signing in…";
    try {
      const form = new FormData();
      form.append("email", email);
      form.append("password", pass);
      const res  = await fetch("/auth/login", { method: "POST", body: form });
      if (res.status >= 500) {
        // Server/DB unavailable — fall back to localStorage registration check
        if (!App.isRegistered(email)) throw new Error("No account found for that email. Please sign up first.");
        const existing = App.getCurrentUser();
        const role = (existing && existing.email === email) ? existing.role : (email.endsWith("@gmail.com") ? "patient" : "coordinator");
        const name = (existing && existing.email === email) ? (existing.name || "") : "";
        App.saveCurrentUser({ role, name, email });
        App.loadCurrentUser();
        App.toast("Welcome back!", "success");
        App.go(role === "patient" ? "#/portal" : "#/app");
        return;
      }
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || "Sign-in failed");
      }
      const data = await res.json();
      App.saveCurrentUser({
        role: data.role, name: data.name || "", email: data.email || email,
        sub: data.sub, access_token: data.access_token || null,
      });
      App.registerEmail(email);
      App.loadCurrentUser();
      App.toast("Welcome back!", "success");
      App.go(data.role === "patient" ? "#/portal" : "#/app");
    } catch (e) {
      App.toast(e.message || "Sign-in failed. Please try again.", "error");
      btn.disabled = false; btn.textContent = "Sign in";
    }
  });
};

/* ---------------------------------------------------------------------------
   Auth progress stepper (shared by both step-2 variants)
   --------------------------------------------------------------------------- */
App._authStepper = function (step) {
  const steps = [
    { icon: "user", label: "Account" },
    { icon: "fileText", label: "Profile" },
    { icon: "check", label: "Done" },
  ];
  const items = steps.map((s, i) => {
    const state = i + 1 < step ? "done" : i + 1 === step ? "active" : "pending";
    const bg  = state === "done" ? "var(--green)" : state === "active" ? "var(--indigo-600)" : "#E6E8F2";
    const col = state === "pending" ? "var(--muted)" : "#fff";
    return (
      '<div style="display:flex;flex-direction:column;align-items:center;gap:6px;flex:1">' +
        '<div style="width:40px;height:40px;border-radius:50%;background:' + bg + ';color:' + col + ';display:flex;align-items:center;justify-content:center">' +
          App.icon(s.icon, { size: 18 }) +
        '</div>' +
        '<span style="font-size:11px;font-weight:600;color:' + (state === "pending" ? "var(--muted)" : "var(--ink)") + '">' + s.label + '</span>' +
      '</div>'
    );
  });
  // lines between circles
  const line = '<div style="flex:1;height:2px;background:#E6E8F2;margin-bottom:22px;margin-top:20px"></div>';
  const inner = items[0] + line + items[1] + line + items[2];
  return '<div style="display:flex;align-items:flex-start;gap:0;margin-bottom:24px">' + inner + '</div>';
};

/* ---------------------------------------------------------------------------
   Sign up — step 1 of 2
   --------------------------------------------------------------------------- */
App.renderSignup = function () {
  const card =
    '<div class="auth-card">' +
      App._authStepper(1) +
      '<h2>Create your account</h2><div class="sub" style="margin-bottom:20px">Step 1 of 2</div>' +
      '<div class="field"><label class="field-label">Email</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("mail") + '</span>' +
        '<input class="input" id="suEmail" type="email" placeholder="Enter your email"></div></div>' +
      '<div class="field"><label class="field-label">Password</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("lock") + '</span>' +
        '<input class="input" id="suPass" type="password" placeholder="Create a password">' +
        '<button class="ic-trail" data-eye type="button" aria-label="Show password">' + App.icon("eye") + '</button></div></div>' +
      '<div class="field"><label class="field-label">Retype Password</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("lock") + '</span>' +
        '<input class="input" id="suPass2" type="password" placeholder="Retype your password">' +
        '<button class="ic-trail" data-eye type="button" aria-label="Show password">' + App.icon("eye") + '</button></div></div>' +
      '<label class="checkrow" style="margin:6px 0 4px"><input type="checkbox" id="suAgree">' +
        '<span>I agree to the <a class="link" id="suTermsLink">Terms of Service</a> and <a class="link" id="suPrivacyLink">Privacy Policy</a>.</span></label>' +
      '<button class="btn btn-primary btn-block btn-lg" id="suNext" style="margin-top:18px">Next</button>' +
      '<div class="or">or</div>' +
      '<div class="auth-alt">Already have an account? <a data-link="#/signin">Sign in</a></div>' +
    '</div>';

  App._set('<div class="auth">' + App._authAside() +
    '<div class="auth-main">' + card + App._authFooter() + '</div></div>');
  App.wireLinks(); App._wireEyes(); App._wireAuthFooter();
  document.getElementById("suTermsLink").addEventListener("click", App.showTermsModal);
  document.getElementById("suPrivacyLink").addEventListener("click", App.showPrivacyModal);
  App.qs("#suNext").addEventListener("click", () => {
    const email = App.qs("#suEmail").value.trim();
    const p1 = App.qs("#suPass").value, p2 = App.qs("#suPass2").value;
    if (!/.+@.+\..+/.test(email)) return App.toast("Please enter a valid email address", "error");
    if (p1.length < 6) return App.toast("Password should be at least 6 characters", "error");
    if (p1 !== p2) return App.toast("Passwords don't match", "error");
    if (!App.qs("#suAgree").checked) return App.toast("Please agree to the Terms to continue", "error");
    // Route based on email domain: gmail → patient, anything else → coordinator
    App._signupEmail = email;
    App._signupPass  = p1;
    App._signupRole = email.toLowerCase().endsWith("@gmail.com") ? "patient" : "coordinator";
    App.go("#/signup/2");
  });
};

/* ---------------------------------------------------------------------------
   Sign up — step 2 patient (DOB, gender, medical history)
   --------------------------------------------------------------------------- */
App._renderSignup2Patient = function () {
  const card =
    '<div class="auth-card wide">' +
      App._authStepper(2) +
      '<h2>Tell us about yourself</h2>' +
      '<div class="sub" style="margin-bottom:20px">Please provide a few details to complete your account.</div>' +
      '<div class="field-grid">' +
        '<div class="field"><label class="field-label">First Name</label>' +
          '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("user") + '</span>' +
          '<input class="input" id="suFirst" placeholder="Enter your first name"></div></div>' +
        '<div class="field"><label class="field-label">Last Name</label>' +
          '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("user") + '</span>' +
          '<input class="input" id="suLast" placeholder="Enter your last name"></div></div>' +
      '</div>' +
      '<div class="field"><label class="field-label">Date of Birth</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("calendar") + '</span>' +
        '<input class="input" id="suDob" type="date" max="' + new Date().toISOString().slice(0,10) + '"></div></div>' +
      '<div class="field"><label class="field-label">Gender</label>' +
        '<div class="gender-field-wrap">' +
          '<button type="button" class="input" id="genderBtn" style="display:flex;align-items:center;justify-content:space-between;text-align:left;cursor:pointer">' +
            '<span id="genderVal" class="muted">Select your gender</span>' + App.icon("chevDown", { size: 18 }) + '</button>' +
          '<div class="gender-pop" id="genderPop" style="display:none">' +
            '<button type="button" data-g="Male">Male</button>' +
            '<button type="button" data-g="Female">Female</button>' +
            '<button type="button" data-g="Other">Other</button>' +
          '</div>' +
        '</div></div>' +
      '<div class="field"><label class="field-label">Upload Medical History</label>' +
        '<div class="dropzone" id="dz">' +
          '<div class="dz-hint">' + App.icon("fileText", { size: 18 }) + '<span id="dzText">Only .docx and .pdf files are accepted</span></div>' +
          '<button class="btn btn-light btn-sm" id="dzBtn" type="button" style="margin-top:10px">Select from Computer</button>' +
          '<input type="file" id="dzInput" accept=".pdf,.docx" hidden>' +
        '</div></div>' +
      '<div style="display:flex;gap:12px;margin-top:8px">' +
        '<button class="btn btn-outline btn-lg" id="suBack" style="flex:1">' + App.icon("chevLeft", { size: 16 }) + ' Back</button>' +
        '<button class="btn btn-primary btn-lg" id="suCreate" style="flex:2">Create Account</button>' +
      '</div>' +
      '<div class="auth-alt" style="margin-top:16px">Already have an account? <a data-link="#/signin">Sign in</a></div>' +
    '</div>';

  App._set('<div class="auth">' + App._authAside() +
    '<div class="auth-main">' + card + App._authFooter() + '</div></div>');
  App.wireLinks(); App._wireAuthFooter();

  App.qs("#suBack").addEventListener("click", () => App.go("#/signup"));

  // gender dropdown — popup is position:absolute so it won't shift content below
  let gender = "";
  const gBtn = App.qs("#genderBtn"), gPop = App.qs("#genderPop"), gVal = App.qs("#genderVal");
  gBtn.addEventListener("click", e => { e.stopPropagation(); gPop.style.display = gPop.style.display === "none" ? "block" : "none"; });
  App.qsa("#genderPop button").forEach(b => b.addEventListener("click", () => {
    gender = b.getAttribute("data-g"); gVal.textContent = gender; gVal.classList.remove("muted"); gPop.style.display = "none";
  }));
  document.addEventListener("click", e => {
    if (gPop && !gPop.contains(e.target) && e.target !== gBtn && !gBtn.contains(e.target)) gPop.style.display = "none";
  });

  // file upload
  const dzInput = App.qs("#dzInput");
  App.qs("#dzBtn").addEventListener("click", () => dzInput.click());
  dzInput.addEventListener("change", () => {
    if (dzInput.files && dzInput.files[0]) { App.qs("#dzText").textContent = dzInput.files[0].name; App.qs("#dz").classList.add("drag"); }
  });

  App.qs("#suCreate").addEventListener("click", async () => {
    const first = App.qs("#suFirst").value.trim();
    const last  = App.qs("#suLast").value.trim();
    const dob   = App.qs("#suDob").value.trim();
    if (!first) return App.toast("Please enter your first name", "error");
    if (!last)  return App.toast("Please enter your last name", "error");
    if (!dob)   return App.toast("Please enter your date of birth", "error");
    if (!gender) return App.toast("Please select your gender", "error");

    const file = App.qs("#dzInput").files[0] || null;
    try {
      const data = await App._registerUser({
        email: App._signupEmail, role: "patient", password: App._signupPass || undefined,
        firstName: first, lastName: last, dob, gender, medicalFile: file,
      });
      App.registerEmail(App._signupEmail);
      App.saveCurrentUser({ role: "patient", name: first + " " + last, email: App._signupEmail, sub: data.sub || null });
      App.loadCurrentUser();
      App.toast("Account created — welcome to BetterAhead!", "success");
      App.go("#/portal");
    } catch (e) {
      App.toast(e.message || "Registration failed. Please try again.", "error");
    }
  });
};

/* ---------------------------------------------------------------------------
   Sign up — step 2 coordinator (company, job position)
   --------------------------------------------------------------------------- */
App._renderSignup2Coordinator = function () {
  const jobOptions = [
    "Principal Investigator", "Co-Investigator", "Research Coordinator",
    "Clinical Research Associate", "Study Nurse / Research Nurse",
    "Data Manager", "Regulatory Affairs", "Other",
  ];
  const card =
    '<div class="auth-card wide">' +
      App._authStepper(2) +
      '<h2>Tell us about yourself</h2>' +
      '<div class="sub" style="margin-bottom:20px">Please provide a few details to complete your account.</div>' +
      '<div class="field-grid">' +
        '<div class="field"><label class="field-label">First Name</label>' +
          '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("user") + '</span>' +
          '<input class="input" id="suFirst" placeholder="Enter your first name"></div></div>' +
        '<div class="field"><label class="field-label">Last Name</label>' +
          '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("user") + '</span>' +
          '<input class="input" id="suLast" placeholder="Enter your last name"></div></div>' +
      '</div>' +
      '<div class="field"><label class="field-label">Company Name</label>' +
        '<div class="input-wrap has-lead"><span class="ic-lead">' + App.icon("flask") + '</span>' +
        '<input class="input" id="suCompany" placeholder="Enter your company name"></div></div>' +
      '<div class="field"><label class="field-label">Job Position (What type of research do you do?)</label>' +
        '<div class="gender-field-wrap">' +
          '<button type="button" class="input" id="jobBtn" style="display:flex;align-items:center;justify-content:space-between;text-align:left;cursor:pointer">' +
            '<span id="jobVal" class="muted">Select your job position or type of research</span>' + App.icon("chevDown", { size: 18 }) + '</button>' +
          '<div class="gender-pop" id="jobPop" style="display:none">' +
            jobOptions.map(o => '<button type="button" data-j="' + o + '">' + o + '</button>').join("") +
          '</div>' +
        '</div></div>' +
      '<div style="display:flex;gap:12px;margin-top:24px">' +
        '<button class="btn btn-outline btn-lg" id="suBack" style="flex:1">' + App.icon("chevLeft", { size: 16 }) + ' Back</button>' +
        '<button class="btn btn-primary btn-lg" id="suCreate" style="flex:2">Create Account</button>' +
      '</div>' +
      '<div class="auth-alt" style="margin-top:16px">Already have an account? <a data-link="#/signin">Sign in</a></div>' +
    '</div>';

  App._set('<div class="auth">' + App._authAside() +
    '<div class="auth-main">' + card + App._authFooter() + '</div></div>');
  App.wireLinks(); App._wireAuthFooter();

  App.qs("#suBack").addEventListener("click", () => App.go("#/signup"));

  // job position dropdown
  let jobPosition = "";
  const jBtn = App.qs("#jobBtn"), jPop = App.qs("#jobPop"), jVal = App.qs("#jobVal");
  jBtn.addEventListener("click", e => { e.stopPropagation(); jPop.style.display = jPop.style.display === "none" ? "block" : "none"; });
  App.qsa("#jobPop button").forEach(b => b.addEventListener("click", () => {
    jobPosition = b.getAttribute("data-j"); jVal.textContent = jobPosition; jVal.classList.remove("muted"); jPop.style.display = "none";
  }));
  document.addEventListener("click", e => {
    if (jPop && !jPop.contains(e.target) && e.target !== jBtn && !jBtn.contains(e.target)) jPop.style.display = "none";
  });

  App.qs("#suCreate").addEventListener("click", async () => {
    const first   = App.qs("#suFirst").value.trim();
    const last    = App.qs("#suLast").value.trim();
    const company = App.qs("#suCompany").value.trim();
    if (!first)   return App.toast("Please enter your first name", "error");
    if (!last)    return App.toast("Please enter your last name", "error");
    if (!company) return App.toast("Please enter your company name", "error");
    if (!jobPosition) return App.toast("Please select your job position", "error");

    try {
      const data = await App._registerUser({
        email: App._signupEmail, role: "coordinator", password: App._signupPass || undefined,
        firstName: first, lastName: last, company, jobPosition,
      });
      App.registerEmail(App._signupEmail);
      App.saveCurrentUser({ role: "coordinator", name: first + " " + last, email: App._signupEmail, sub: data.sub || null, jobPosition, company });
      App.loadCurrentUser();
      App.toast("Account created — welcome to BetterAhead!", "success");
      App.go("#/app");
    } catch (e) {
      App.toast(e.message || "Registration failed. Please try again.", "error");
    }
  });
};

/* ---------------------------------------------------------------------------
   Sign up — step 2 router
   --------------------------------------------------------------------------- */
App.renderSignup2 = function () {
  if (App._signupRole === "coordinator") return App._renderSignup2Coordinator();
  return App._renderSignup2Patient();
};

/* ---------------------------------------------------------------------------
   Shared public-page nav (with active-link highlight)
   --------------------------------------------------------------------------- */
App._pubNav = function (active) {
  const links = [
    { label: "For Participants", to: "#/participants" },
    { label: "For Researchers",  to: "#/researchers" },
    { label: "About Us",         to: "#/about" },
    { label: "Resources",        to: "#/resources" },
    { label: "Contact",          to: "#/contact" },
  ];
  const linkHtml = links.map(l =>
    '<a data-link="' + l.to + '" style="' + (l.to === active ? 'border-bottom:2px solid var(--indigo-600);color:var(--indigo-600);padding-bottom:2px;font-weight:600' : '') + '">' + l.label + '</a>'
  ).join("");
  return '<div class="lnav">' +
    App.brandRow() +
    '<div class="links">' + linkHtml + '</div>' +
    '<div class="right">' +
      '<span class="help" data-link="#/">' + App.icon("help", { size: 20 }) + 'Help</span>' +
      '<button class="btn btn-outline btn-sm" data-link="#/signin">Log in</button>' +
      '<button class="btn btn-primary btn-sm" data-link="#/signup">Sign up</button>' +
    '</div>' +
  '</div>';
};

/* ---------------------------------------------------------------------------
   For Participants page
   --------------------------------------------------------------------------- */
App.renderParticipants = function () {
  const stat = (num, lbl) => '<div style="text-align:center"><div style="font-size:28px;font-weight:800;color:var(--indigo-600)">' + num + '</div><div style="font-size:13px;color:var(--muted);margin-top:3px">' + lbl + '</div></div>';
  const step = (n, title, desc) =>
    '<div style="display:flex;flex-direction:column;align-items:center;text-align:center;flex:1;min-width:160px">' +
    '<div style="width:52px;height:52px;border-radius:50%;background:var(--indigo-50);color:var(--indigo-600);display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:800;margin-bottom:12px">' + n + '</div>' +
    '<b style="font-size:15px">' + title + '</b><p style="font-size:13.5px;color:var(--muted);margin-top:6px;max-width:180px">' + desc + '</p></div>';
  const trust = (ic, t) => '<div style="display:flex;align-items:center;gap:8px;font-size:13.5px;color:var(--muted)"><div style="color:var(--indigo-600)">' + App.icon(ic, {size:18}) + '</div>' + t + '</div>';
  const featNode = (ic, title, desc) =>
    '<div style="background:#fff;border-radius:12px;padding:16px 18px;box-shadow:var(--shadow);max-width:240px">' +
    '<div style="color:var(--indigo-600);margin-bottom:8px">' + App.icon(ic, {size:22}) + '</div>' +
    '<b>' + title + '</b><p style="font-size:13px;color:var(--muted);margin-top:4px">' + desc + '</p></div>';

  const html =
    App._pubNav("#/participants") +
    '<div class="land">' +
    '<div class="hero" style="align-items:center">' +
      '<div>' +
        '<div style="display:inline-flex;align-items:center;gap:8px;background:var(--indigo-50);color:var(--indigo-600);padding:6px 14px;border-radius:99px;font-size:13px;font-weight:600;margin-bottom:18px">' + App.icon("heart",{size:15}) + ' For Participants</div>' +
        '<h1 style="font-size:clamp(28px,5vw,48px);line-height:1.15">Your health journey<br>can <span style="color:var(--indigo-600)">change tomorrow</span></h1>' +
        '<p class="lead">BetterAhead connects you with innovative clinical studies that help advance medical research—and may help you access new treatments.</p>' +
        '<div style="display:flex;gap:16px;flex-wrap:wrap;margin:8px 0 20px">' +
          trust("shield", "Your safety comes first") +
          trust("lock", "Your data is secure and private") +
          trust("users", "You can make a difference") +
        '</div>' +
        '<div class="cta">' +
          '<button class="btn btn-primary btn-lg" id="partCta">Find studies that may be right for you</button>' +
          '<button class="btn btn-outline btn-lg" id="partHow">How it works →</button>' +
        '</div>' +
      '</div>' +
      '<div style="display:flex;flex-direction:column;gap:14px;flex:1;min-width:260px">' +
        featNode("microscope", "Help advance medical research", "Your participation can help improve treatments for others.") +
        featNode("users", "Guided every step of the way", "Our team is here to support and answer your questions.") +
        featNode("clipboard", "Opportunities tailored to you", "Find studies that match your condition, location, and preferences.") +
      '</div>' +
    '</div>' +
    '<div class="impact" style="margin-top:0">' +
      '<div class="card"><h3 style="text-align:center;margin-bottom:24px">How it works</h3>' +
      '<div style="display:flex;gap:24px;flex-wrap:wrap;justify-content:center">' +
        step(1, "Share your health", "Answer a few questions about your health and interests.") +
        '<div style="font-size:22px;color:var(--muted);align-self:center;margin-top:-24px">›</div>' +
        step(2, "We find matching studies", "We'll match you with clinical studies that may be a good fit for you.") +
        '<div style="font-size:22px;color:var(--muted);align-self:center;margin-top:-24px">›</div>' +
        step(3, "Connect and learn more", "A research team will contact you to explain the study in detail.") +
        '<div style="font-size:22px;color:var(--muted);align-self:center;margin-top:-24px">›</div>' +
        step(4, "Make an impact", "You decide what's right for you—and help shape the future of medicine.") +
      '</div></div>' +
    '</div>' +
    '<div class="impact"><div class="card">' +
      '<h3 style="text-align:center;margin-bottom:6px">Trusted by participants like you</h3>' +
      '<div class="stats4" style="margin-top:20px">' +
        stat("15,000+", "Participants") + stat("120+", "Active studies") + stat("98%", "Participant satisfaction") + stat("4.8/5", "Average rating") +
      '</div>' +
      '<div style="background:var(--indigo-50);border-radius:12px;padding:22px 28px;margin-top:24px;max-width:520px;margin-left:auto;margin-right:auto">' +
        '<div style="font-size:28px;color:var(--indigo-400);font-weight:700;margin-bottom:8px">"</div>' +
        '<p style="font-size:15px;line-height:1.7;color:var(--ink)">Taking part in a clinical study was a meaningful experience. I felt supported the entire way and knew I was helping others.</p>' +
        '<div style="display:flex;align-items:center;gap:10px;margin-top:14px">' +
          '<div class="avatar sm" style="background:var(--indigo-600)">MS</div>' +
          '<div><b>Maria S.</b><div style="font-size:12px;color:var(--muted)">Study Participant</div></div>' +
        '</div>' +
      '</div>' +
      '<div style="text-align:center;margin-top:24px;padding:20px;background:var(--indigo-50);border-radius:12px">' +
        '<b style="font-size:17px">Ready to take the first step?</b>' +
        '<p style="color:var(--muted);font-size:13.5px;margin:6px 0 14px">See if you qualify for clinical studies in your area.</p>' +
        '<button class="btn btn-primary" id="partCta2">Find studies now</button>' +
        '<div style="font-size:12px;color:var(--muted);margin-top:8px">' + App.icon("shield",{size:13}) + " It's free, easy, and there's no commitment.</div>" +
      '</div>' +
    '</div></div>' +
    '</div>';

  App._set('<div class="land">' + App._pubNav("#/participants") + html.replace(App._pubNav("#/participants"), "") + '</div>');
  App.wireLinks();
  App.qs("#partCta") && App.qs("#partCta").addEventListener("click", () => App.go("#/signup"));
  App.qs("#partCta2") && App.qs("#partCta2").addEventListener("click", () => App.go("#/signup"));
  App.qs("#partHow") && App.qs("#partHow").addEventListener("click", () => document.querySelector(".impact") && document.querySelector(".impact").scrollIntoView({behavior:"smooth"}));
};

/* ---------------------------------------------------------------------------
   For Researchers page
   --------------------------------------------------------------------------- */
App.renderResearchers = function () {
  const stat = (ic, num, lbl) =>
    '<div style="background:#fff;border-radius:12px;padding:18px 20px;box-shadow:var(--shadow);display:flex;align-items:center;gap:14px">' +
    '<div style="color:var(--indigo-600)">' + App.icon(ic,{size:24}) + '</div>' +
    '<div><div style="font-size:22px;font-weight:800;color:var(--ink)">' + num + '</div><div style="font-size:13px;color:var(--muted)">' + lbl + '</div></div></div>';
  const benefit = (ic, title, desc) =>
    '<div style="display:flex;flex-direction:column;align-items:flex-start;gap:10px">' +
    '<div style="color:var(--indigo-600)">' + App.icon(ic,{size:28}) + '</div>' +
    '<b style="font-size:15.5px">' + title + '</b>' +
    '<p style="font-size:13.5px;color:var(--muted);margin:0">' + desc + '</p></div>';

  const step = (n, title, desc) =>
    '<div style="display:flex;flex-direction:column;align-items:center;text-align:center;flex:1;min-width:150px">' +
    '<div style="width:48px;height:48px;border-radius:50%;background:var(--indigo-600);color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px;font-weight:800;margin-bottom:12px">' + n + '</div>' +
    '<b style="font-size:15px">' + title + '</b><p style="font-size:13px;color:var(--muted);margin-top:6px;max-width:170px">' + desc + '</p></div>';

  const body =
    '<div class="hero" style="align-items:center">' +
      '<div>' +
        '<div style="display:inline-flex;align-items:center;gap:8px;background:var(--indigo-50);color:var(--indigo-600);padding:6px 14px;border-radius:99px;font-size:13px;font-weight:600;margin-bottom:18px">' + App.icon("microscope",{size:15}) + ' For Researchers</div>' +
        '<h1 style="font-size:clamp(28px,5vw,48px);line-height:1.15">Partner in research.<br>Drive <span style="color:var(--indigo-600)">what\'s next.</span></h1>' +
        '<p class="lead">BetterAhead makes it easier to find the right participants, launch high-quality studies, and advance medical breakthroughs—together.</p>' +
        '<div style="display:flex;flex-direction:column;gap:16px;margin-bottom:24px">' +
          benefit("flask","Find qualified participants","Access a diverse, engaged community ready to contribute.") +
          benefit("clipboard","Streamline your study","Powerful tools and a dedicated team to support your research.") +
          benefit("chart","Generate real impact","Advance science and improve lives through your work.") +
        '</div>' +
        '<div class="cta"><button class="btn btn-primary btn-lg" id="resCta">Start your study</button>' +
        '<button class="btn btn-outline btn-lg" id="resHow">Learn how it works →</button></div>' +
      '</div>' +
      '<div style="display:flex;flex-direction:column;gap:14px;flex:1;min-width:220px">' +
        stat("users","15,000+","Potential participants") +
        stat("flask","120+","Active studies") +
        stat("heart","98%","Participant satisfaction") +
      '</div>' +
    '</div>' +
    '<div class="impact" id="resHowSection"><div class="card">' +
      '<h3 style="text-align:center;margin-bottom:24px">How it works for researchers</h3>' +
      '<div style="display:flex;gap:24px;flex-wrap:wrap;justify-content:center">' +
        step(1,"Share your study","Tell us about your trial — eligibility criteria, phase, and target population.") +
        '<div style="font-size:22px;color:var(--muted);align-self:center;margin-top:-24px">›</div>' +
        step(2,"We match participants","Our platform surfaces your study to pre-screened, eligible individuals in our network.") +
        '<div style="font-size:22px;color:var(--muted);align-self:center;margin-top:-24px">›</div>' +
        step(3,"Coordinate outreach","Use the coordinator portal to review assessments, message participants, and schedule visits.") +
        '<div style="font-size:22px;color:var(--muted);align-self:center;margin-top:-24px">›</div>' +
        step(4,"Enroll and advance","Enroll qualified participants and drive your study forward — with our team alongside you.") +
      '</div>' +
    '</div></div>' +
    '<div class="impact"><div class="card" style="background:var(--indigo-50)">' +
      '<div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">' +
        '<div style="color:var(--indigo-600)">' + App.icon("mail",{size:32}) + '</div>' +
        '<div style="flex:1;min-width:200px"><b style="font-size:16px">Collaborate with a team that\'s with you every step of the way.</b><p style="color:var(--muted);font-size:13.5px;margin:4px 0 0">From study design to close-out, we\'re here to support your success.</p></div>' +
        '<button class="btn btn-outline" id="resContact">Get in touch →</button>' +
      '</div>' +
    '</div></div>';

  App._set('<div class="land">' + App._pubNav("#/researchers") + '<div class="land">' + body + '</div></div>');
  App.wireLinks();
  App.qs("#resCta") && App.qs("#resCta").addEventListener("click", () => App.go("#/signup"));
  App.qs("#resHow") && App.qs("#resHow").addEventListener("click", () => {
    const sec = document.getElementById("resHowSection");
    if (sec) sec.scrollIntoView({ behavior: "smooth" });
  });
  App.qs("#resContact") && App.qs("#resContact").addEventListener("click", () => App.go("#/contact"));
};

/* ---------------------------------------------------------------------------
   About Us page
   --------------------------------------------------------------------------- */
App.renderAbout = function () {
  const stat = (ic, num, lbl) =>
    '<div style="text-align:center;padding:20px;background:#fff;border-radius:12px;box-shadow:var(--shadow)">' +
    '<div style="color:var(--indigo-600);margin-bottom:8px">' + App.icon(ic,{size:28}) + '</div>' +
    '<div style="font-size:26px;font-weight:800;color:var(--ink)">' + num + '</div>' +
    '<div style="font-size:13px;color:var(--muted);margin-top:4px">' + lbl + '</div></div>';
  const value = (ic, title, desc) =>
    '<div style="display:flex;gap:14px;align-items:flex-start">' +
    '<div style="color:var(--indigo-600);flex:none;margin-top:2px">' + App.icon(ic,{size:22}) + '</div>' +
    '<div><b style="font-size:15px">' + title + '</b><p style="font-size:13.5px;color:var(--muted);margin:4px 0 0">' + desc + '</p></div></div>';

  const body =
    '<div class="hero" style="align-items:center">' +
      '<div>' +
        '<div style="display:inline-flex;align-items:center;gap:8px;background:var(--indigo-50);color:var(--indigo-600);padding:6px 14px;border-radius:99px;font-size:13px;font-weight:600;margin-bottom:18px">' + App.icon("users",{size:15}) + ' About BetterAhead</div>' +
        '<h1 style="font-size:clamp(28px,5vw,48px);line-height:1.15">Advancing research.<br>Improving <span style="color:var(--indigo-600)">lives.</span></h1>' +
        '<p class="lead">BetterAhead Clinical Research is dedicated to connecting people and science to drive innovative treatments and better outcomes for future generations.</p>' +
        '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:24px">' +
          stat("users","15,000+","Participants") + stat("flask","120+","Active Studies") + stat("chart","50+","Research Partners") +
        '</div>' +
      '</div>' +
      '<div style="flex:1;min-width:260px;background:var(--indigo-50);border-radius:16px;padding:28px;position:relative">' +
        '<div style="font-size:15px;line-height:1.7;color:var(--ink)">Clinical research is the cornerstone of modern medicine. Every breakthrough treatment — from vaccines to cancer therapies — began with volunteers who believed in progress. At BetterAhead, we make that connection possible.</div>' +
        '<div style="background:var(--indigo-600);color:#fff;border-radius:12px;padding:20px;margin-top:20px">' +
          '<div style="display:flex;align-items:center;gap:10px;margin-bottom:10px"><div style="color:#fff">' + App.icon("heart",{size:20}) + '</div><b>Our mission</b></div>' +
          '<p style="font-size:13.5px;opacity:.9;margin:0">To accelerate medical breakthroughs by making clinical research more accessible, trustworthy, and impactful.</p>' +
        '</div>' +
      '</div>' +
    '</div>' +
    '<div class="impact"><div class="card">' +
      '<h3 style="margin-bottom:22px">Our values</h3>' +
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:24px">' +
        value("users","People First","We prioritize the well-being, safety, and voice of every participant.") +
        value("shield","Integrity","We uphold the highest standards of ethics, transparency, and trust.") +
        value("chart","Collaboration","We believe progress happens when we work together.") +
        value("heart","Impact","We are driven by the potential to improve and save lives.") +
      '</div>' +
    '</div></div>' +
    '<div class="impact"><div class="card" style="background:var(--indigo-50)">' +
      '<div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">' +
        '<div style="color:var(--indigo-600)">' + App.icon("clipboard",{size:28}) + '</div>' +
        '<div style="flex:1;min-width:200px"><b style="font-size:16px">Better research starts with strong partnerships.</b><p style="color:var(--muted);font-size:13.5px;margin:4px 0 0">Join us in building a healthier future.</p></div>' +
        '<button class="btn btn-primary" id="aboutCta">Partner with us</button>' +
      '</div>' +
    '</div></div>';

  App._set('<div class="land">' + App._pubNav("#/about") + '<div class="land">' + body + '</div></div>');
  App.wireLinks();
  App.qs("#aboutCta") && App.qs("#aboutCta").addEventListener("click", () => App.go("#/contact"));
};

/* ---------------------------------------------------------------------------
   Resources page
   --------------------------------------------------------------------------- */
App.renderPublicResources = function () {
  const topic = (ic, title, desc) =>
    '<div data-topic="' + App.esc(title) + '" style="background:#fff;border-radius:12px;padding:20px;box-shadow:var(--shadow);cursor:pointer;transition:box-shadow .15s" onmouseover="this.style.boxShadow=\'0 4px 16px rgba(99,102,241,.18)\'" onmouseout="this.style.boxShadow=\'var(--shadow)\'">' +
    '<div style="color:var(--indigo-600);margin-bottom:10px">' + App.icon(ic,{size:28}) + '</div>' +
    '<b style="font-size:15px">' + title + '</b>' +
    '<p style="font-size:13px;color:var(--muted);margin:6px 0 10px">' + desc + '</p>' +
    '<div style="color:var(--indigo-600);font-size:13px;font-weight:600">Learn more ›</div></div>';

  const body =
    '<div class="hero" style="align-items:center;padding-bottom:0">' +
      '<div>' +
        '<div style="display:inline-flex;align-items:center;gap:8px;background:var(--indigo-50);color:var(--indigo-600);padding:6px 14px;border-radius:99px;font-size:13px;font-weight:600;margin-bottom:18px">' + App.icon("book",{size:15}) + ' Resources</div>' +
        '<h1 style="font-size:clamp(28px,5vw,48px);line-height:1.15">Knowledge. Tools.<br><span style="color:var(--indigo-600)">Support.</span></h1>' +
        '<p class="lead">Explore helpful resources to learn more about clinical research, participation, and how we support you every step of the way.</p>' +
      '</div>' +
      '<div style="flex:1;min-width:240px;background:var(--indigo-50);border-radius:16px;padding:36px;display:flex;align-items:center;justify-content:center">' +
        '<div style="color:var(--indigo-300)">' + App.icon("book",{size:80}) + '</div>' +
      '</div>' +
    '</div>' +
    '<div class="impact"><div class="card">' +
      '<h3 style="margin-bottom:20px">Browse by topic</h3>' +
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px">' +
        topic("clipboard","About Clinical Research","Learn the basics and how research leads to new treatments.") +
        topic("users","For Participants","Everything you need to know about getting involved.") +
        topic("microscope","For Researchers","Tools, guidelines, and information for your studies.") +
        topic("shield","Safety & Privacy","How we protect your data and prioritize your well-being.") +
        topic("help","FAQs","Find answers to common questions from our community.") +
      '</div>' +
    '</div></div>' +
    '<div class="impact"><div class="card" style="background:var(--indigo-50)">' +
      '<div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">' +
        '<div style="color:var(--indigo-600)">' + App.icon("mail",{size:28}) + '</div>' +
        '<div style="flex:1;min-width:200px"><b style="font-size:16px">Can\'t find what you\'re looking for?</b><p style="color:var(--muted);font-size:13.5px;margin:4px 0 0">Our team is here to help.</p></div>' +
        '<button class="btn btn-primary" id="resContactBtn">Contact us</button>' +
      '</div>' +
    '</div></div>';

  App._set('<div class="land">' + App._pubNav("#/resources") + '<div class="land">' + body + '</div></div>');
  App.wireLinks();
  App.qs("#resContactBtn") && App.qs("#resContactBtn").addEventListener("click", () => App.go("#/contact"));

  const topicContent = {
    "About Clinical Research": {
      icon: "clipboard",
      sections: [
        { h: "What is clinical research?", b: "Clinical research studies how diseases develop and how new treatments affect people. It includes clinical trials — carefully designed studies that test whether a new drug, device, or procedure is safe and effective." },
        { h: "How does a clinical trial work?", b: "Trials are conducted in phases (1–4), each designed to answer specific questions about safety and effectiveness. Participants are monitored closely throughout, and data is collected to evaluate outcomes." },
        { h: "Why does it matter?", b: "Every medical treatment in use today was approved because of clinical research. Participants directly contribute to discoveries that can help millions of people in the future." }
      ]
    },
    "For Participants": {
      icon: "users",
      sections: [
        { h: "Who can participate?", b: "Each study has specific eligibility criteria — typically based on age, diagnosis, medications, and health history. You can find out if you qualify through our free pre-screening questionnaire." },
        { h: "Is it safe?", b: "Safety is the top priority in any clinical trial. All studies are reviewed by an Institutional Review Board (IRB) and closely monitored. You can withdraw at any time without penalty." },
        { h: "What does participation involve?", b: "Depending on the study, you may attend clinic visits, complete surveys, provide lab samples, or take an investigational medication. Your coordinator will explain everything in advance." }
      ]
    },
    "For Researchers": {
      icon: "microscope",
      sections: [
        { h: "How do I list my study?", b: "Create a coordinator account, set up your trial profile with eligibility criteria, and our platform will begin surfacing your study to matched participants in our network." },
        { h: "What tools are available?", b: "The BetterAhead coordinator portal includes participant management, eligibility assessment, automated reminders, secure messaging, document sharing, and enrollment reporting." },
        { h: "What support do you provide?", b: "Our team is available to help with study setup, recruitment strategy, and ongoing coordination. We also offer data export and integration with common clinical research systems." }
      ]
    },
    "Safety & Privacy": {
      icon: "shield",
      sections: [
        { h: "How is my data protected?", b: "All personal and health data is encrypted in transit and at rest. We follow HIPAA regulations and industry-standard security practices. Your data is never sold or shared without your explicit consent." },
        { h: "Who can see my information?", b: "Only your assigned study team and authorized BetterAhead staff can access your personal data. For research reporting, all data is de-identified before use." },
        { h: "Your rights", b: "You have the right to access, correct, or delete your data at any time. You can also withdraw consent for trial matching. Contact us at info@betteraheadresearch.org to make a request." }
      ]
    },
    "FAQs": {
      icon: "help",
      sections: [
        { h: "Is there a cost to participate?", b: "No — participating in a clinical trial through BetterAhead is always free. Some studies also provide compensation for time and travel." },
        { h: "Can I participate in more than one study?", b: "That depends on each study's eligibility criteria. Some studies allow concurrent participation; others do not. Your coordinator will let you know." },
        { h: "What happens if I want to stop?", b: "You can withdraw from a study at any time without any penalty or impact on your regular medical care. Just inform your coordinator." }
      ]
    }
  };

  App.qsa("[data-topic]").forEach(card => {
    card.style.cursor = "pointer";
    card.addEventListener("click", () => {
      const key = card.getAttribute("data-topic");
      const c = topicContent[key];
      if (!c) return;
      const body = c.sections.map(s =>
        '<div style="margin-bottom:18px"><b style="font-size:14px;display:block;margin-bottom:6px;color:var(--ink)">' + App.esc(s.h) + '</b>' +
        '<p style="font-size:13.5px;line-height:1.75;color:var(--muted);margin:0">' + App.esc(s.b) + '</p></div>'
      ).join("");
      App.modal(
        '<div class="modal-hd"><div style="display:flex;align-items:center;gap:10px">' +
        '<div style="width:34px;height:34px;border-radius:9px;background:var(--indigo-50);color:var(--indigo-600);display:flex;align-items:center;justify-content:center">' + App.icon(c.icon, {size:17}) + '</div>' +
        '<h3>' + App.esc(key) + '</h3></div>' +
        '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", {size:16}) + '</button></div>' +
        '<div class="modal-body">' + body + '</div>'
      );
      document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
    });
  });
};

/* ---------------------------------------------------------------------------
   Contact page
   --------------------------------------------------------------------------- */
App.renderContact = function () {
  const infoRow = (ic, label, val) =>
    '<div style="display:flex;gap:14px;align-items:flex-start;margin-bottom:20px">' +
    '<div style="width:42px;height:42px;border-radius:50%;background:var(--indigo-50);color:var(--indigo-600);display:flex;align-items:center;justify-content:center;flex:none">' + App.icon(ic,{size:20}) + '</div>' +
    '<div><b style="font-size:15px">' + label + '</b><div style="font-size:13.5px;color:var(--muted);margin-top:3px">' + val + '</div></div></div>';
  const sideLink = (ic, title, desc) =>
    '<div style="display:flex;gap:12px;align-items:flex-start;margin-bottom:18px">' +
    '<div style="color:var(--indigo-600);flex:none;margin-top:2px">' + App.icon(ic,{size:20}) + '</div>' +
    '<div><b>' + title + '</b><p style="font-size:13px;color:var(--muted);margin:3px 0 0">' + desc + '</p></div></div>';

  const body =
    '<div style="display:grid;grid-template-columns:1fr 2fr 1fr;gap:28px;padding:28px 34px;max-width:1200px;margin:0 auto;flex-wrap:wrap">' +
      '<div>' +
        '<div style="display:inline-flex;align-items:center;gap:8px;background:var(--indigo-50);color:var(--indigo-600);padding:6px 14px;border-radius:99px;font-size:13px;font-weight:600;margin-bottom:18px">' + App.icon("message",{size:15}) + ' Contact Us</div>' +
        '<h1 style="font-size:clamp(24px,4vw,40px);line-height:1.2;margin-bottom:10px">We\'re here<br>to <span style="color:var(--indigo-600)">help.</span></h1>' +
        '<p style="font-size:14px;color:var(--muted);margin-bottom:24px">Have a question or need support? Our team is ready to assist you.</p>' +
        infoRow("mail","Email Us","info@betteraheadresearch.org") +
        infoRow("phone","Call Us","(617) 555-0198") +
        infoRow("clock","Hours","Monday – Friday<br>9:00 AM – 5:00 PM ET") +
      '</div>' +
      '<div style="background:#fff;border-radius:16px;box-shadow:var(--shadow-lg);padding:28px">' +
        '<h3 style="margin-bottom:6px">Send us a message</h3>' +
        '<p style="font-size:13.5px;color:var(--muted);margin-bottom:20px">We typically respond within 1 business day.</p>' +
        '<div class="field"><label class="field-label">Full Name</label><input class="input" id="ctcName" placeholder="Enter your full name"></div>' +
        '<div class="field"><label class="field-label">Email</label><input class="input" id="ctcEmail" type="email" placeholder="Enter your email address"></div>' +
        '<div class="field"><label class="field-label">Message</label><textarea class="input" id="ctcMsg" rows="5" placeholder="How can we help you?"></textarea></div>' +
        '<button class="btn btn-primary btn-block" id="ctcSend">Send message</button>' +
      '</div>' +
      '<div>' +
        '<b style="font-size:15px;display:block;margin-bottom:18px">Other ways to connect</b>' +
        sideLink("help","Help Center","Browse answers to common questions.") +
        sideLink("book","Resources","Explore guides, articles, and tools.") +
        sideLink("shield","For Urgent Concerns","If this is an urgent safety issue, please call 911 or your local emergency services.") +
      '</div>' +
    '</div>' +
    '<div style="text-align:center;padding:20px 34px 40px;border-top:1px solid var(--border)">' +
      '<div style="color:var(--indigo-600);margin-bottom:10px">' + App.icon("heart",{size:24}) + '</div>' +
      '<b>Thank you for being part of the research community.</b>' +
      '<p style="font-size:13.5px;color:var(--muted);margin-top:4px">Together, we can create a healthier future.</p>' +
    '</div>';

  App._set('<div class="land">' + App._pubNav("#/contact") + '<div style="min-height:80vh">' + body + '</div></div>');
  App.wireLinks();
  App.qs("#ctcSend") && App.qs("#ctcSend").addEventListener("click", () => {
    const name = App.qs("#ctcName").value.trim(), email = App.qs("#ctcEmail").value.trim(), msg = App.qs("#ctcMsg").value.trim();
    if (!name) return App.toast("Please enter your name", "error");
    if (!/.+@.+\..+/.test(email)) return App.toast("Please enter a valid email", "error");
    if (!msg) return App.toast("Please write a message", "error");
    App.toast("Message sent! We'll be in touch within 1 business day.", "success");
    App.qs("#ctcName").value = ""; App.qs("#ctcEmail").value = ""; App.qs("#ctcMsg").value = "";
  });
};

/* ---------------------------------------------------------------------------
   Terms & Privacy modal helpers
   --------------------------------------------------------------------------- */
App._termsContent = function () {
  const s = (n, title, body) =>
    '<div style="margin-bottom:20px"><b style="font-size:14px;display:block;margin-bottom:6px">' + n + '. ' + title + '</b>' +
    '<p style="font-size:13.5px;line-height:1.75;color:var(--muted);margin:0">' + body + '</p></div>';
  return s(1,"Acceptance of Terms","By accessing and using this website (the \"Site\"), you agree to be bound by these Terms and Conditions and all applicable laws and regulations. If you do not agree with any of these terms, you are prohibited from using or accessing this site.") +
    s(2,"Purpose of the Site","This Site functions as a platform to connect individuals interested in participating in clinical trials with clinical research organizations, investigators, and trial sponsors. The Site does not provide medical advice, diagnosis, or treatment. Content on this Site is for informational purposes only and should not replace professional medical expertise.") +
    s(3,"User Accounts and Eligibility","You agree to provide accurate, current, and complete information; maintain the security of your account credentials; and confirm that you are at least 18 years of age, or possess legal parental or guardian consent if registering on behalf of a minor.") +
    s(4,"Prohibited Uses","You agree not to use the Site for any unlawful purpose, or in any way that could damage, disable, overburden, or impair the Site, or interfere with any other party's use and enjoyment of the Site.") +
    s(5,"Limitation of Liability","In no event shall the Site owners, partners, or affiliates be liable for any damages arising out of the use or inability to use the materials on the Site, even if notified of the possibility of such damage.") +
    s(6,"Modifications to Terms","We reserve the right to revise these terms of service at any time without notice. By using this website, you are agreeing to be bound by the then-current version of these Terms and Conditions.");
};

App._privacyContent = function () {
  const s = (n, title, body) =>
    '<div style="margin-bottom:20px"><b style="font-size:14px;display:block;margin-bottom:6px">' + n + '. ' + title + '</b>' +
    '<p style="font-size:13.5px;line-height:1.75;color:var(--muted);margin:0">' + body + '</p></div>';
  return s(1,"Information We Collect","We collect contact information (name, email, phone, address); health and medical information (medical history, diagnoses, medications, age, biological sex, and screening questionnaire answers); and technical data (IP address, browser type, usage patterns, and cookies).") +
    s(2,"How We Use Your Information","We process your information to determine potential trial eligibility, connect you with research clinics after explicit consent, send updates about matching trials, and improve our website functionality and user experience.") +
    s(3,"Sharing and Disclosure","We share your information only: with your explicit consent; with trusted service providers under strict data protection agreements; or as required by law, subpoena, or government regulation.") +
    s(4,"Data Security","We implement robust administrative, technical, and physical security measures including data encryption in transit and at rest. However, no method of transmission over the internet is completely secure.") +
    s(5,"Your Rights and Choices","Depending on your jurisdiction, you may have the right to access the personal information we hold, request correction or deletion of your data, and withdraw consent for trial matching at any time.") +
    s(6,"Retaining Your Data","We retain your health and contact data only for as long as necessary to fulfill recruitment purposes or to comply with legal, regulatory, or reporting requirements.");
};

App.showTermsModal = function () {
  App.modal(
    '<div class="modal-hd"><h3>' + App.icon("fileText", {size:18}) + ' Terms &amp; Conditions</h3>' +
    '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", {size:16}) + '</button></div>' +
    '<div class="modal-body" style="max-height:70vh;overflow-y:auto">' +
    '<p style="font-size:12px;color:var(--muted);margin-bottom:18px">Last updated: June 2024</p>' +
    App._termsContent() + '</div>'
  );
  document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
};

App.showPrivacyModal = function () {
  App.modal(
    '<div class="modal-hd"><h3>' + App.icon("shield", {size:18}) + ' Privacy Policy</h3>' +
    '<button class="modal-close" id="modalCloseBtn">' + App.icon("x", {size:16}) + '</button></div>' +
    '<div class="modal-body" style="max-height:70vh;overflow-y:auto">' +
    '<p style="font-size:12px;color:var(--muted);margin-bottom:18px">Last updated: June 2024</p>' +
    App._privacyContent() + '</div>'
  );
  document.getElementById("modalCloseBtn").addEventListener("click", App.closeModal);
};

/* ---------------------------------------------------------------------------
   Terms & Conditions page
   --------------------------------------------------------------------------- */
App.renderTerms = function () {
  const section = (n, title, body) =>
    '<div style="margin-bottom:28px"><h3 style="font-size:16px;margin-bottom:8px">' + n + '. ' + title + '</h3>' +
    '<p style="font-size:14px;line-height:1.8;color:var(--muted)">' + body + '</p></div>';

  const content =
    section(1,"Acceptance of Terms","By accessing and using this website (the \"Site\"), you agree to be bound by these Terms and Conditions and all applicable laws and regulations. If you do not agree with any of these terms, you are prohibited from using or accessing this site.") +
    section(2,"Purpose of the Site","This Site functions as a platform to connect individuals interested in participating in clinical trials with clinical research organizations, investigators, and trial sponsors. The Site does not provide medical advice, diagnosis, or treatment. Content on this Site is for informational purposes only and should not replace professional medical expertise. Pre-screening questionnaires do not guarantee eligibility or enrollment in any trial.") +
    section(3,"User Accounts and Eligibility","To use certain features or submit information, you may be required to register or provide personal details. You agree to: provide accurate, current, and complete information; maintain the security of your account credentials if applicable; confirm that you are at least 18 years of age, or possess legal parental or guardian consent if registering on behalf of a minor.") +
    section(4,"Prohibited Uses","You agree not to use the Site for any unlawful purpose or any purpose prohibited under this clause. You agree not to use the Site in any way that could damage, disable, overburden, or impair the Site, or interfere with any other party's use and enjoyment of the Site.") +
    section(5,"Limitation of Liability","In no event shall the Site owners, partners, or affiliates be liable for any damages (including, without limitation, damages for loss of data or profit, or due to business interruption) arising out of the use or inability to use the materials on the Site, even if notified orally or in writing of the possibility of such damage.") +
    section(6,"Modifications to Terms","We reserve the right to revise these terms of service at any time without notice. By using this website, you are agreeing to be bound by the then-current version of these Terms and Conditions.");

  App._set(
    '<div class="land">' + App._pubNav("") +
    '<div style="max-width:760px;margin:0 auto;padding:40px 34px 60px">' +
      '<h1 style="font-size:32px;margin-bottom:6px">Terms &amp; Conditions</h1>' +
      '<p style="color:var(--muted);font-size:13.5px;margin-bottom:36px">Last updated: June 2024</p>' +
      content +
      '<div style="margin-top:32px;padding-top:24px;border-top:1px solid var(--border);font-size:13px;color:var(--muted)">If you have questions about these Terms, please <a class="link" data-link="#/contact">contact us</a>.</div>' +
    '</div></div>'
  );
  App.wireLinks();
};

/* ---------------------------------------------------------------------------
   Privacy Policy page
   --------------------------------------------------------------------------- */
App.renderPrivacy = function () {
  const section = (n, title, body) =>
    '<div style="margin-bottom:28px"><h3 style="font-size:16px;margin-bottom:8px">' + n + '. ' + title + '</h3>' +
    '<p style="font-size:14px;line-height:1.8;color:var(--muted)">' + body + '</p></div>';

  const content =
    section(1,"Information We Collect","We collect information that identifies, relates to, describes, or could reasonably be linked with you (\"Personal Information\"). This includes: Contact Information (name, email address, phone number, and postal address); Health and Medical Information (medical history, current diagnoses, medications, age, biological sex, and answers to preliminary eligibility screening questionnaires); and Technical Data (IP address, browser type, usage patterns, and cookies collected automatically when you visit the Site).") +
    section(2,"How We Use Your Information","We process your information to facilitate the clinical trial recruitment process, specifically to: determine potential eligibility for specific clinical trials based on your pre-screening inputs; connect you with research clinics, trial coordinators, or sponsors if you meet preliminary criteria and express consent; send you updates regarding new trials that may match your profile; and improve our website functionality and user experience.") +
    section(3,"Sharing and Disclosure of Information","Your health and personal data are handled with strict confidentiality. We share your information only under the following circumstances: with your explicit consent (we pass your contact and pre-screening health details to verified clinical trial sites or investigators only after you explicitly authorize us to do so); with service providers (trusted third-party vendors who perform services on our behalf, subject to strict data protection agreements); or for legal compliance (if required by law, subpoena, or government regulation).") +
    section(4,"Data Security","We implement robust administrative, technical, and physical security measures designed to protect your health and personal information from unauthorized access, disclosure, or modification. This includes data encryption both in transit and at rest. However, no method of transmission over the internet is completely secure, and we cannot guarantee absolute security.") +
    section(5,"Your Rights and Choices","Depending on your jurisdiction (such as California or the EU), you may have specific rights regarding your personal and health data, including: the right to access the personal information we hold about you; the right to request the correction or deletion of your data; and the right to withdraw your consent for trial matching at any time.") +
    section(6,"Retaining Your Data","We retain your health and contact data only for as long as necessary to fulfill recruitment purposes or to comply with legal, regulatory, or reporting requirements.");

  App._set(
    '<div class="land">' + App._pubNav("") +
    '<div style="max-width:760px;margin:0 auto;padding:40px 34px 60px">' +
      '<h1 style="font-size:32px;margin-bottom:6px">Privacy Policy</h1>' +
      '<p style="color:var(--muted);font-size:13.5px;margin-bottom:36px">Last updated: June 2024</p>' +
      content +
      '<div style="margin-top:32px;padding-top:24px;border-top:1px solid var(--border);font-size:13px;color:var(--muted)">If you have questions about our Privacy Policy, please <a class="link" data-link="#/contact">contact us</a>.</div>' +
    '</div></div>'
  );
  App.wireLinks();
};

/* ---------------------------------------------------------------------------
   Registration API call (sends to backend → AWS Cognito)
   --------------------------------------------------------------------------- */
App._registerUser = async function (payload) {
  const form = new FormData();
  Object.entries(payload).forEach(([k, v]) => { if (v != null && k !== "medicalFile" && k !== "password") form.append(k, v); });
  if (payload.password) form.append("password", payload.password);
  if (payload.medicalFile) form.append("medicalFile", payload.medicalFile);
  const res = await fetch("/auth/register", { method: "POST", body: form });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Registration failed");
  }
  return res.json();
};
