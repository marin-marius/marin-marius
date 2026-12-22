# Setup guide

About 10 minutes. You need a GitHub account and, for the portrait, Python 3.9+ on your computer.

## 1. Create your profile repository

1. On this repository's page, click **Use this template** → **Create a new repository**.
2. Set **Repository name** to your GitHub username, exactly. If you are `octocat`, the repo is `octocat/octocat`. GitHub shows the README of this special repo at the top of your profile.
3. Make it **Public** and click **Create repository**.
4. Clone it to your computer:
   ```sh
   git clone https://github.com/<your-username>/<your-username>.git
   cd <your-username>
   ```

> The workflow only runs in a repo named after its owner. If you named it something else, rename it in **Settings → General**.

## 2. Fill in `config.yml`

Everything on the card comes from [`config.yml`](../config.yml):

```yaml
handle: octocat@github      # title line
birthday: 2000-01-01        # the "Uptime" line is your age, updated daily
info:
  - OS: Windows 11
  - Uptime: "{uptime}"      # replaced with your age
  - Languages.Real: English # "Group.Sub" keys give the two-part style
  -                         # a bare "-" is an empty spacer row
contact:
  - Email: you@example.com
```

Tips:
- **Line length:** key plus value must fit in about 55 characters. If one is too long, `today.py` prints a warning saying how many characters to cut.
- **Rows:** the portrait is 25 rows tall. Turn a spacer (`-`) into a real line instead of adding extra lines, or the text column grows taller than the portrait.
- **Username:** leave `username` blank. GitHub Actions fills it in with the repo owner.

## 3. Make your ASCII portrait

Use a front-facing, head-and-shoulders photo with your face clearly visible. Any background works because it's removed automatically. Good light helps a lot.

```sh
pip install -r tools/requirements.txt
python tools/ascii_portrait.py path/to/photo.jpg --preview preview.png
```

This writes `assets/ascii_dark.txt` and `assets/ascii_light.txt` and saves a side-by-side preview. Open `preview.png` and check it.

- **Too far / too close?** Use `--zoom 1.2` to frame tighter or `--zoom 0.85` to show more shoulders.
- **"No face found"?** Try a more front-facing photo, or give the face position yourself: `--face X Y SIZE` (the face centre and width in pixels, read from any image editor).
- **Fine-tuning:** the `.txt` files are plain text, so you can hand-edit characters afterwards.
- **Your photo stays private:** it's never uploaded. `.gitignore` ignores image files, and GitHub Actions only needs the `.txt` files.

The script picks characters to match each patch of your photo's *shape*, in the same hollow style as the reference: in light mode, hair and beard are dense and skin is hollow; in dark mode it's inverted. It looks best with the Consolas font installed, which ships with Windows and is what GitHub uses to show the card there.

## 4. Add the `ACCESS_TOKEN` secret (for the stats)

The stats (repos, stars, followers, commits, lines of code) come from the GitHub API, which needs a token.

1. Go to **GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token (classic)**.
2. Name it something like `profile-readme`, set **Expiration** to what you're comfortable with, and tick these scopes:
   - `repo`: counts lines of code in your private repos too. Tick only `public_repo` if you want public repos only.
   - `read:user`: reads your follower count.
3. Generate and copy the token.
4. In your profile repo: **Settings → Secrets and variables → Actions → New repository secret**. Name it `ACCESS_TOKEN`, paste the token, and save.

Without the token the card still works and your age still updates daily, but the stats stay at 0.

## 5. Push and check

```sh
git add -A
git commit -m "My profile card"
git push
```

Open the **Actions** tab and watch **README build** run. It takes a minute or two, longer the first time because it counts every commit. When it's green, the bot commits the new SVGs and your profile at `https://github.com/<your-username>` shows the card.

To run it again without pushing, use **Actions → README build → Run workflow**.

Then delete the "Make your own" section from your `README.md`.

## How it stays up to date

- **Schedule:** the workflow runs on every push and every day at 04:00 UTC. GitHub can delay scheduled runs by a few minutes up to half an hour.
- **Age:** your age is calculated in UTC, so it can be a day behind your local date until the daily run.
- **Inactive repos:** GitHub pauses scheduled workflows in repos with no activity for 60 days. The bot's daily commit counts as activity, so this normally doesn't happen. If it does, re-enable the workflow in the Actions tab.
- **Lines of code:** counts additions and deletions in commits *you* authored on each repo's default branch, across repos you own, collaborate on, or contribute to through an organization. `cache/` remembers the counts, so only repos with new commits are re-counted.
- **Deleted repos:** to keep their stats, add their lines to `cache/repository_archive.txt` in the same format as the cache file.

## Running locally

```sh
pip install -r cache/requirements.txt
python today.py                                          # re-renders with the last known stats
ACCESS_TOKEN=ghp_xxx USER_NAME=octocat python today.py   # with live stats (bash)
```

Open `dark_mode.svg` or `light_mode.svg` in a browser to preview.
