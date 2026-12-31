# Morning cloud run: review and Buffer drafts (for a scheduled task, daily 6:30 AM America/Chicago)
1. git pull. For each job at stage 7: a fresh-eyes Quinn review of the frames against 3 library videos; a no is parked with what to change.
2. Pablo: upload each passed final.mp4 (raw.githubusercontent.com URL of the branch) and cover to Buffer org 6b0f5d24a60bac4d08dcf41a, and create a DRAFT on the Instagram channel 6b0f66f18541f09ecb13bc28 only, with title, caption, hashtags and cover, for the slots 8:30 AM, 12:30 PM and 7:00 PM America/Chicago. No YouTube posts. Do not schedule anything.
3. Write publish.json, set status to stage 9 (Your yes), update the office board.
4. Post one short summary: the 3 drafts with their hooks, anything parked, and the question whether to schedule them. Scheduling happens only after the user's yes that morning.

## Office board (user 2026-12-31: "make sure it updates often without my approval")
Writing to the CareerSaathi agent office page needs no approval. Every agent writes its desk (agents/<id>: state, doing, job, progress, updatedAt from `date -u`) whenever its state changes and at least every 5 minutes while working, and adds one event (events/<id>, with "at" as an ISO UTC time) for each finished step, send-back or park. Jobs move on the board (jobs/<id>: stage, note, updatedAt) at every stage change. Never write guessed or future times.
