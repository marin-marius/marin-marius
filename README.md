<picture>
  <source media="(prefers-color-scheme: dark)" srcset="dark_mode.svg">
  <img alt="neofetch-style GitHub profile card" src="light_mode.svg">
</picture>

<!-- ===================== Delete everything below this line once your card is set up ===================== -->

## Make your own

A GitHub profile README that looks like `neofetch` output: an ASCII portrait made from **your own photo**, your details, and live GitHub stats (repos, stars, followers, commits, lines of code). It updates itself every day and switches between dark and light mode with GitHub's theme.

1. Click **Use this template** → **Create a new repository**. Name it **exactly your GitHub username** (that's what makes GitHub show it on your profile) and make it **public**.
2. Edit [`config.yml`](config.yml): your handle, birthday and info lines. No Python needed.
3. Make your portrait from a photo: `python tools/ascii_portrait.py your_photo.jpg --preview preview.png`, then commit the two files in `assets/`.
4. Add a repository secret called `ACCESS_TOKEN` with a GitHub token, so the stats can be counted.
5. Delete this section of the README, push, and you're done.

**Full step-by-step guide: [docs/SETUP.md](docs/SETUP.md)**

### What's inside

| File | What it does |
| --- | --- |
| `config.yml` | Everything the card says. Edit this. |
| `today.py` | Builds `dark_mode.svg` and `light_mode.svg`, fetches your stats from the GitHub API. |
| `tools/ascii_portrait.py` | Turns a photo into the two hollow ASCII portraits in `assets/`. Finds your face and removes the background automatically. |
| `.github/workflows/build.yaml` | Rebuilds the card on every push and every day at 04:00 UTC. |
| `cache/` | Lines-of-code cache, so daily runs only re-count repos that changed. |

### Credits

The design is inspired by [Andrew6rant's profile README](https://github.com/Andrew6rant/Andrew6rant). Template by [@kunwarfaiq](https://github.com/kunwarfaiq).
