# BDM field tool: build plan

Deadline: 29 Dec 2026, 6:30 pm IST. Send GitHub link to fde@agentmail.to.

## How to work
- Build ONE milestone at a time. Stop after each so I can test it.
- After I approve: commit with the given message and push.
- Never commit `.env`, the connection string or any secret.
- Keep code simple. No features outside this file.

## Stack and deployment
- Frontend: React with Vite (mobile-first; BDMs use iPhones). Deploy on Vercel.
- Backend: FastAPI. Deploy on Render.
- Database: PostgreSQL on Neon (connection needs SSL).
- Env vars: `DATABASE_URL` (Render, and local `.env`), `VITE_API_URL` (Vercel),
  `FRONTEND_ORIGIN` for CORS (Render). Commit only `.env.example`.
- The live link is how the reviewer runs it. Docker is not needed.
- Page refresh must work on Vercel (rewrite routes to index.html).

## Repository
- Push `data/` (the four supplied CSVs, fake data, never edited).
- Do not push `design_examples/`, `.env`, `node_modules/`, `__pycache__/`, `.venv/`.

## Business
Apple iPhone distributor in Tamil Nadu. 12 BDMs visit retail outlets. The
manager cannot see or trust what happens. Build for the BDM first.

## Rules

### Date
- Demo "today" starts at Monday 2026-08-03, stored in one server setting.
- It also moves one day for each real day (IST) since the last load: stored date + days since the
  stored anchor date. A "Next day" button skips ahead. Business rules only ever use this demo date.
- The real clock is used only to count those days, and for visit time and code expiry.

### Data cleaning (in the load script, safe to re-run; re-running wipes app data and resets the date)
- Town: lowercase, then map cbe, madras, mdu, nellai, tanjore, tiruppur, tiruchirappalli
  (40 spellings -> 12 towns). Stop on an unknown town.
- Dates: YYYY-MM-DD, DD/MM/YYYY (day first), DD-Mon-YY.
- Credit Days: "30 days" -> 30; COD and blank -> 0.
- Phones: strip +91/91, spaces and hyphens; "0" and blank -> none.
- Trim names; show outlet code if name is blank. Visit log names come from the outlet master.
- Merge visit purposes (followup/Follow up, routine/Routine visit). Other blanks stay empty.
- Missing billing month = 0. "Billed" means units > 0.
- Sure duplicate (8 pairs): same name, phone and location -> count once; add billing and visits
  to the lower code.
- Possible duplicate: same name (ignoring "- Branch") and coordinates to 3 decimals -> flag only.
- Use billing, not Status, to judge activity.

### Today's list (per BDM, 7 shops, outlets in the BDM's town)
- 2 "other" (overdue dues first, then agreed help not done) + 3 stopped billing (billed before,
  0 in July) + 2 billing drop (July < June).
- No "other": 4 stopped + 3 drop. One "other": 1 other + 4 stopped + 2 drop.
- A short group is filled by the other, then by longest since last visit.
- Within a reason: Multi-Yard first, then higher average billing (Feb-Jul units / 6).
- Show the reason on each row. A visited shop drops off until next Monday, unless a due or
  promise becomes overdue. Unvisited carry forward. "All my shops" shows everything.

### Visit screen
Show June and July units at the top. Never more than five items, by type (keep in a config file):
- General Trade, Mobile Specialist: last month, what is holding them back, our help, collect, next order
- Premium Reseller: last month, walk-ins, grow sales (help question sits inside), collect, next order
- Multi-Yard: last month, grow sales, our help, collect, next order

"Last month's performance" is shown automatically from billing and counts as one of the five items;
the BDM types nothing for it.
"Our help" is the promise control, not a second field.
"Collect" and "next order" fields: due collected, phones ordered, order value, paid now.
Paid now cannot exceed order value. The unsent visit is saved in the browser (patchy signal).
Every checklist field is checked before "Send code to owner". "Save as Unconfirmed" is not held to
this, so saving is never blocked.

### Promises
- Optional. Created only if BDM and owner agree; at most one new one per visit.
- "Did you agree on any help?" No / Yes.
- Dropdown: Display stand, Send stock, Scheme or offer, Staff training, Other
  (text box only for Other). Due date required. Optional note.
- On Premium Reseller visits this control sits inside "grow sales".
- The BDM owns it. Open promises show on the next visit: done / not done.
  If not done: reason and new date. Past due date = Overdue.

### Dues
- No opening dues exist; start at 0 and label "from orders in this app".
- New due = order value - paid now. Pay by = visit date + credit days
  (0 days: overdue the next day).
- Collections pay the oldest due first. Cannot collect more than is due.

