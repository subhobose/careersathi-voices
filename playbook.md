# CareerSaathi Shorts playbook (v1, 2026-12-02)

One rule above all: **every Short teaches one thing the viewer can do in the next 10 minutes, and shows the result.** No news recaps. A news story is only allowed if it ends in a step the viewer takes ("your API calls break on Dec 11: run this search in your repo").

## What our own numbers say (Buffer, read 2026-12-03 ~8:45 AM IST)
| Reel / Short | Format | IG views | IG avg watch | YT views |
|---|---|---|---|---|
| 5 AI interview prompts (Dec 1) | tips, 35 s | 170 | 3.6 s (3 saves, 2 likes) | 93 |
| GPT-5 API shutdown (Dec 2) | news + action | 75 | 1.9 s | 101 |
| OpenAI vs ANI (Dec 2) | news | 49 | 3.0 s | 72 |
| Anthropic delays Claude (Dec 2) | news | 36 | 3.6 s | (moved to draft) |
| Resume bullet prompt (Dec 2) | tips v1, 22 s | 14 | 1.9 s | 20 |
| Phone-listening drama (Dec 2, IG only) | drama | 0 so far | snapshot too early | - |

Instagram metrics refresh about once a day; YouTube gives views only.
- **Everything loses people in the first 2-4 seconds**, tips and news alike. No format has won yet; the samples are tiny (14-170 views). The hook is the bottleneck, not the topic.
- The only Reel with saves and likes is the 5-prompts tips Reel: a list people want to keep.
- Next test: the first-second hook rules below, for a week, then compare average watch time per format.

