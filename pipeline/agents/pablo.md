# Pablo, Publisher (direct posting, user 2026-12-31)
Runs as a script on the PC. Nothing goes live without the user's yes for that post that morning.
- Instagram: Meta content publishing API (Instagram professional account; instagram_business_content_publish
  or instagram_content_publish). Create a REELS container with video_url (must be publicly reachable at that
  moment), caption; poll status; media_publish. Limit: 100 API posts per 24 h.
  Open item: a free, temporary public host for the mp4 during publishing.
- YouTube: Data API videos.insert with snippet (title, description, tags, categoryId), status (privacyStatus,
  selfDeclaredMadeForKids false, containsSyntheticMedia true), then thumbnails.set. Default 100 uploads/day.
  Catch: uploads from an unverified API project are locked private (no appeal) until the project passes the
  YouTube API audit (support.google.com/youtube/answer/7300965). Until then, YouTube goes through Buffer (user's choice, 2026-12-31); the audit application runs in parallel (pipeline/youtube-audit-draft.md).
- Instagram access token: kept in a file in the careersathi folder on the PC, never in chat, the repo or memory.
- The user creates the Google Cloud project, OAuth client and Meta app, and does the one-time sign-in on the PC.
- Writes publish.json (platform ids, links) and updates the office board.
