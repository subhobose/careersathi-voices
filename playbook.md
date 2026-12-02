# CareerSaathi Shorts playbook (v1, 2026-12-02)

One rule above all: **every Short teaches one thing the viewer can do in the next 10 minutes, and shows the result.** No news recaps. A news story is only allowed if it ends in a step the viewer takes ("your API calls break on Dec 11: run this search in your repo").

## What our own numbers say
- First Short (5 AI interview prompts, 35 s): Instagram Reel averaged **1.8 s watched** in Buffer's early snapshot. People left during the opening. YouTube: 74 views at 7 h.
- The three news Shorts (Dec 2) show no Buffer metrics yet. The user reports tips beat news.
- Conclusion: the first 2 seconds are the whole game, and the topic has to be something people want to *use*, not *know*.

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

## Pre-publish checklist
- [ ] Hook text readable at frame 0, muted.
- [ ] Payoff on screen before 70% of the runtime.
- [ ] Every claim and tool feature checked today; no invented stats.
- [ ] Example numbers labelled as examples.
- [ ] 20-30 s, CTA under 2 s.
- [ ] Caption has the copyable prompt.

## How to make one
`python3 -I pipeline/tips/make_tips.py spec.json out.mp4 workdir` (Kokoro model in /tmp/kokoro/; see `pipeline/tips/example-resume-bullets.json` for the spec format and slide kinds: hook, chat, card, steps, cta).

Sources: vidiq.com (Shorts hooks, Shorts algorithm, Jeff Su channel stats), opus.pro (hook formulas), socialmediaexaminer.com (hooks and curiosity loops), overseeros.com (Shorts hooks study), 1of10.com (Shorts analytics benchmarks), bytecap.io (retention benchmarks), buffer.com (Instagram algorithm), dev.to (40 viral AI reels), fluxnote.io (India Shorts strategy). All read 2026-12-02. Creator-reported benchmarks, not YouTube or Instagram figures.