### Owner code
- 4 digits, generated and checked on the server, 10 min expiry, 3 tries.
- Editing any detail cancels the code.
- No real SMS. Show a popup labelled "DEMO: message on owner's phone" with all
  details: holding back, help agreed (or "No help agreed"), earlier promise
  status, due collected, new order, paid now, new due, pay-by date, code.
- No phone: "Send code" is disabled and the reason is preset to "no phone".
- Unconfirmed visits still record order, collection, due and promise.
- No code: save as Unconfirmed with a reason (owner away, no phone, no signal,
  owner disagrees, other). Never block saving.

### Manager view (read only)
- Page 1: per BDM: visits this week / shops listed this week, quiet shops not
  visited, agreed help not done. Plus a short "Needs attention" list.
- Page 2: one BDM's shops: June -> July, visit (Confirmed/Unconfirmed + reason),
  promise, due. Click to see what was entered.
- A small line for possible duplicates.
- Page 2 order: quiet and not visited, then falling, then the rest. "Quiet" = stopped billing.
- "Shops listed this week" = visited this week + unvisited shops on today's list.

## Pages

### Page 1: BDM, today's shops
BDM dropdown (no login), demo date, 7 ranked shops each with its reason,
"All my shops" button, "Next day" button. Tap a shop to open Page 2.

### Page 2: BDM, visit (checklist depends on outlet type)
Shop name and type, June and July units, current due, open promise (done / not
done), five checklist inputs, promise (No / Yes), "Send code to owner".

### Page 3: Demo, owner's phone (popup over Page 2)
All visit details and the 4-digit code. After closing: code box, "Confirm",
"No code: save as Unconfirmed" with a reason.

### Page 4: Manager, all BDMs
Table: BDM, visits this week, quiet shops not visited, agreed help not done.
"Needs attention" list and possible duplicates line. Click a BDM for Page 5.

### Page 5: Manager, one BDM's shops
Table: shop, June -> July, visit (Confirmed / Unconfirmed + reason), promise,
due. Click a shop to see what the BDM entered.

A simple "BDM / Manager" switch moves between the two sides.

## Milestones

### M1 Data foundation (by 8:30 am)
Project skeleton, schema, load script into Neon, `.gitignore`. Deploy an empty
app to Vercel and Render now so deployment problems show early.
Done when: row counts print and the Vercel page reaches the Render API.
Deploys need GitHub, so one push of the skeleton is allowed before approval.
Start `README.md` here and update it at every milestone.
Commit: `M1: data loading and cleaning`

### M2 Today's list (by 10:00 am)
Page 1.
Done when: two BDMs show different lists.
Commit: `M2: BDM priority list`

### M3 Visit, dues, owner code (by 1:00 pm)
Pages 2 and 3.
Done when: one visit saves Confirmed and another Unconfirmed.
If not working by 1:00 pm: drop dues calculation, only record amounts.
Commit: `M3: visit flow`

### M4 Promises (by 2:00 pm)
Follow-up on next visit, overdue, Next day button.
Done when: a promise saved today shows on a later visit.
Commit: `M4: promise follow-up`

### M5 Manager view (by 3:00 pm)
If M4 is not done by 3:00 pm, shrink the manager view to one table.
Pages 4 and 5.
Done when: a new visit appears there. No new features after 3:00 pm.
Commit: `M5: manager pages`

### M6 Submission (by 5:45 pm)
Reset the database (re-run the load script), test the live link on a phone and
in a private window, README (with the live link), AI-USAGE.md, 5-minute video.
Commit: `M6: docs and final fixes`

README is written for Ajay (the founder), short and plain, each decision with its reason:
1. What it is, live link, one BDM walkthrough, how to run locally (under 15 minutes); first load
   may be slow if the server was idle.
2. Design decisions: BDM first; the 7 raw checklist items (last month, holding back, our help,
   walk-ins, grow sales, collect, next order), which five per type and why (July units per billing
   shop: Multi-Yard 18.6, Premium 15.6, General 13.1, Mobile Specialist 11.8); list ranking;
   agreed help owned by the BDM; owner code (shows which shop was visited where three share a
   wall, never blocks); dues start at 0.
3. Assumptions: all rules above; today = Mon 3 Aug; missing month = 0.
4. Data cleaning, including why duplicates count once (they inflate coverage).
5. Left out and why: real login, real SMS, link for absent owners, weekly beat planning, route
   planning, order-vs-billing check, charts.
6. What next: one-time link with a random token, valid 48 hours.
The README describes only what is actually built.

The video opens one supplied row and shows what the build does with it, and names one thing
deliberately left out and why.

AI-USAGE.md must list tools used and what for, one place the AI was wrong and how it was caught.
Real examples from planning: Claude suggested showing what each shop owes, but the data has no
dues; it suggested 1 Aug 2026 as "today" without noticing it is a Saturday.

Optional only if ahead: +7 days button, sample dues (labelled), offline drafts.
