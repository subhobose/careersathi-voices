# Evening PC run (Bose-PC, starts 6:15 PM America/Chicago, Reels done by about 8:30 PM, 11:30 PM at the latest)
User 2027-01-01: "Forget 10 pm night run. We complete all rendering before I sleep each day, that's around 9.30" / "Or 11.30". No overnight rendering.
0. If no instagram-reel job is at stage 4 yet, check again every 5 minutes until 7:00 PM, then stop and report.
1. git pull the branch claude/project-thread-sr0c59.
2. For each job folder under jobs/ (any date) whose brief.json has format "instagram-reel" and whose status.json is at stage 4 (skip youtube-longform jobs, and skip any job whose status.json has claimed_by set; the daytime PC session renders those): Ani renders keyframes and Wan 2.2 clips, Vik voices (VoxCPM2 with the Qwen3 aligner), Edi cuts 9:16 with word captions at -14 LUFS plus cover.png, Quinn runs the automatic checks and writes qa.json. A bad shot goes back once, then the job is parked.
3. Push final.mp4, cover.png and qa.json for each passed job, set status to stage 7, by 9:30 PM (11:30 PM at the latest). Anything not done by 11:30 PM is parked and reported, never left running overnight. Other GPU jobs (such as the AI model page clips) run only after the Reels are pushed and only if they finish by 11:30 PM.
4. Update agents ani, vik, edi and quinn on the office board as you go.
Nothing is posted or scheduled from the PC. Started by the Windows task "CareerSaathi Night Run", moved from 10:00 PM to 7:15 PM (Jan 1) and then to 6:15 PM daily (Jan 2, writing moved to 5:47 PM); it only starts the run and changes no sleep or power setting.

## Office board (user 2026-12-31: "make sure it updates often without my approval")
Writing to the CareerSaathi agent office page needs no approval. Every agent writes its desk (agents/<id>: state, doing, job, progress, updatedAt from `date -u`) whenever its state changes and at least every 5 minutes while working, and adds one event (events/<id>, with "at" as an ISO UTC time) for each finished step, send-back or park. Jobs move on the board (jobs/<id>: stage, note, updatedAt) at every stage change. Never write guessed or future times.
