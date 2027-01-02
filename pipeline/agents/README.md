# CareerSaathi multi-agent video pipeline

Plan: the "CareerSaathi video pipeline plan" doc. Live view: the "CareerSaathi agent office" page.
Status: design only (2026-12-31). Nothing here runs on a schedule, posts, or replaces the daily routine.

## Agents

| id | name | role | runs on | writes |
| --- | --- | --- | --- | --- |
| pia | Pia | Producer | cloud | `batch.json`, morning summary |
| sam | Sam | Researcher (AI and tech jobs and careers, new topics only) | cloud | `brief.json` |
| wren | Wren | Writer | cloud | `script.json` |
| faraz | Faraz | Fact-checker | cloud | `factcheck.json` |
| ada | Ada | Art director | cloud | `storyboard.json` |
| ani | Ani | Animator | PC (ComfyUI) | `shots/*.mp4` |
| vik | Vik | Voice | PC | `voice.wav`, `words.json` |
| edi | Edi | Editor | PC | `final.mp4`, `cover.png` |
| quinn | Quinn | QA | PC checks, cloud review | `qa.json` |
| pablo | Pablo | Publisher | cloud | `publish.json` (Buffer draft ids; schedules only after the user's yes) |

## Job folder contract

One folder per video: `jobs/<YYYY-MM-DD>/<slug>/`. Each agent reads the files before it and writes
its own, then updates `status.json`:

```json
{"stage": 4, "stage_name": "Animate", "owner": "ani", "state": "working", "updated_at": "2026-12-31T22:10:00-06:00", "retries": 0, "note": ""}
```

Stages, in order: 0 Brief, 1 Script, 2 Facts, 3 Storyboard, 4 Animate, 5 Voice, 6 Edit, 7 QA, 8 Buffer draft, 9 Your yes.
A failed fact check or QA sets `state` to `stuck` and the job never reaches Buffer.
Large renders (mp4) are not committed to main; how they travel PC -> cloud is decided in phase 3.

## Office board records

The office page reads three collections from its own store. Cloud agents write them with db_write;
the PC worker's path is tested in phase 2.

- `agents/<id>`: `{state: working|done|waiting|stuck|off, doing, job, file, progress (0-100), gpu, updatedAt}`
- `jobs/<id>`: `{title, note, stage (0-9), stuck, order, updatedAt}`
- `events/<id>`: `{at (ISO time), agent, text}`, newest 30 shown

## Hard limits

Buffer drafts only; scheduling and posting wait for the user's yes. Free and local tools only, no paid
Krea credits, no going past a free tool's limits. No installs or PC settings without the user's yes.

## Quality loop

Each check that fails goes back to the agent whose part caused it, with a fix list; two rounds at most,
then the part is parked and Pia swaps in the next topic. The bar is a library of 20-30 niche videos
over 5M views (first frame, hook, cuts per 10 s, captions, payoff timing, loop). Scripts must score 8/10
against the 3 closest library videos. Quinn's final look is a fresh session that did not make the video.
`status.json` keeps `rounds` and the last send-back reason.

## Usage rules (user, 2026-12-31)
- The cloud agents (Pia, Sam, Wren, Faraz, Ada, Pablo) run in one scheduled session per night, not one each.
- Send-backs stop after 2 rounds; the part is parked.
- Sam reuses state/viral-library.md nightly and refreshes it only on the Monday research run.
- PC stages are plain scripts; a Claude session on the PC only steps in on a failure.

## Decided
- 2026-12-31: 3 new Reels a day on Instagram (user: "Start at 3"). YouTube is long-form only, no Shorts (user: "Actually for yt let's do long form only"); long-form cadence proposed at 2 a week, waiting for the user.
- 2026-12-31: all posting through Buffer, both platforms.
- 2026-12-31: anime look, story-first, global by default.
- 2026-12-31: PC can stay on 10 PM-6 AM (user: "Yes, it can"). Scheduled task and sleep settings still need the user's yes in phase 5.
- 2026-12-31: posting slots, Dallas time: Instagram 8:30 AM, 12:30 PM, 7:00 PM (user: "sure"); YouTube long-form at 7:00 PM on its days, at least 24 h after the last YouTube post; Sam reviews after week 1. Pablo drafts into these slots; scheduling waits for the morning yes.

## Office board (user 2026-12-31: "make sure it updates often without my approval")
Writing to the CareerSaathi agent office page needs no approval. Every agent writes its desk (agents/<id>: state, doing, job, progress, updatedAt from `date -u`) whenever its state changes and at least every 5 minutes while working, and adds one event (events/<id>, with "at" as an ISO UTC time) for each finished step, send-back or park. Jobs move on the board (jobs/<id>: stage, note, updatedAt) at every stage change. Never write guessed or future times.
- 2027-01-02: writing routine moved to 5:47 PM CT (user: "Move to 5:47 PM"); PC task to 6:15 PM, Reels done by about 8:30 PM, nothing after 11:30 PM.
