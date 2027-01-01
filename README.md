![Ovation. Your favourites, in one finished image.](assets/banner.png)

Ovation turns your favourite books, films and TV shows into one finished image, ready to share. Your lists stay on your computer.

**[Try it on the website](https://tariqmk.github.io/Ovation/)**: reorder a sample list and see the image change.

**Contents:** [What it does](#what-it-does) · [Privacy](#privacy) · [Download](#download) · [How to use](#how-to-use) · [Report a problem](#report-a-problem) · [For developers](#for-developers) · [Credits and licence](#credits-and-licence)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/list-dark.png">
  <img src="assets/screenshots/list-light.png" alt="Ovation with a list of ten numbered books and films on the left, the finished image in the middle, and the designs and sizes on the right" width="840">
</picture>

## What it does

Keep a list of the best things you read and watch. When you want to show it, the image is already made.

### A finished image, every time

<img src="assets/screenshots/designs.png" alt="The same ten books and films as eight finished images, one in each design" width="840">

Choose from eight designs, and change your mind as often as you like:

- **Headliner** puts number 1 on the big stage.
- **Full House** shows every cover at a good size, with the list below.
- **Standing Room** is covers only, packed edge to edge.
- **Line-Up** is covers only, in an even grid.
- **Box Seats** gives each item a colour from its own cover.
- **Programme** lets the titles lead.
- **Grand Tier** makes the covers bigger the higher they rank.
- **In the Wings** stands number 1 in front of the rest.

Each one arranges itself for 3 to 10 items, and covers keep their shape. Then pick one of nine font choices, from a classic serif to a typewriter.

### A list that grows with your year

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/search-dark.png">
  <img src="assets/screenshots/search-light.png" alt="A search for the word tide, showing two books, two films and two TV shows with their covers" width="840">
</picture>

Add a title the day you finish it. Search finds the cover for you, and every change is saved at once. A list holds up to 500 items, and the image shows the top of it.

### The cover you remember

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/covers-dark.png">
  <img src="assets/screenshots/covers-light.png" alt="The Choose a cover window, with the current cover, a title-only cover and covers from three other editions" width="840">
</picture>

Choose the edition you own, use a picture of your own, or let Ovation make a simple cover from the title.

### The right size for each place

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/export-dark.png">
  <img src="assets/screenshots/export-light.png" alt="The Export images window with six sizes, four of them selected" width="840">
</picture>

Save one image or all six sizes together, for Instagram, Facebook, Stories, Reels, TikTok, Pinterest and slides. Each size gets its own layout.

## Privacy

- **Your lists stay on your computer.** They are in the `Ovation-data` folder next to the app, with your covers and settings.
- **No account, no tracking, no adverts.**
- **It works offline.** You need a connection only to search and to download covers. You can add titles and covers by hand without one.

Ovation goes online only for these things:

| When you | It contacts | It sends |
|---|---|---|
| Search for a title, or look at other covers | Open Library (openlibrary.org), which keeps its cover pictures at archive.org | The words you type, or the book you chose |
| Do the same for films and TV shows, after you add your own TMDB key | TMDB (themoviedb.org) | The words you type, or the film or TV show you chose, and your key |
| Select the version number | GitHub (api.github.com) | A request for the latest version, with the version you have. Nothing is downloaded |

**Report a Problem** opens a page on GitHub in your browser. Nothing is sent until you submit it there.

The app keeps a log file, `Ovation.log`, in the `Ovation-data` folder. It records what the app does and any errors, including file names, to help fix problems. It doesn't record your searches, the items in your lists or your key. It never leaves your computer unless you send it. To find it, select **View Logs** in **Settings**.

## Download

Ovation runs on Windows 11, on Macs with Apple silicon (M1 or later), and on 64-bit Linux (Ubuntu 24.04 or later, or similar).

1. Open the [latest release](https://github.com/TariqMK/Ovation/releases/latest).
2. Download the file for your computer:
   - Windows: the file ending in `windows-x64.exe`
   - Mac: the file ending in `macos-arm64.zip`
   - Linux: the file ending in `linux-x64.tar.gz`
3. On a Mac or Linux, open the downloaded file to unpack it.
4. Move Ovation to the folder where you want to keep it. On a Mac, use **Applications**.
5. Open Ovation.

> [!NOTE]
> Ovation keeps your lists in an `Ovation-data` folder next to the app. If you move the app, move that folder with it.

**To update:** close Ovation, then replace the app with the new one. Leave the `Ovation-data` folder where it is.

### Opening on macOS

Ovation isn't notarised by Apple, so macOS shows a warning the first time you open it. This is expected and doesn't mean the app is harmful.

1. Open Ovation and click **Done** on the warning.
2. Open **System Settings → Privacy & Security**, scroll down to the message saying "Ovation" was blocked, and click **Open Anyway**.
3. Enter your password, then click **Open** on the next prompt. You only need to do this once.

<details>
<summary>If you use Terminal</summary>

You can run this instead:

    xattr -dr com.apple.quarantine "/Applications/Ovation.app"

</details>

### Opening on Windows

Windows may show "Windows protected your PC" the first time. Select **More info**, then **Run anyway**.

### Removing it

Delete Ovation and its `Ovation-data` folder. This deletes your lists too.

On a Mac, macOS also keeps two small folders named `io.github.tariqmk.ovation`, in `Library/Caches` and `Library/WebKit` in your home folder. You can delete them.

## How to use

### Make a list

1. Type a name for your list at the top.
2. Type a title in **Add a book, film or TV show** and select it in the results. If it isn't there, select **Add “…” by hand**.
3. Drag items into order. Number 1 gets the most space.
4. Select an item's **Edit** button to change its title, author or cover, or to add a note.

There is no Save button. Ovation saves every change, and you can undo it.

### Find films and TV shows

Film and TV search needs your own free key from TMDB. Book search works without one.

1. Create a key in your account on [themoviedb.org](https://www.themoviedb.org/settings/api).
2. In Ovation, open **Settings** and paste the key under **Film and TV search**.
3. Select **Save Key**.

The results show four titles of each kind. To see more of one kind, select **Books**, **Films** or **TV shows** at the top of the results.

### Make the image

1. Choose a **Design**, a **Background** and a **Size** on the right.
2. Set **Items on the image**, from 3 to 10.
3. Turn off **Show numbers** if your list isn't a ranking.
4. Select **Export…**, choose every size you need, and save. To paste one image into another app, select **Copy Image**.

### Check for updates

Select the version number next to the name at the top of the window. Ovation tells you if there is a newer version and can open its page.

## Report a problem

In the app, select **Help > Report a Problem…**. It fills in your version for you. You can also [report a bug](https://github.com/TariqMK/Ovation/issues/new?template=bug.yml) or [suggest an idea](https://github.com/TariqMK/Ovation/issues/new?template=idea.yml) here. You need a free GitHub account.

## For developers

Building the app yourself or changing it? Everything you need is below.

<details>
<summary><strong>Run from source</strong></summary>

You need Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

1. Install what the app needs: `uv sync`
2. Start it: `uv run python -m ovation`

Lists made this way are kept in `Ovation-data` in the project folder, which Git ignores.

</details>

<details>
<summary><strong>Run the tests</strong></summary>

- Unit tests: `uv run pytest`
- Code checks: `uv run ruff check .`
- End-to-end check in the real window, with invented data: `uv run python scripts/check_e2e.py`
- Check that a built app is complete: start it with `--self-test`. It prints its version and returns 0.

</details>

<details>
<summary><strong>How it works</strong></summary>

Python keeps the lists, searches and opens the window. The page in the window draws the image.

```mermaid
flowchart LR
  page["Window: list, preview, image"] <--> server["Local server, this computer only"]
  server <--> data[("Ovation-data folder")]
  server -- "search and covers" --> books["Open Library, TMDB"]
```

- `ovation/static/engine.js` arranges each design. `raster.js` draws the saved image from the same layout.
- macOS and Windows use the web view that comes with the system. The Linux app carries its own, so it is larger.

</details>

<details>
<summary><strong>Update the screenshots, icon, banner and social card</strong></summary>

1. Get the browser that takes the pictures, once: `uv run --with playwright playwright install chromium`
2. Set `VERSION` at the top of `assets/make_screenshots.py` to the newest release.
3. Take the pictures: `uv run --with playwright python assets/make_screenshots.py`

The icon, banner and social card are drawn by `uv run --with playwright python assets/make_assets.py`. The banner and card need a Mac.

</details>

<details>
<summary><strong>Update the website</strong></summary>

The website is the `docs` folder. GitHub Pages publishes it when you push to `main`. The page finds the newest release by itself.

Some of its files are copies from the app. Refresh them after you change `engine.js`, the fonts, the icon, the social card or the screenshots. This needs a Mac.

1. Copy and draw the files: `uv run --with playwright python assets/make_site_assets.py`
2. Look at the page: `python3 -m http.server 8765 --bind 127.0.0.1 -d docs`, then open `http://127.0.0.1:8765`

</details>

<details>
<summary><strong>Creating a Release</strong></summary>

Releases are built on GitHub for all three systems. No secrets are needed.

1. Push your changes to `main`.
2. On GitHub, open **Actions > Release > Run workflow**.
3. Choose the type:
   - **test** builds and checks the apps, and publishes nothing. Get the files from the run's page.
   - **draft** makes a release that only you can see.
   - **public** publishes it at once.
4. Choose the version increment: patch, minor or major. The workflow works out the number from the last release.

The code always says `0.0.0-dev`. The real version is set during the build. Running the workflow on another branch makes a pre-release.

</details>

## Credits and licence

Book data and covers come from [Open Library](https://openlibrary.org). This product uses the TMDB API but is not endorsed or certified by TMDB. The covers and titles in these pictures are invented.

Ovation is free software under the [GNU General Public License v3](LICENSE).
