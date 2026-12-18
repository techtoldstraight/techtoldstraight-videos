# Virality benchmark (yt-viral), last run 18 Dec 2026

Method: the swipe.py multiple, i.e. each Short's views divided by its own channel's median. Data: the latest 48 Shorts from TechLinked (tech news, median 57.5K) and from Which? (UK consumer and scams, median 1.2K), collected from public pages. Raw data: `tools/yt/swipe_2026-12-18.json`. Formula labels judge the TITLE only, not why a video worked.

## What overperforms
**Tech (TechLinked outliers, 1.6–3.3x):** Valve, Microsoft "microslop", the $13T lawsuit, Nvidia DLSS "slop", Tesla Autopilot gone, Alexa, TikTok sold.
- Mass-market brands and products that ordinary people own or use (Windows, Alexa, Tesla, TikTok, Steam), not pro or enterprise gear.
- A clear stance or verdict in 3–6 words ("…is GONE", "…not okay", "stop calling them…").
- A big concrete number ("$13,000,000,000,000").
- Underperformers (0.35–0.45x): niche hardware (Nvidia Spark laptops, PS6 price, Windows sleep fix, GTA on Samsung TVs).

**Consumer and scams (Which? outliers, 2–11.7x):** toy recall 11.7x, smelly washing machine 10x, phone on silent 5.8x, wheelie bin 4x, "Watch out for this new WhatsApp scam" 2.1x.
- Everyday things everyone owns, plus a practical "how to" or "check this now".
- Scams: "watch out for this new [everyday app/brand] scam" works (2.1x). Abstract scam topics flop (identity theft 0.3x, deepfake statistic 0.5x).

## The gate (applies to every daily video)
Before writing the script, shortlist 3 candidate stories and score each from 0 to 2 on:
1. **Mass reach:** does it touch a product, app or brand most UK adults use? (Windows, iPhone/Android, WhatsApp, Amazon, banks, Royal Mail, HMRC, Netflix…)
2. **Personal stake:** does the viewer need to do, check or change something?
3. **Stance or number:** can the title carry a clear verdict or one striking number?
4. **Fresh:** is it news from the last 48 hours (Tech) or 7 days (Scams)?

Pick the highest total (7+ of 8 is ideal; below 5 means look for another story). Report the scores to Haydn in the morning message. Accuracy beats score: never exaggerate to fit the pattern.

Refresh this file roughly monthly with a new swipe run (more channels, newer data).
