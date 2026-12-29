# BDM field tool

A phone-first web tool for the twelve BDMs: who to visit today, what to talk about, what was agreed, and proof that the visit happened. A read-only manager view shows what is being neglected.

**Live:** https://intersect-bdm-sable.vercel.app

No login. Pick a BDM's name. The first load can take about a minute, because the free server sleeps when idle.

## Try it in five minutes

1. Choose a BDM. You see seven shops, each with the reason it is there.
2. Tap a shop. Fill in the checklist, agree some help (due tomorrow) and enter an order with part payment.
3. Press **Send code to owner**. A popup stands in for the owner's phone. Enter the code. The visit is saved as **Confirmed**.
4. Visit another shop and use **No code: save as Unconfirmed**.
5. Press **Next day** twice (bottom of the list). The first shop returns with its help and any unpaid amount overdue.
6. Switch to **Manager**, tap the BDM, then tap a shop to see what was entered.

## What it does

**Today's list.** Seven shops. A visited shop drops off and the next takes its place; unvisited shops carry over. "All my shops" shows the whole territory.

**Visit.** A checklist by outlet type, agreed help, money collected and the next order. Every field is checked before a code can be sent. The code lasts 10 minutes, allows 3 tries and is cancelled if any detail changes. What you type is kept on the phone until saved.

**Follow-up.** Help agreed earlier shows at the top of the next visit: done, or not done with a reason and a new date.

**Manager.** Per BDM: visits against shops listed this week, quiet shops not visited, help not done, and a "Needs attention" list. Per shop: June to July, visit status, help, dues, and what was entered beside the old visit log.

## Design decisions

**Build for the BDM first.** If it does not help the person at the counter, it gets filled in badly and the manager learns nothing. It is a web page, so there is nothing to install on an iPhone.

**Seven shops a day.** You said six to nine counters is a good day. The slots are:

| Situation | Slots |
|---|---|
| Overdue payment or help not done | up to 2 |
| Stopped billing (billed before, nothing in July) | 3 (4 if nothing above) |
| Billing fell from June to July | 2 (3 if nothing above) |

If one group runs short the other fills it, then the longest unvisited. A strict ranking would fill every day with stopped shops, because most towns have far more than seven, and a falling shop would not be seen until it had stopped. Within a reason, Multi-Yard comes first, then higher average billing.

**Never more than five things, different by type.** You listed seven: last month, what is holding them back, what we will do, more walk-ins, growing sales, collecting, next order.

| Outlet type | The five | Why |
|---|---|---|
| General Trade, Mobile Specialist | last month, holding back, our help, collect, next order | The bulk of the network, where most shops have gone quiet. Finding the blocker matters most. |
| Premium Reseller | last month, walk-ins, grow sales (with agreed help), collect, next order | A dedicated Apple store grows by bringing people in and selling more to them. |
| Multi-Yard | last month, grow sales, our help, collect, next order | Few, large, and they matter disproportionately (18.6 phones per billing shop in July, against 12 to 16 for other types). |

"Last month" is filled in from billing. The BDM reads it and types nothing.

**Agreed help is owned by the BDM** and comes back at the next visit. You said nobody tracks this today.

**The owner confirms with a code.** Where three shops share a wall, a code on the owner's phone shows which one the BDM was in. Saving is never blocked, because the owner is busy and does not work for you. Unconfirmed visits are marked as such for the manager.

**Dues start at zero.** The files hold no amounts owed, so only dues from orders taken in this tool are shown. Pay-by is the visit date plus credit days, and collections pay the oldest due first.

## Assumptions

- The demo starts on Monday 3 August 2026, because the data ends in July and 1 August is a Saturday. It moves one day per real day, and **Next day** skips ahead for everyone. A real version would follow the calendar.
- A missing billing month means zero.
- Billing decides whether a shop is active. The Status column often disagrees, so it is ignored.
- A BDM covers the shops in their town.
- One saved visit per shop per day.
- A visited shop returns the following Monday, or sooner if money or help is overdue.

## Data cleaning

The CSVs in `data/` are never edited. `backend/load.py` cleans them on the way in.

| Problem in the files | What the load does |
|---|---|
| 40 spellings of 12 towns (CBE, Cbe, Coimbatore, Madras, Mdu, Nellai...) | Maps them to 12, and stops on a town it does not know |
| Three date formats | Reads all three; slash dates are day first |
| Credit days as "30", "30 days", "COD" or blank | A number; COD and blank become 0 |
| Phones with +91, spaces, hyphens or "0" | Ten digits, or none |
| Blank and padded shop names | Trimmed; a blank name shows the outlet code |
| "followup" / "Follow up", "routine" / "Routine visit" | Merged |

**Duplicates inflate coverage.** 8 shops are entered twice with the same name, phone and location. They are counted once, with billing and visits added to the first code, leaving 812 outlets. 24 other entries look alike (same name and location) and are only listed for the manager, because merging two real shops would be worse.

## Left out, on purpose

- **Real SMS and logins.** Both need accounts and setup that would not change what you can judge here. Because it is a demo, the code is sent back to the BDM's screen for the popup; a real build would send it only to the owner.
- A confirmation link for owners who are away.
- Weekly beat planning and route planning.
- Checking orders against later billing.
- Charts.

## What next

1. Real SMS and BDM logins.
2. A one-time confirmation link with a random token, valid 48 hours, for absent owners.
3. Compare orders taken in the tool with what is billed.
4. Plan the week's beat by area, using the coordinates.

## Run it locally

You need Python 3.13, Node 20.19 or newer, and an empty PostgreSQL database (I use Neon).

```bash
cp .env.example .env          # put your DATABASE_URL in .env
pip install -r backend/requirements.txt
python backend/load.py        # creates the tables and loads data/ (wipes and reloads)
uvicorn main:app --app-dir backend --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

Tests: `python -m unittest discover -s backend`

Built with React (Vite) on Vercel, FastAPI on Render and PostgreSQL on Neon. See [AI-USAGE.md](AI-USAGE.md) for how AI was used.


## Where the AI was wrong
It asked the BDM to type something we already knew. Claude built "Last month" as an empty text box on the visit screen, although June and July billing was already in the database. I caught it by opening the screen: a BDM on the road should not type what the system can show. It is now a read-only summary that still counts as one of the five items.

It said the fix was done when my screen still showed the box. Claude checked its own test build, but my local backend was still running the old checklist. I sent a screenshot, and it then made the screen ignore the old setting.

## Two more, from planning
Claude suggested showing what each shop owes, but the four files have no amounts owed. Dues now start at zero.
Claude suggested 1 August 2026 as "today" without noticing it is a Saturday. The demo starts on Monday 3 August.
