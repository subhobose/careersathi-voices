# Pilot Shorts: "Real or Scam?" and "What 12 LPA really pays" (2026-12-05)

Test videos only. Nothing posted; Buffer, the daily routine and the playbook are unchanged.

Render: `python3 -I pipeline/pilots/make_pilot.py <spec>.json out.mp4 workdir` (repo branch claude/project-thread-6cqkn9). It imports `pipeline/tips/make_tips.py` for fonts, voice (Kokoro af_heart), music bed and mix, and adds new scene kinds (phone, offer, breakdown, cta), 2-3 word captions and a series badge. make_tips.py itself is unchanged, so the daily pipeline renders as before.

## 1. Real or Scam? (real-or-scam-wfh-task.mp4, 20.8 s)

**First 3 seconds:** the badge drops in and a phone slides up from the bottom on frame 0 while four chat messages pop in. A 3-2-1 countdown runs while the voice asks "Real or scam? You've got three seconds." The red SCAM stamp slams in at 3.0 s with a flash and shake, then shrinks into the chat header.

**Then:** each red flag is traced with a red outline and tagged ("No interview", "Too easy", "A fee!") as the voice names it, with the camera pushing towards it. The chat dims and a green "Report: call 1930" banner lands over the greeting. End card: "Got a message like this? Comment YES or NO", then "Follow for more / Spot job scams in seconds".

Voice and captions:
1. Real or scam? You've got three seconds.
2. It's a scam. Here's how to tell.
3. No interview, but you're already selected.
4. Five thousand a day, just for liking videos.
5. And a fee to join. Real recruiters don't charge you.
6. Got one? Report it on one nine three zero.
7. Ever got a message like this? Comment yes or no.
8. Follow for more scam checks.

The message is made up: the sender "Riya", the company "Zentrova Media" and the number (+91 98XXX XX412, masked) are invented. No real brand logo is shown, and the chat look is generic, not WhatsApp's.

Sources for the pattern (read 2026-12-05):
- MHA press release, PIB, 6 Dec 2023 (pib.gov.in, PRID 1982936): "task-based" part-time job fraud. Ads for "ghar baithe job" lead to a WhatsApp or Telegram chat. Victims are paid to like and subscribe to videos or rate places on maps, get a small commission, are then asked to deposit more, and the deposit is frozen. Over 100 websites blocked.
- Delhi Police cyber cell, job fraud page (cyber.delhipolice.gov.in): fraudsters pose as employers or consultants and demand "registration charges, document verification, interview scheduling" fees. "No genuine recruiter will demand large sums for registration...". Verify offers through the company's official website.
- Sanchar Saathi, "Fake job calls" (sancharsaathi.gov.in): warning signs are requests for money or bank details, mail from free or non-official domains, and pay that is too good to be true. Report at cybercrime.gov.in or by calling 1930.

## 2. What 12 LPA really pays (what-12-lpa-really-pays.mp4, 22.6 s)

**First 3 seconds:** an offer letter tilts and slides up on frame 0, and a yellow marker sweeps behind "₹12,00,000". "₹1,00,000 a month?" appears at 0.9 s. At 2.1 s the voice says "You take home about seventy-five thousand", the guess is struck through and the figure counts down to ₹75,395.

**Then:** a big monthly counter starts at ₹1,00,000. Each cut slides in as the voice names it, its amount floats up into the counter, and the counter ticks down to ₹75,395, tagged "Your real in-hand". End card: "What's your CTC? Comment it below", then "Follow for more / Real salary math, decoded".

Voice and captions:
1. 12 LPA is not a lakh a month. (spoken "Twelve L P A")
2. You take home about seventy-five thousand.
3. Ten thousand is variable pay, only if you hit targets.
4. Twelve thousand goes to PF, yours and the company's.
5. Gratuity comes only if you stay five years.
6. Income tax? Zero, under the new regime.
7. And two hundred rupees of professional tax.
8. What's your CTC? Comment it below.
9. Follow for more salary math.

The maths, one example offer (per month, CTC ₹12,00,000 a year):

| Item | Per month | Per year |
|---|---|---|
| CTC / 12 | 1,00,000 | 12,00,000 |
| Variable pay (10% of CTC) | -10,000 | -1,20,000 |
| Employer PF (12% of basic) | -6,000 | -72,000 |
| Gratuity (4.81% of basic) | -2,405 | -28,860 |
| = Fixed gross pay | 81,595 | 9,79,140 |
| Employee PF (12% of basic) | -6,000 | -72,000 |
| Professional tax | -200 | -2,400 |
| Income tax | 0 | 0 |
| **In-hand** | **75,395** | |

Assumptions (said in the video only as "about", so the caption should state them):
- Basic is 50% of CTC (₹50,000 a month), the floor the new wage code sets for "wages". PF is 12% of full basic on both sides, as many IT firms do. A firm that caps PF at the ₹15,000 wage ceiling deducts ₹1,800 a side, and in-hand would be higher (about ₹83,800).
- Variable pay is 10% of CTC, paid yearly. Gratuity is counted inside CTC; it's paid out only after 5 years of service for a permanent employee.
- Income tax, new regime, FY 2026-27: Budget 2026 left the slabs unchanged (nil to ₹4 lakh, 5% to 8 lakh, 10% to 12 lakh, then 15/20/25/30%), with a ₹75,000 standard deduction for salaried people and the Section 87A rebate making tax nil on income up to ₹12 lakh (Business Today, 1 Feb 2026; ClearTax guide). Taxable income here is 9,79,140 + 1,20,000 variable - 75,000 = ₹10,24,140, so tax is ₹0 even if the full variable is paid. Employer PF within 12% of salary isn't taxed.
- Professional tax: Karnataka, ₹200 a month (₹300 in February). Varies by state; some states have none.
- No HRA or other exemptions are needed, since tax is already nil.

## What I couldn't do

- No real phone screen recording: the chat is a drawn mock-up, as planned.
- The voice is still the US-English Kokoro voice, as you chose.
- Fixed 2026-12-06: the "Report: call 1930" banner now sits over the greeting, so all three flagged messages stay readable.

## Renderer options added 2026-12-07 (evening)
- Spec "currency" (default "₹"): any other sign, e.g. "$", is drawn in the counter, amounts, coin and jar, with 1,000,000 digit grouping. Old specs render as before.
- Spec "room": "office" (warm walls, green panels, desk with monitor, wall chart and clock, city skyline), or "day"/"evening" for every scene. Without it the old rooms are used.
- Spec "seeker_lanyard": true gives the seeker a green lanyard and ID badge.
- "series_color" now also takes "green" and "blue".
- Scene kind "myth" (IS IT TRUE? opening): a gift box pops open with a "gift" sticker and confetti, a red "scare" sticker slams in at "scare_at", then a green "verdict" burst ("FALSE!") at the verdict line, which parks as a stamp; optional "bars" draws a bracket bar with a dashed line ("line_label"), "below"/"above" rates and two notes. Model: shorts/2026-12-07/4-raise-tax-bracket-myth.json.
- Breakdown row icon "tag": a swinging price tag showing the row's "tag" text in "tag_color".
