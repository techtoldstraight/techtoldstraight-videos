# Daily video procedure (all channels)

Every scheduled run, on EVERY channel (Tech Told Straight, Scams Told Straight and any channel added later), follows this procedure. Channel notes (e.g. `pipeline/scams/SCAMS.md`) only change the voice, look, beats and sources; they never remove a step. Haydn approves each morning in Metricool; nothing goes live without his approval.

## Quality gates: required on every channel, every day
A run that skips any of these is not finished. Do them in this order, before the voice call:
1. **Virality gate** (step 1b, `pipeline/SWIPE.md`): 3 candidate stories, each scored /8. Use the highest; below 5, look again.
2. **Hook score** (step 2a): 5 hooks through `hookscore.py`. The spoken first line of the script must be the highest-scoring accurate hook, and at least WORKABLE. Never record a WEAK hook.
3. **Title check** (step 7): 3+ YouTube titles through `title.py`. Use the best accurate one at 60 characters or fewer.
4. **Retention rules** (added 20 Dec 2026, after first-week data showed 56–64% of Instagram viewers swiping away in the first 3 seconds and 6–9 seconds' average watch time). They apply to every channel:
   - **Frame 0 is the cover.** The hook scene is fully drawn on the very first frame: big hook text, the main visual, and the first caption box. No fade-in on scene 1 (the builder templates already skip it; don't add ease-ins to the hook drawing). Check this by extracting frame 0 of the final mp4 before hosting.
   - **Payoff first.** The spoken hook must say what the story does for the viewer, and the first concrete example or "what to do" lands by about 7 seconds. Who/when/model names come after that, never in the first beat.
   - **Two on-screen hooks.** Render two versions that differ in the hook scene's on-screen text (and so the cover): version A for TikTok and Facebook, version B for Instagram and YouTube. Both must be accurate, and the audio stays the same. Host them as `…-a.mp4` and `…-b.mp4`. Instagram never gets the same file as TikTok.
   - **Comment prompt.** The cta scene shows one on-screen question about the story, plus "Tell me in the comments". The spoken cta is unchanged.
5. **Report**: the message to Haydn always includes the gate scores (3 stories), the chosen hook with its verdict plus the runner-up, and the chosen title's score.

## 0. Setup (each fresh session)
- Attach the repo `techtoldstraight/techtoldstraight-videos` (push access), clone it with depth 1, then check out the `pipeline` branch for these files.
- `pip install cairocffi --break-system-packages` if it isn't installed. ffmpeg must also be available.
- Fonts: Archivo Black, DM Sans and DejaVu Sans Mono. If `fc-list` doesn't show them, copy `pipeline/fonts/*` to `~/.fonts/` and run `fc-cache -f`.

## 1. Pick the story (by 05:15 UK)
- Choose one tech story from the last 24–48 hours: AI, big tech, gadgets, security, apps, or things that affect UK users.
- Skip politics, war, crime, tragedy, health or medical stories, and anything built on shock or distress.
- Prefer stories with a clear "what it means for you" angle and a strong first line.
- Check every claim against at least two sources, the company's own announcement first. Never invent figures or quotes.
- Check that the story isn't one already covered. See `pipeline/LOG.md`.

## 1b. Virality gate (required)
Read `pipeline/SWIPE.md` and apply its gate: shortlist 3 candidate stories, score each one /8, and use the highest. Include the scores in the report.

## 2a. Hook (scored; required)
- Write FIVE different hook lines for the story, using the formulas in `pipeline/tools/yt/hooks.json` (formula types, not wording to copy).
- Score them: `python3 pipeline/tools/yt/hookscore.py hooks.txt`, one hook per line. Use the highest-scoring one that is still 100% accurate to the sources. Never trade accuracy for score; no clickbait the video doesn't pay off.
- In the report to Haydn, give the chosen hook and its verdict, plus the runner-up.

## 2. Script (35–45 seconds, about 95–110 words)
Seven beats, each a short paragraph separated by a blank line, read as whole sentences:
1. **hook**: the most interesting line first, 1–2 short sentences, saying what it means for the viewer
2. **how**: the payoff: a concrete example of what it does, or what to do (lands by about 7 seconds)
3. **what**: what happened, who, when
4. **detail**: the number or fact that makes it real, with its caveat
5. **catch**: limits, price, availability, especially in the UK
6. **take**: "My take?" plus an IT-professional angle (security, work, cost). Opinion, not fact.
7. **cta**: "Follow for one tech story a day."

UK spelling. Write numbers as words for the voice (e.g. "twenty-six"). Spell acronyms the way they should sound (e.g. "U K", "Chat G P T" are handled by the voice model; check the output).

## 3. Voice
- ElevenLabs connector: `creative_generate_speech`, model `eleven_v4`, voice **Philip**, voice_id `BB8ZSacwi9799JnYuwJx` (Haydn's chosen flagship voice). Set `generations_count` to 1.
- Never call generate twice to retry; each call spends credits.
- Wait about 20 seconds, then `creative_get_generations` to get `preview_url`, and download it with curl (elevenlabsusercontent.com is allowed).
- Normalise to its own WAV first, otherwise the last line gets dropped in the mix:
  `ffmpeg -i voice.mp3 -af "adelay=250|250,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000" -ar 48000 voice_el.wav`

## 4. Timings
- Run `silencedetect=noise=-38dB:d=0.18` on the mp3. The pauses between paragraphs give the scene boundaries.
- Scene cut = voice onset + 0.25 − 0.1. Caption chunks run from onset to the end of the speech, split at pauses or by character count.
- Write `out/timings.json` in the same format the example builder reads.

## 5. Build
- Start from `pipeline/build_skydive_example.py`. Keep `chrome()` (the TODAY IN TECH · DATE pill, the progress bar and the TECH TOLD STRAIGHT watermark), the word-by-word captions, the colours, `sfx()` and the render, concat and mix steps exactly as they are.
- Update the date in the pill. Write new scene drawings for the story (simple icons, cards, numbers, mock screens). Illustrations only: no fake photos of real people and no real logos.
- 1080×1920, 30 fps, libx264 veryfast crf 19, one mp4 per scene, concat with `-c copy`.
- Check 4 stills at full size before the full render, including t=0 of BOTH hook versions (A and B).
- Render the hook scene twice (HOOK_VARIANT=A / B, see `build_gptlive.py`); every other scene is shared, then concat each version.
- Mix: `[1:a]apad[v];[2:a]volume=0.3,apad[s];[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95,atrim=0:<video length>[a]`, then AAC at 192k, with `-c:v copy`.
- Check that the last line of audio is present (silencedetect on the last 4 seconds).

## 6. Host
- Commit both versions to the `videos` branch at `YYYY-MM/YYYY-MM-DD-slug-a.mp4` (TikTok, Facebook) and `…-b.mp4` (Instagram, YouTube) and push. Releases are blocked.
- Media URL: `https://raw.githubusercontent.com/techtoldstraight/techtoldstraight-videos/videos/YYYY-MM/YYYY-MM-DD-slug-a.mp4` (and `-b`). TikTok and Facebook drafts use `-a`; Instagram and YouTube use `-b`.
- Check that it returns HTTP 200.

## 7. Drafts in Metricool (blogId 9013908, Europe/London)
- `getBestTimeToPostByNetwork` for each network, for today. Pick each network's best slot today that's after 07:00. If there's no data, use TikTok 19:00, Instagram 18:00, YouTube 17:00, Facebook 13:00.
- One `createScheduledPost` per network, all with `draft: true` and `autoPublish: true`:
  - **tiktok**: text (caption plus 3–5 hashtags), `tiktokData.title`, `isAigc:true`, `disableDuet:true`, `disableStitch:true`
  - **instagram**: REEL, `isAiGenerated:true`, a different caption from TikTok
  - **youtube**: short, title of 60 characters or fewer, description, tags, `madeForKids:false`, `isAiGeneratedContent:true`, category SCIENCE_TECHNOLOGY
  - **facebook**: REEL, caption, title
- YouTube title: write 3 options and check them with `python3 pipeline/tools/yt/title.py titles.txt` (one per line). Use the best one at 60 characters or fewer that is accurate.
- Captions: an accurate, strong hook; no clickbait that the video doesn't pay off; and a question to prompt comments.

## 8. Report to Haydn
Use SendUserMessage, short:
- the story and its sources
- the quality-gate results: 3 story scores /8, hook verdict plus the runner-up, title score
- the video file (SendUserFile)
- each platform's post time
- "Approve in Metricool → Planner"

Then add a line to `pipeline/LOG.md` (date, story, slug, post times) and push the `pipeline` branch.
