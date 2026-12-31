# YouTube API audit: draft answers (for the user to submit)

Form: YouTube API Services - Audit and Quota Extension Form, https://support.google.com/youtube/contact/yt_api_form
Why: uploads from an unverified API project are locked as private (https://support.google.com/youtube/answer/7300965).
Fill the [brackets] yourself; nothing here is sent by Claude.

- Google Cloud project number and ID: [from the Google Cloud console]
- Contact name and email: [yours]
- YouTube channel: CareerSathi, [channel URL]
- What the project does: A private publishing script that uploads short videos made by the channel owner to
  the owner's own YouTube channel. It is not offered to other users, and it signs in only to the owner's account.
- API methods used: videos.insert (upload, with title, description, tags, category and privacy status),
  thumbnails.set (custom cover). Optionally videos.list for the owner's own upload status.
- OAuth scope: https://www.googleapis.com/auth/youtube.upload (add youtube.readonly only if status checks are kept).
- Volume: about 3 uploads a day, at most 100 a day (within the default quota).
- Data handling: stores only the video ids and links it creates, in the owner's own files. No other users' data,
  no analytics resale, no sharing with third parties.
- AI disclosure: videos are animated with AI tools; the script sets the altered or synthetic content setting and
  the description says the visuals are AI-made.
- Demo: a short screen recording of one upload run, from the script starting to the video appearing in YouTube Studio.
  [record once the script works]
- Privacy policy URL: [the form may ask for one; a short page stating the above is enough]
- Terms: the project follows the YouTube API Services Terms of Service and Developer Policies.
