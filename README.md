# HSK Vocab Check

A single-page app for finding out which HSK vocabulary you already know.

1. Pick an HSK level (1–6, or the combined 7–9 band).
2. Each word is shown in **traditional** characters only. Answer **Yes**, **No**, or **Maybe**.
3. **Maybe** reveals the simplified form, pinyin and English. The Maybe button then goes away, and you have to answer Yes or No.
4. Your answers are saved in your browser's `localStorage`. If you **sign in with Google**, they are also saved to Firebase Firestore (document `users/<your uid>`) and synced across your devices. The first time you sign in on a browser, its existing answers are merged into your cloud copy. When you come back, you only see the words you haven't answered yet.
5. **Dump unknown** lists every word you answered **No** to, for one level or all levels. You can copy the list as tab-separated text, which pastes cleanly into a spreadsheet or flashcard app.

Other features: keyboard shortcuts (Y / M / N), **Undo last answer**, **Reset this level**, a **Review my "No" words** pass once a level is finished, and **Remove retired words** in the menu, which deletes saved answers (locally and in the cloud) for words that are no longer in any level.

`build_hsk.py` leaves out archaic variant glyphs (for example 咊 for 和) and simplified characters listed as traditional (for example 从 next to 從). It keeps alternate forms that are still in everyday use in Taiwan or Hong Kong, such as 盃 and 綫; these are listed in `KEEP_VARIANT_CHARS`.

## Files

| File | Purpose |
|---|---|
| `index.html` | The whole app (HTML, CSS and JS in one file, no build step) |
| `hsk3_vocab.json` | Vocabulary keyed by level, then by traditional word |
| `build_hsk.py` | Regenerates `hsk3_vocab.json` from [drkameleon/complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary) |

The word lists follow the HSK 3.0 standard. HSK 3.0 publishes levels 7–9 as one combined band, so the JSON stores it under a single `"7-9"` key and the app shows it as one level. The app builds its level list from the JSON's top-level keys, so it needs no code change if the levels change.

## Running locally

The page loads the JSON with `fetch`, and browsers block that when you open the file straight from disk (`file://`). Serve the folder over HTTP instead:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Free hosting: GitHub Pages

GitHub Pages hosts static sites for free from a public repository. It serves files gzip-compressed, so the 5.8 MB JSON file downloads as well under 1 MB.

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
