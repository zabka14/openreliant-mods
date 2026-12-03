# Sous-titres (français): sources

`subtitles.txt` is the mod's whole content: a speech line's name, `=`, and what is said in it, in
French, in the text file format of OpenReliant's `[Text]` section. `|` splits a long line into
pieces that show one after the other. It needs an OpenReliant that shows radio subtitles.

## Where the text comes from

StarLancer came out in French with a full French dub. The subtitles are that dub's words, so a
player with the French release reads what they hear, and a player with the English release reads
the official French version of each line.

1. **The recordings.** `sltool speech extract` takes the 4278 lines out of the French release's
   `MS_SPEECH\MSSPEECH.HOG`. Their names are the English release's, so each one goes with the line
   of the same name in [Subtitles (English)](../subtitles-english/README.md).
2. **The transcript.** Whisper (large-v3-turbo) transcribed every line in French
   ([`tools/transcribe.py`](tools/transcribe.py)).
3. **Corrections.** Each line was corrected, with AI help, against its English subtitle and the
   French release's own text: spelling, punctuation and French spacing, the game's names as the
   French release writes them (Vipère, Dragon Rouge, la Garde Noire, Boridin, Morzov...), and words
   Whisper misheard where the sense and the sound settle them. The wording stays the dub's, even
   where it differs from the English.
4. **The gaps.** The French release has no recording of 75 lines, and has 80 others as empty
   recordings (all of Claymore's, among them). Their text is translated from the English subtitle,
   and a comment above each one in `subtitles.txt`, "Traduit de l'anglais", says which gap it fills.
5. **The file.** [`tools/build.py`](tools/build.py) puts the lines in the English mod's order and
   splits a line longer than 110 characters, as the English mod does.

[`REVIEW.md`](REVIEW.md) lists the lines to check by ear: the gaps, and the 255 lines that the
correction changed most from what Whisper heard. To correct a subtitle, change its line in
`subtitles.txt`.

## Movies and Enriquez's scenes

The end of `subtitles.txt`, after the comment "Vidéos et scènes d'Enriquez", gives timed cues for
the French release's movies (`.bik`: briefings, news threads, chapters, ceremonies, hangars, the
intro) and for Enriquez's scenes (`.box`: her tour of the Reliant and the television's news
reports). Each cue is the file's name, `@`, and when it shows in seconds:
`new_m01.bik@4.78-7.12 = ...`. They need an OpenReliant that shows movie subtitles
([OpenReliant/openreliant#1675](https://github.com/OpenReliant/openreliant/pull/1675)).

1. **The recordings.** `sltool hog extract` takes the movies out of the French release's
   `CD1.HOG` and `CD2.HOG`, and their sound is saved as 16 kHz mono WAV files. `sltool speech
   decode` does the same for the scenes.
2. **The transcript.** [`tools/qwen_transcribe.py`](tools/qwen_transcribe.py) finds the speech
   with Silero VAD, transcribes it with Qwen3-ASR-1.7B, and times each word with
   Qwen3-ForcedAligner-0.6B. Cues end at a sentence's end and hold at most 110 characters. The
   model gets the game's names as context ([`tools/context_fr.txt`](tools/context_fr.txt)). Over
   music it can recite that context, so a piece that repeats seven of its words in a row is
   transcribed again without it.
3. **The file.** [`tools/split_qwen.py`](tools/split_qwen.py) separates the movies from the
   scenes, and [`tools/movie_cues.py`](tools/movie_cues.py) writes the entries. It leaves out the
   usual hallucinations over music and fixes the names the models mishear
   ([`tools/names_fr.py`](tools/names_fr.py)), spelled as the French release's ITAC writes them.

The cues are a machine transcript and have not been reviewed by ear yet.

## The thumbnail

`mod.svg` is the drawing of Subtitles (English) and Polski with its own name. `mod.png` is made
from it:

```bash
rsvg-convert -w 320 -h 240 mod.svg -o ../../mods/translations/subtitles-french/mod.png
```
