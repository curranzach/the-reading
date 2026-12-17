# The Reading

A radio that reads scripture aloud without stopping, one verse per voice. Switch it on and you walk in mid-verse, hearing what everyone else hears right now.

**Listen:** open `index.html` from GitHub Pages (Settings → Pages → Deploy from branch → `main`, `/ (root)`).

## How it works

- **Live is arithmetic.** `schedule.json` lists every verse, which narrator's take plays, and how long it lasts. Each station's lap began on 1 Jan 2026 UTC, so any device can work out the current verse from its clock. There is no streaming server.
- **One file per verse.** Each verse is its own ~30 KB MP3 in `a/<book>/<chapter>-<verse>.mp3`, so the text on screen is always the verse that is playing. Each line fades in at a time found by forced alignment.
- **A new voice every verse.** The three public-domain BSB narrations are cut into verses, cross-checked against each other, levelled for loudness, and interleaved so the narrator changes from one verse to the next.
- **Read a verse.** After a few verses you're offered Isaiah 40:31. Hold to record, let go to hear it, then send it and hear it aired between the verses either side. It stays in your browser only; nothing is uploaded.

Stations: Psalms (all 150), Gospels (Mark), Wisdom (Proverbs), Prophets (Isaiah), Letters (Romans). About 12 hours of audio.

## Rebuilding the audio

`build/` holds the pipeline (Python 3, numpy, ffmpeg, `pip install pocketsphinx`):

```sh
python3 build/text.py work            # BSB text with poetry lines, from openbible.com
python3 build/process.py work .       # download narrations, cut verses, level, encode to a/
python3 build/schedule.py work .      # write schedule.json
python3 build/verify.py .              # check every verse file says its own verse
```

To add a book, add it to `BOOKS` in `build/text.py` and a station in `ORDER` in `index.html`.

## Credits

- Text: [Berean Standard Bible](https://berean.bible/terms.htm), dedicated to the public domain on 30 April 2023.
- Narration: the BSB audio by Souer, Hays and Gilbert from [openbible.com/audio](https://openbible.com/audio/), dedicated to the public domain.
- Fonts: [Literata](https://fonts.google.com/specimen/Literata) and D-DIN (SIL Open Font License).

Code is MIT licensed; see `LICENSE`.
