# Nightly PC run (Bose-PC, 10:00 PM to 6:00 AM America/Chicago)
1. git pull the branch claude/project-thread-sr0c59.
2. For each job folder under jobs/ (any date) whose brief.json has format "instagram-reel" and whose status.json is at stage 4 (skip youtube-longform jobs, and skip any job whose status.json has claimed_by set; the daytime PC session renders those): Ani renders keyframes and Wan 2.2 clips, Vik voices (VoxCPM2 with the Qwen3 aligner), Edi cuts 9:16 with word captions at -14 LUFS plus cover.png, Quinn runs the automatic checks and writes qa.json. A bad shot goes back once, then the job is parked.
3. Push final.mp4, cover.png and qa.json for each passed job, set status to stage 7, by 6:00 AM.
4. Update agents ani, vik, edi and quinn on the office board as you go.
Nothing is posted or scheduled from the PC. Starting this run automatically each night needs a Windows scheduled task, which waits for the user's yes.

## Office board (user 2026-12-31: "make sure it updates often without my approval")
Writing to the CareerSaathi agent office page needs no approval. Every agent writes its desk (agents/<id>: state, doing, job, progress, updatedAt from `date -u`) whenever its state changes and at least every 5 minutes while working, and adds one event (events/<id>, with "at" as an ISO UTC time) for each finished step, send-back or park. Jobs move on the board (jobs/<id>: stage, note, updatedAt) at every stage change. Never write guessed or future times.
