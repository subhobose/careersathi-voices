# Nightly PC run (Bose-PC, 10:00 PM to 6:00 AM America/Chicago)
1. git pull the branch claude/project-thread-sr0c59.
2. For each jobs/<today>/*/status.json at stage 4: Ani renders keyframes and Wan 2.2 clips, Vik voices (VoxCPM2 with the Qwen3 aligner), Edi cuts 9:16 with word captions at -14 LUFS plus cover.png, Quinn runs the automatic checks and writes qa.json. A bad shot goes back once, then the job is parked.
3. Push final.mp4, cover.png and qa.json for each passed job, set status to stage 7, by 6:00 AM.
4. Update agents ani, vik, edi and quinn on the office board as you go.
Nothing is posted or scheduled from the PC. Starting this run automatically each night needs a Windows scheduled task, which waits for the user's yes.
