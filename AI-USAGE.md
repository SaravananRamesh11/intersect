# AI usage

## Tools and what they did

| Tool | Used for |
|---|---|
| Claude (web) | Planning: turning the brief and the founder's answers into a milestone plan |
| Claude Code (VS Code) | Reviewing the plan against the data, writing the code, tests and documents, and deploying to Render and Vercel |
| `find-skills` (Claude Code skill) | Searching for React and FastAPI skills; none were added to the build |

I set the rules (list mix, checklists, what to leave out), reviewed each milestone and tested it before moving on.

## Where the AI was wrong

**It asked the BDM to type something we already knew.** Claude built "Last month" as an empty text box on the visit screen, although June and July billing was already in the database. I caught it by opening the screen: a BDM on the road should not type what the system can show. It is now a read-only summary that still counts as one of the five items.

**It said the fix was done when my screen still showed the box.** Claude checked its own test build, but my local backend was still running the old checklist. I sent a screenshot, and it then made the screen ignore the old setting.

## Two more, from planning

- Claude suggested showing what each shop owes, but the four files have no amounts owed. Dues now start at zero.
- Claude suggested 1 August 2026 as "today" without noticing it is a Saturday. The demo starts on Monday 3 August.
