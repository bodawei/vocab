# HSK Vocab Check

A single-page app for finding out which HSK vocabulary you already know.

1. Pick a test and an HSK level (1–6, or the combined 7–9 band). There are three tests, and each keeps its own answers, so every level shows three counts, each as answered/total with the number of unknown words (answered **No**) in parentheses, e.g. `Trad 300/1000 (145)`. The same counts summed over all levels are at the bottom. The tests are:
   - **Traditional**: each word is shown in traditional characters. Do you know it?
   - **Simplified**: each word is shown in simplified characters. Do you know it?
   - **Pinyin**: each word is shown in traditional characters. Can you pronounce it?
2. Answer **Yes**, **No**, or **Maybe**.
3. **Maybe** reveals the other character form, the pinyin and the English meaning. The Maybe button then goes away, and you have to answer Yes or No.
4. Your answers are saved in your browser's `localStorage`. If you **sign in with Google**, they are also saved to Firebase Firestore (document `users/<your uid>`) and synced across your devices. The first time you sign in on a browser, its existing answers are merged into your cloud copy. When you come back, you only see the words you haven't answered yet.
5. **Dump unknown** lists every word you answered **No** to in one test, for one level or all levels. You can copy the list as tab-separated text, which pastes cleanly into a spreadsheet or flashcard app.

Other features: keyboard shortcuts (Y / M / N), **Undo last answer**, **Reset this level**, a **Review my "No" words** pass once a level is finished, and **Remove retired words** in the menu, which deletes saved answers (locally and in the cloud) for words that are no longer in any level.

## Word list sources

The word lists follow the **2025 HSK Examination Syllabus** (新版HSK考试大纲, Center for Language Education and Cooperation, November 2025), the document the HSK 3.0 exam is based on. Its levels hold 300, 200, 500, 1,000, 1,600, 1,800 and 5,600 new words (11,000 in all). It is a different document from the 2021 national standard GF 0025-2021, which is also called "HSK 3.0" and places about 40% of shared words at different levels.

- **Words, levels and pinyin:** [harukicoder/hsk30](https://github.com/harukicoder/hsk30) (`corpus/syllabus2025/syllabus2025_entries.tsv`), extracted from the official syllabus PDF. It gives each entry's simplified form, level, pinyin and part of speech.
- **Traditional forms:** [ivankra/hsk30](https://github.com/ivankra/hsk30) (`hsk30-expanded.csv`, MIT), which pairs each word of the 2021 list with its traditional form, matched here on the word and its reading. Words not in that list take the traditional form from CC-CEDICT.
- **English meanings:** [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cedict) (CC BY-SA 4.0). The syllabus has no English, so `build_hsk.py` takes the first one or two senses of the CC-CEDICT entry for that word and reading that fit the syllabus's part of speech. Where that picks a misleading sense for a common word (for example 穿 "to bore through" instead of "to wear"), `OVERRIDES` in `build_hsk.py` gives the meaning by hand. A few words with no CC-CEDICT entry have their meanings in `MANUAL_MEANINGS`.

The simplified word is the headword. Each entry has one traditional form, one pinyin reading (the one the syllabus gives) and one meaning:

```json
{"simplified": "爱", "traditional": "愛", "pinyin": "ài", "pos": "V", "meaning": "to love; to be fond of; to like"}
```

A word appears more than once when the syllabus lists it more than once, for example 还 hái "still" at level 1 and 还 huán "to return" at level 3.

To rebuild the JSON:

```bash
curl -LO https://raw.githubusercontent.com/harukicoder/hsk30/HEAD/corpus/syllabus2025/syllabus2025_entries.tsv
curl -LO https://raw.githubusercontent.com/ivankra/hsk30/master/hsk30-expanded.csv
curl -L https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz | gunzip > cedict_ts.u8
python3 build_hsk.py syllabus2025_entries.tsv hsk30-expanded.csv cedict_ts.u8 hsk3_vocab.json
```

## Files

| File | Purpose |
|---|---|
| `index.html` | The whole app (HTML, CSS and JS in one file, no build step) |
| `hsk3_vocab.json` | Vocabulary keyed by level: a list of `{simplified, traditional, pinyin, pos, meaning}` entries in syllabus order |
| `build_hsk.py` | Regenerates `hsk3_vocab.json` from the sources above |

The syllabus grades levels 7–9 as one combined band, so the JSON stores it under a single `"7-9"` key and the app shows it as one level. The app builds its level list from the JSON's top-level keys, so it needs no code change if the levels change.

## Running locally

The page loads the JSON with `fetch`, and browsers block that when you open the file straight from disk (`file://`). Serve the folder over HTTP instead:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Free hosting: GitHub Pages

GitHub Pages hosts static sites for free from a public repository. It serves files gzip-compressed, so the 1.6 MB JSON file downloads as a few hundred KB.

1. Create an empty repository on GitHub, for example `hsk-vocab`. It must be **public** on a free GitHub account.
2. Push this folder to it:

   ```bash
   git add index.html hsk3_vocab.json build_hsk.py README.md
   git commit -m "HSK vocab app"
   git remote add origin https://github.com/<your-username>/hsk-vocab.git
   git push -u origin main
   ```

3. On GitHub, open the repository and go to **Settings → Pages**.
4. Under **Build and deployment**, set **Source** to **Deploy from a branch**. Set **Branch** to `main` and the folder to `/ (root)`, then click **Save**.
5. Wait a minute or two. The site is then live at `https://<your-username>.github.io/hsk-vocab/`. The Pages settings page shows the link once it's ready.

Each later push to `main` redeploys the site automatically.

### Alternatives

Any static host works, because the app is just two files:

- **Cloudflare Pages** or **Netlify**: free, and they also work with private repositories. Connect the repo, leave the build command empty, and set the output directory to `/`. Netlify also lets you drag and drop the folder at <https://app.netlify.com/drop>, with no Git needed.

## Notes on saved progress

- Progress is stored only in the browser you use. It doesn't sync between your phone and your laptop, and clearing site data deletes it.
- The storage is tied to the site's address, so progress on `localhost` and on the hosted site are separate.
