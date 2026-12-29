# BDM field tool

A phone-first web tool for the twelve BDMs: who to visit today, what to talk about, what was agreed, and proof that the visit happened.

**Status:** the BDM flow (daily list, visit, dues, owner code, follow-up) and a read-only manager view are built.

## Live link

https://intersect-bdm-sable.vercel.app

The first load can take about a minute, because the free server sleeps when idle.

## Using it

Choose your name to see today's seven shops, each with the reason it is there. "All my shops" shows the whole territory in the same order.

Tap a shop to record the visit: the checklist for that type, any help agreed, money collected and the next order. Then either:

- **Send code to owner.** Every checklist field must be filled in first (0 is fine where there is no order or collection). A popup stands in for the SMS. Enter the code it shows, and the visit is saved as **Confirmed**.
- **Save as Unconfirmed**, with a reason.

**Follow-up.** Help agreed earlier shows at the top of the next visit. Mark it done, or not done with a reason and a new date. Past its date it shows as overdue and the shop returns to the list.

**The date.** The demo starts on 3 August and moves one day for each real day. **Next day** skips ahead, so you can see carry-over, overdue help and overdue payments straight away. It changes the date for everyone using the app. A real version would use the calendar and have no button.

The code lasts 10 minutes and allows 3 tries, and changing any detail cancels it. What you type is kept on the phone until the visit is saved, so a lost signal does not lose it. Because this is a demo, the code is sent back to the BDM's screen for the popup; a real build would send it only to the owner.

## The manager view

Switch to **Manager** at the top. It is read only.

- **All BDMs:** shops visited out of shops listed this week, quiet shops not yet visited (billed before, nothing in July) and agreed help not done. "Needs attention" lists overdue help, overdue payments and unconfirmed visits.
- **One BDM:** quiet and unvisited shops first, then falling ones. Tap a shop to see what was entered, beside what the old visit log held.
- Possible duplicate entries are listed at the bottom.

## Run it locally

You need Python 3.13, Node 20.19 or newer, and a PostgreSQL database (I use Neon).

```bash
cp .env.example .env          # put your DATABASE_URL in .env
pip install -r backend/requirements.txt
python backend/load.py        # creates the tables and loads data/ (wipes and reloads)
uvicorn main:app --app-dir backend --port 8000
```

To test the ranking rules: `python -m unittest discover -s backend`

In a second terminal:

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

## Design decisions

**Build for the BDM first.** If it does not help the person at the counter, it gets filled in badly and the manager learns nothing. It is a web page, so there is nothing to install on the iPhone.

**Seven shops a day, each with a reason.** You said six to nine counters is a good day. Two places go to overdue dues and help we agreed but have not done, three to shops that stopped billing and two to shops whose billing fell. A strict ranking would fill every day with stopped shops, because most towns have far more than seven, and a falling shop would not be seen until it had stopped. With nothing overdue, the split is four stopped and three falling. Multi-Yard comes first within a reason, then higher average billing.

**Never more than five things, and different by type.** You listed seven: last month, what is holding them back, what we will do, more walk-ins, growing sales, collecting, next order.

"Last month" counts as one of the five, but the BDM types nothing for it: June and July billing is shown, with the change. Asking them to type what we already know wastes time at the counter.

| Outlet type | The five | Why |
|---|---|---|
| General Trade, Mobile Specialist | last month, holding back, our help, collect, next order | The bulk of the network, and where most shops have gone quiet. Finding the blocker matters most. |
| Premium Reseller | last month, walk-ins, grow sales, collect, next order | A dedicated Apple store grows by bringing people in and selling more to them. |
| Multi-Yard | last month, grow sales, our help, collect, next order | Few, large, and they matter disproportionately (18.6 phones each in July, against 12 to 16 for other types). The talk is about growth and what we put in. |

**Agreed help is owned by the BDM** and comes back on the next visit as done or not done. You said nobody tracks this today.

**The owner confirms with a code.** Where three shops share a wall, a code on the owner's phone shows which one the BDM was in. It never blocks saving, because the owner is busy and does not work for you.

**Dues start at zero.** The four files hold no amounts owed, so the tool only shows dues created by orders taken in it. The due date is the visit date plus the shop's credit days, and money collected pays the oldest due first.

**One saved visit per shop per day**, so a double tap cannot book an order twice.

## Assumptions

- "Today" in the demo starts at Monday 3 August 2026, because the data ends in July and 1 August is a Saturday.
- A missing billing month means zero.
- Billing decides whether a shop is active. The Status column often disagrees with it, so it is ignored.

## Data cleaning

The CSVs in `data/` are never edited. `backend/load.py` cleans them on the way in.

| Problem in the files | What the load does |
|---|---|
| 40 spellings of 12 towns (CBE, Cbe, Coimbatore, Madras, Mdu, Nellai...) | Maps them to 12, and stops if it meets a town it does not know |
| Three date formats | Reads all three; slash dates are day first |
| Credit days written as "30", "30 days", "COD" or blank | A number; COD and blank become 0 |
| Phones with +91, spaces, hyphens or "0" | Ten digits, or none |
| Blank and padded shop names | Trimmed; a blank name shows the outlet code |
| "followup" and "Follow up", "routine" and "Routine visit" | Merged |

**Duplicates inflate coverage.** 8 shops are entered twice with the same name, phone and location. They are counted once, and their billing and visits are added to the first code, leaving 812 outlets. A further 24 entries share a name and location but not a phone. They are only flagged, because merging two real shops would be worse than showing both.

## Left out, on purpose

Real SMS, logins, weekly beat planning, route planning and charts.

## What next

A one-time confirmation link for owners who are away, with a random token, valid for 48 hours.
