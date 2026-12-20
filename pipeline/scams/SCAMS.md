# Scams Told Straight: channel notes

These notes sit ON TOP of `pipeline/DAILY.md`. Every DAILY.md step and quality gate applies here too (virality gate with the 7-day freshness rule, hook scoring, title check and gate scores in the report). Nothing here replaces them.

- **Voice (flagship):** ElevenLabs **Emma, Calm British Narrator**, voice_id `f1K8uOKtx0TAmtXBiLqx`, model `eleven_v4`. Haydn chose her on 17 Dec 2026.
- **Look:** the same template as Tech; accent RED (0.94, 0.27, 0.27). Pill "SCAM ALERT · DATE" in red, watermark "SCAMS TOLD **STRAIGHT**" with STRAIGHT in red. Builder template: `build_nationwide_example.py`.
- **Script beats (about 45–50s):** hook (the top-scoring accurate line from hookscore.py, at least WORKABLE) → what (who warned, when) → how it works → what they'll ask for → the tell → what to do → cta "Follow for the latest scams, told straight."
- **Rules:**
  - Never show real scam phone numbers, links or QR codes; use "0XXX XXX XXXX".
  - No real brand logos; use generic mock-ups.
  - Protective tone, with no victims' distress.
  - Sources: police, Trading Standards, banks, Ofcom, UK Finance or Which?.
- **Reporting advice, current:**
  - forward scam texts to 7726
  - call 159 to reach your bank
  - Report Fraud, 0300 123 2040 / reportfraud.police.uk (England, Wales, NI); Police Scotland 101. Action Fraud was replaced on 4 Dec 2025.
- **Hosting:** the `videos` branch, under `scams/YYYY-MM/`.
- **Retention rules (20 Dec 2026):** DAILY.md quality gate 4 applies in full: hook fully drawn on frame 0 (the builder no longer fades scene 1 in), payoff by about 7 seconds (for Scams: the warning and what to do, before who issued it), two on-screen hook versions (`-a` for TikTok/Facebook, `-b` for Instagram/YouTube), and an on-screen comment question in the cta. When Scams posts by hand on TikTok, use the `-a` file.
- **Posting:** TikTok by hand until its account has a number; Instagram, YouTube and Facebook via the Metricool "Scams Told Straight" brand once it's set up.
