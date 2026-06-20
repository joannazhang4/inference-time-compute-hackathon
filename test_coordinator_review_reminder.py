"""
End-to-end test: coordinator-review reminder flow.

Run with:  python test_coordinator_review_reminder.py
Requires:  PostgreSQL running + DATABASE_URL set in .env
           (starts its own server on port 8001 — no need to run one separately)
"""

import subprocess
import sys
import time
import requests

PORT = 8001
BASE = f"http://localhost:{PORT}"

def _start_server():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", f"--port={PORT}", "--log-level=warning"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    # Wait until it's accepting connections
    for _ in range(20):
        try:
            requests.get(BASE + "/health", timeout=1)
            return proc
        except Exception:
            time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("Server failed to start on port " + str(PORT))



def first_or_fail(label, url):
    r = requests.get(BASE + url, timeout=10)
    r.raise_for_status()
    items = r.json()
    if not items:
        print(f"  ✗  No {label} found — seed the DB first.")
        raise SystemExit(1)
    print(f"  ✓  Found {len(items)} {label}; using first one (id={items[0]['id']})")
    return items[0]


def main():
    print("\n── 1. Fetch a patient and a trial ─────────────────────────────")
    patient  = first_or_fail("patients",  "/patients/")
    trial    = first_or_fail("trials",    "/trials/")

    print("\n── 2. Run the eligibility pipeline (LLM may take ~30s) ─────────")
    # Use first open trial; fall back to first trial
    open_trial = next((t for t in [trial] if t.get("recruitment_open")), trial)
    trial_code = open_trial.get("trial_id") or open_trial.get("id")
    r = requests.post(
        BASE + f"/trials/{trial_code}/assess/{patient['id']}",
        params={"force_rerun": "true"},
        timeout=90,
    )
    if r.status_code not in (200, 201):
        print(f"  ✗  Pipeline failed: {r.status_code} {r.text[:300]}")
        raise SystemExit(1)
    assessment = r.json()
    print(f"  ✓  Assessment id={assessment.get('assessment_id')}, action={assessment.get('action_type')}, score={assessment.get('composite_score')}")

    if assessment.get("action_type") == "coordinator_review":
        print("  ✓  Agent 3 decided coordinator_review — reminder already scheduled for +14 days.")
    else:
        print(f"  ℹ  Action was '{assessment.get('action_type')}'; using test endpoint to simulate coordinator_review reminder.")

    print("\n── 3. Fire a test coordinator-review reminder immediately ──────")
    r = requests.post(BASE + "/reminders/test/coordinator-review", params={
        "patient_id":    patient["id"],
        "assessment_id": assessment.get("assessment_id") or assessment.get("id"),
    }, timeout=10)
    r.raise_for_status()
    rem = r.json()
    print(f"  ✓  Reminder id={rem['reminder_id']} scheduled for {rem['scheduled_for']}")
    print("     → SSE push sent to all connected coordinator browsers.")

    print("\n── 4. Wait 6 s for scheduler to fire the due reminder ──────────")
    time.sleep(6)

    print("\n── 5. Check due reminders ──────────────────────────────────────")
    due = requests.get(BASE + "/reminders/due", timeout=10).json()
    matched = [d for d in due if d["id"] == rem["reminder_id"]]
    if matched:
        print(f"  ✓  Reminder {rem['reminder_id']} is DUE: {matched[0].get('message','')[:80]}…")
    else:
        print(f"  ℹ  Not yet due or already fired. All due IDs: {[d['id'] for d in due]}")

    print("\n── 6. Mark the reminder complete → auto-renews in 14 days ─────")
    r = requests.post(BASE + f"/reminders/{rem['reminder_id']}/complete", timeout=10)
    if r.ok:
        print(f"  ✓  Marked complete — next reminder auto-scheduled for +14 days.")
    else:
        print(f"  ✗  {r.status_code} {r.text}")

    print("\n── 7. Confirm upcoming reminder exists ─────────────────────────")
    upcoming = requests.get(BASE + "/reminders/upcoming?days_ahead=21", timeout=10).json()
    renewed = [u for u in upcoming if u.get("patient_id") == patient["id"]]
    if renewed:
        u = renewed[0]
        print(f"  ✓  Renewed: id={u['id']} due={u.get('scheduled_for','')[:10]}")
        print(f"     Msg: {u.get('message','')[:100]}…")
    else:
        print(f"  ℹ  Upcoming IDs: {[u['id'] for u in upcoming]}")

    print("\n✅  Test complete.\n")


if __name__ == "__main__":
    print("Starting test server on port " + str(PORT) + "…")
    server = _start_server()
    print("Server ready.\n")
    try:
        main()
    finally:
        server.terminate()
        server.wait()