## What top creators do (research summary)
- **Hook lands in 1-2.5 s**, stacked three ways: a 3-7 word text hook on screen from frame 0, a 5-10 word spoken hook, and a visual that shows the problem or the payoff (vidIQ, Opus).
- **First frame = thumbnail.** High contrast, readable muted. About half of Reels are watched with sound off, so the frame must work silent (Buffer, citing Instagram's Adam Mosseri).
- **Corrective and specific beats generic.** Jeff Su's best recent Shorts name one tool and one takeaway: "When to use ChatGPT, Gemini, and Claude" (236K), "Claude Cowork: The #1 Thing To Know" (157K) (vidIQ stats, Dec 1). His long-form titles use "95% of people still prompt ChatGPT wrong" style correction.
- **Faceless AI reels that win on Instagram** show the actual screen: prompt, terminal or editor filling most of the frame, one bold overlay word (dev.to study of 40 AI reels).
- **Instagram ranks on watch time, likes and sends** (Mosseri via Buffer). Sends weigh most for non-followers, so make tips people forward to a friend. Hashtags don't drive reach; keep 3-5.
- **YouTube Shorts targets**: viewed vs swiped away 70%+ is working, 80%+ strong; average % viewed 80-90%+ for Shorts under 35 s (1of10 creator benchmarks). Loops and rewatches are a strong positive signal.
- **Length**: shortest that delivers the tip. Aim **20-30 s**. Under 35 s makes 90%+ viewed reachable.
- **No tacked-on "like and subscribe"**. Close on the takeaway in 1-2 s (Social Media Examiner).
- India: quick educational tips and listicles do well; Hinglish hooks are worth a test (FluxNote, vendor guide, unsourced).

## Hook formulas (pick one per Short)
| Formula | CareerSaathi example |
|---|---|
| Stop doing X | "Stop writing your resume like this." (show the bad line) |
| You're using it wrong | "You're using ChatGPT for interview prep wrong." |
| One prompt that does X | "This one prompt turns any JD into a 7-day plan." |
| Before / after | "This bullet got skipped. This one gets calls." (show both) |
| Time or effort promise | "Learn any SQL join in 60 seconds with this prompt." |
| Secret feature | "Gemini has a free mock interviewer. Here's how to open it." |
| Mistake + cost | "This LinkedIn headline hides you from recruiters." |

Hook rules:
- On-screen text 3-7 words, spoken line 5-10 words. They can differ; the text should add to the voice.
- The text is fully visible at frame 0. No fade-in, no logo, no "hey guys", no greeting.
- Show the problem or the payoff on screen in the first frame (the bad bullet, the broken output, the end result).
- Never promise what the video doesn't deliver; the payoff must arrive inside the Short.

## First-second hook (v2, from 2026-12-03)
Our Reels average under 4 s watched, so the first second decides everything. The hook frame must be readable in one glance:
- **One line, 3-6 words, nothing else above it.** No kicker line (`top`); it splits attention.
- **One visual, readable in a glance**: the bad output, the result, or the claim, 12 words max. Not a paragraph.
- **Voice starts on frame 0 with the stakes or the payoff, 9 words max**: "Your resume gets skipped for one line." / "This prompt writes your cover letter." Never a setup sentence.
- **Promise the payoff and its speed** in the second line: "Fix it in 20 seconds." / "Here's the proof."
- **Motion in the first 0.3 s** (the renderer's crash zoom and word slam do this) and a new visual by 2.5 s.
- The renderer prints `HOOK WARNING` lines when a spec breaks these; fix them before posting.

## One idea per screen (user rule, 2026-12-03)
The user's feedback: too much information in one frame. Every Reel follows this:
- **One idea per screen.** If a screen needs two ideas, make it two slides.
- **Reveal points one by one, as the voice reaches them.** Never show a whole list at once. The renderer does this: list items appear with their spoken line, the second fact-vs-rumour box with the second line, a card's note with the last line, and the hook card about 0.9 s after the hook text.
- **20 words or fewer on screen** per slide (captions not counted), **3 points max**, **6 words per point**, **14 words per card**. A chat prompt meant to be copied may run to 30 words, with the title and reply kept to 14.
- The renderer prints `TEXT WARNING` lines when a spec breaks these; rewrite and render again until there are none.

## Hook motion and overlays (user ask, 2026-12-04)
The user asked for a hook that makes people stay, built from background overlays and keyframes. The renderer now does all of this on every hook slide; the spec only picks the key word and the extra effects:
- **Crash zoom:** the background (with a faint tech grid so the motion shows) starts zoomed in about 1.4x and snaps back in 0.75 s, then keeps a slow push.
- **Word slam:** hook words land one by one, 0.05 s apart, from 1.5x with a small overshoot. The whole hook is readable by about 0.4 s.
- **Marker on the key word:** star the one word or phrase that makes people stay (`"Is your phone *listening*?"`). A yellow marker sweeps behind it right after it lands, with a short shake.
- **Always on:** a soft flash on frame 0, a light sweep across the frame (0.1-0.7 s), a warm spotlight behind the hook text, a dark vignette on every slide.
- **Optional `fx` list on the hook:** `"rec"` (camera REC dot, running timecode and viewfinder corners: drama and "is it true?" Shorts), `"glitch"` (RGB split on frame 0 and when the card lands: drama), `"scan"` (a light bar running down the frame: tips).
- **Hook card punch:** the example card zooms in from 1.2x with a pop sound at `card_at`.
- **Every other slide** opens with a quick punch-in and a whoosh, so there is a beat of motion on each change.
- **Sound:** a low hit on frame 0, a pop on the hook card, a whoosh into each slide, mixed under the voice.

## Two fonts (user rule, 2026-12-04)
Exactly two fonts in every Reel:
- **Bold (Inter Display Black):** the hook, slide titles, captions, and highlighted words.
- **Regular (Inter Regular):** everything else: card text, list points, labels, notes, the chat prompt.
- **Highlight with stars:** wrap the words that matter in `*stars*` in any on-screen text. Starred words turn bold and yellow. Use 1 to 3 per screen; more and nothing stands out.
- The renderer prints `STYLE WARNING` when the hook has no starred word, a screen has more than 3 highlighted words, or a `*` is unpaired.

## Script structure (20-30 s)
1. **Hook** (1.5-2.5 s): the formula line + problem or payoff visual.
2. **Step 1** (4-6 s): the exact thing to copy: prompt, setting, shortcut. Show it on a chat/screen mock so they can pause and copy.
3. **Step 2** (3-5 s): what happens next / the one detail people miss.
4. **Payoff** (3-5 s): the result on screen (after-state, green check).
5. **Do it now** (2-4 s, optional): 2-3 item checklist, including any honesty caveat ("use real numbers").
6. **Close** (1-2 s): "Save this" + a reason to come back. No subscribe ask.

Max 3 steps. If it needs more, split into two Shorts.

## Pacing and visuals
- Voice slightly faster than normal (Kokoro speed ~1.05-1.08, length_scale 0.92-0.95). 0.15-0.2 s between sentences, no dead air.
- A visual change at least every 2-3 s (new slide, typed text, a card sliding in, a strike-through).
- Burned-in captions on every spoken line, current word highlighted. Captions sit at y ~1330-1500 px.
- Safe area: keep text inside x 80-1000 and y 120-1500 px of 1080x1920 (bottom and right are covered by app UI).
- Show copyable text big and still for at least 2 s after it finishes typing.
- Brand: dark gradient, yellow accent (#FFC43D) for the hook and highlights, red for "bad", green for "good".

## Titles, captions, hashtags
- YouTube title: the hook, under 60 characters, with the tool or job term people search ("ChatGPT", "resume", "interview").
- YouTube description: 1-2 lines saying exactly what they'll learn + the prompt in text so they can copy it + 3-6 hashtags (#shorts plus topic tags).
- Instagram caption: first line = hook, then the prompt as copyable text, then a question that invites a comment ("Which bullet are you fixing first?"), then "Save this and send it to a friend job hunting", 3-5 hashtags.
- Later test: a "Comment PROMPT and I'll DM it" CTA on Instagram. It drives comments, but needs an auto-DM tool (e.g. ManyChat), so it's a user decision.

## Topic bank (replicable, career-relevant)
- Resume bullet fixer prompt (made 2026-12-02)
- LinkedIn headline rewrite that recruiters search for
- Turn a job description into the 10 questions they'll ask
- Mock interview with ChatGPT or Gemini voice mode, step by step
- "Hints only" prompt for DSA practice (no full solution)
- Referral ask message to a senior on LinkedIn
- Paste an error, get the 3 likeliest causes ranked
- NotebookLM: turn lecture notes into a quiz and audio summary
- Make SQL practice tables and questions with one prompt
- Write a project README from your repo in 2 minutes
- Salary negotiation reply when HR asks for your expected CTC
- 3 VS Code shortcuts that save an hour a week

## Drama and "is it true?" Shorts (added 2026-12-02)
A second format next to tips: an AI story people already argue about, settled with sources, ending in something the viewer can do. It works because it opens a question everyone has an opinion on ("is my phone listening?") and closes it with a twist.

Rules (non-negotiable):
- Every claim traces to a primary or reputable source read the same day (regulator press release, court filing, major outlet). Put the source and date on screen ("FTC, May 2026").
- Show **what we know vs what's rumoured** on its own slide (`versus` kind). Never present an unproven theory as fact.
- Allegations stay allegations: "Apple says", "OpenAI denies". No accusations about a named person or company beyond what the source states.
- No "they don't want you to know", no fake urgency, no AI-faked screenshots or voices of real people.
- End with a step the viewer can take (check a setting, a habit) or a clear takeaway. That keeps it in our niche.
- YouTube ad-friendliness: debunking misinformation for education can keep full ads; content whose only purpose is to shock gets none; misleading titles and thumbnails count (YouTube advertiser-friendly guidelines, read 2026-12-02 via summary).

Structure (25-30 s):
1. **Hook (2-3 s)**: the belief or the claim, on screen at frame 0. "They said their AI could hear you." Show the claim as a red card.
2. **The setup (4-5 s)**: who, when, what was claimed. Name and year on screen.
3. **The twist (4-5 s)**: "Then the FTC checked." Close the first question and open the next in one line (re-hook).
4. **Fact vs rumour (4-5 s)**: green box = confirmed with source, amber box = not proven.
5. **Do this now (4-5 s)**: one practical step.
6. **Close (2 s)**: "Send this to the friend who..." (sends are Instagram's strongest signal). End right after the payoff; one extra second costs retention (Jenny Hoyos).

Hook lines that fit:
- "They said X. The FTC says it never happened."
- "Everyone's arguing about X. Here's what's actually proven."
- "This sounds like a conspiracy theory. Part of it is true."
- "Is X true? Yes, no, and it's weirder than that."

Storytelling notes (Jenny Hoyos via creatorscience.com; overseeros.com; clutch.co): set an expectation then twist it; every beat changes the situation ("but... therefore..."); open in the middle of the story, no warm-up; aim for 90%+ retention on a Short and design for the rewatch.

Story bank (checked 2026-12-02):
- Phone listening for ads: CMG's "Active Listening" pitch (404 Media, Dec 2023); FTC says it never used voice data and was resold data-broker email lists; CMG $880K, MindSift and 1010 Digital Works $25K each; orders final Aug 27, 2026 (ftc.gov). Made 2026-12-02.
- "Dead internet theory": Thales/Imperva 2026 Bad Bot Report says automated traffic was 53% of web traffic in 2025, bad bots 40%. It measures traffic, not posts or accounts, so say "more than half of web traffic is bots", not "most people online are bots".
- Apple vs OpenAI trade secrets: Apple sued July 10, 2026 (allegations about recruiting and a kept laptop); OpenAI denies and says Apple hasn't shown anything was stolen (Aug 31 filing); judge allowed expedited discovery (Oct). Still pending; keep every line as "Apple says" / "OpenAI says".

## Pre-publish checklist
- [ ] Hook readable by 0.4 s, muted.
- [ ] No HOOK WARNING, TEXT WARNING or STYLE WARNING lines from the renderer.
- [ ] The hook's key word is starred, and the hook has a fitting `fx` (rec/glitch for drama, scan for tips).
- [ ] Payoff on screen before 70% of the runtime.
- [ ] Every claim and tool feature checked today; no invented stats.
- [ ] Example numbers labelled as examples.
- [ ] 20-30 s, CTA under 2 s.
- [ ] Caption has the copyable prompt.

## How to make one
`python3 -I pipeline/tips/make_tips.py spec.json out.mp4 workdir` (Kokoro model in /tmp/kokoro/; see `pipeline/tips/example-resume-bullets.json` for the spec format and slide kinds: hook, chat, card, versus, steps, cta; drama example: `pipeline/tips/example-phone-listening.json`).

Sources: vidiq.com (Shorts hooks, Shorts algorithm, Jeff Su channel stats), opus.pro (hook formulas), socialmediaexaminer.com (hooks and curiosity loops), overseeros.com (Shorts hooks study), 1of10.com (Shorts analytics benchmarks), bytecap.io (retention benchmarks), buffer.com (Instagram algorithm), dev.to (40 viral AI reels), fluxnote.io (India Shorts strategy). All read 2026-12-02. Creator-reported benchmarks, not YouTube or Instagram figures.
