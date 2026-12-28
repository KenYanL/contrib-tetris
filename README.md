# contrib-tetris

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/KenYanL/contrib-tetris/main/demo/tetris-contrib-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/KenYanL/contrib-tetris/main/demo/tetris-contrib.svg" />
  <img alt="Demo contribution graph assembling from Tetris bricks" src="https://raw.githubusercontent.com/KenYanL/contrib-tetris/main/demo/tetris-contrib.svg" />
</picture>

A demo with randomly generated contributions, rebuilt by falling bricks.

*Reusable GitHub Action that renders a contribution graph as falling Tetris and LEGO bricks and writes one animated light SVG and one animated dark SVG.*

Contribution Brickfall (formerly Contribution Tetris) is a reusable GitHub Action that draws a contribution graph as falling Tetris bricks with LEGO studs. Pieces drop in and lock on the days they belong to, so the resting frame is the real calendar. Light and dark are separate animated SVGs, pure SVG and CSS, about 50KB each, with no extra packages.

That preview is this HTML:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/KenYanL/contrib-tetris/main/demo/tetris-contrib-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/KenYanL/contrib-tetris/main/demo/tetris-contrib.svg" />
  <img alt="Demo contribution graph assembling from Tetris bricks" src="https://raw.githubusercontent.com/KenYanL/contrib-tetris/main/demo/tetris-contrib.svg" />
</picture>
```

Those files are committed in `demo/`. `scripts/make_demo.py` rebuilds them from a fixed random seed. `sample/` is a pinned copy of KenYanL's calendar for 2025-10-12 through 2026-10-17 (168 contributions).

See [CHANGELOG.md](CHANGELOG.md) for the history of this action.

## Use it

```yaml
name: Generate contribution tetris

on:
  schedule:
    - cron: "41 7 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  generate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: KenYanL/contrib-tetris@v1
        with:
          github_user_name: ${{ github.repository_owner }}
          svg_light_path: dist/tetris-contrib.svg
          svg_dark_path: dist/tetris-contrib-dark.svg
          # calendar_json: path/to/contributions.json  # optional; skip the API and render a saved calendar
          # token: ${{ secrets.GITHUB_TOKEN }}  # optional; defaults to the workflow token; unused with calendar_json
          # seed: "1"                            # optional; omit for the stable pack
          # speed: "1.0"                         # optional; 2 plays twice as fast, 0.5 at half speed
          # palette: default                     # optional; halloween, christmas, newyear, valentine, lunarnewyear, midautumn, thanksgiving, or auto

      - name: Publish SVGs to the output branch
        uses: crazy-max/ghaction-github-pages@v5
        with:
          target_branch: output
          build_dir: dist
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

Put this in the profile README. Swap in the repository that owns the `output` branch:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/YOUR_USERNAME/YOUR_USERNAME/output/tetris-contrib-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/YOUR_USERNAME/YOUR_USERNAME/output/tetris-contrib.svg" />
  <img alt="Contribution graph assembling from Tetris bricks" src="https://raw.githubusercontent.com/YOUR_USERNAME/YOUR_USERNAME/output/tetris-contrib.svg" />
</picture>
```

The public contribution calendar is readable with the default workflow token. To render a saved calendar JSON instead (and skip the API), set `calendar_json` to a workspace-relative `.json` path such as `demo/contributions.json`.

### Inputs

| Input | Required | Default | Description |
| --- | --- | --- | --- |
| `github_user_name` | yes | | GitHub login whose calendar is drawn. When `calendar_json` is set, this still overrides the username label in that JSON. |
| `calendar_json` | no | | Workspace-relative path to a saved contribution calendar JSON (same shape as `sample/contributions.json` / `demo/contributions.json`). When set, the action reads that file instead of calling the GitHub API, so `token` is unused. Must not be empty, must not contain `..`, and must end in `.json`. Omit to fetch the live calendar for `github_user_name`. |
| `svg_light_path` | no | `dist/tetris-contrib.svg` | Where to write the light SVG. |
| `svg_dark_path` | no | `dist/tetris-contrib-dark.svg` | Where to write the dark SVG. |
| `token` | no | workflow token | Token for the GraphQL contribution query. Unused when `calendar_json` is set. |
| `seed` | no | `0` | Same seed, same bricks. `0` is the stable pack. |
| `speed` | no | `1.0` | Animation speed. `1` is the normal pace. `2` plays twice as fast and `0.5` plays at half speed. The bricks stay the same. |
| `palette` | no | `default` | Contribution colors for both SVGs. `default` is the usual green graph. `halloween` uses GitHub's Halloween colors. `christmas` uses [Coolors' most popular Christmas palette](https://coolors.co/palettes/popular/christmas). `newyear` uses [Color Hunt's gold gradient palette](https://colorhunt.co/palette/f9e6a8f2a900cc6f004d2a00). `valentine` uses [SchemeColor's Valentine's Hearts palette](https://www.schemecolor.com/valentines-hearts.php). `lunarnewyear` uses [SchemeColor's Chinese Gold & Red palette](https://www.schemecolor.com/chinese-gold-red.php). `midautumn` uses [ColorsWall's Mooncake egg yolk autumn lantern festival palette](https://colorswall.com/palette/85955). `thanksgiving` uses [SchemeColor's Thanksgiving Color Scheme](https://www.schemecolor.com/thanksgiving-color-palette.php). `auto` uses Halloween on 31 October, Christmas on 24-25 December, New Year's Day on 1 January, Valentine's Day on 14 February, Lunar New Year on the festival day and the two following days for 2026-2035, Mid-Autumn Festival on the festival day and the two following days for 2026-2035, US Thanksgiving on the fourth Thursday of November, and green every other day. Each of those days is the calendar day in the `timezone` input (UTC by default). When a Chinese traditional festival and a Western holiday share a day, `auto` starts on the Chinese palette and fades into the Western one (14 February 2029 fades from `lunarnewyear` to `valentine`). `lunarnewyear>valentine` paints that fade on any day. A year outside those tables stays green. 1 January stays `newyear`. |
| `snow` | no | `auto` | Pure CSS snowfall on both SVGs. `auto` adds falling snow only when the `christmas` palette is painted, including `palette: auto` on 24-25 December. `on` adds it with every palette, and `off` never adds it. Flakes are `#f4f7fb` on the dark SVG and `#9bb6d6` on the light SVG. The snow is the same on every run, uses no JavaScript, and is hidden when the viewer asks for reduced motion. |
| `timezone` | no | `UTC` | IANA timezone name whose calendar day `palette: auto` follows, for example `America/Chicago`. The default `UTC` keeps the previous behavior. Only the holiday day changes; the contribution calendar is still read as usual. An unknown or empty name fails before any SVG is written. |

Invalid values fail the step before any SVG is written. The message names the input and a valid example: a GitHub login, an optional workspace-relative `.json` calendar path such as `sample/contributions.json`, two different workspace-relative `.svg` paths, a non-empty token when fetching live, a `seed` from -2147483648 to 2147483647, a positive `speed` such as `1`, `2`, or `0.5`, and a `palette` of `default`, `halloween`, `christmas`, `newyear`, `valentine`, `lunarnewyear`, `midautumn`, `thanksgiving`, `auto`, or a fade such as `lunarnewyear>valentine`, and a `snow` of `auto`, `on`, or `off`.

### Outputs

| Output | Description |
| --- | --- |
| `svg_light_path` | Path of the light SVG that was written. |
| `svg_dark_path` | Path of the dark SVG that was written. |

## FAQ

### How do I show it on a profile README?

Paste the `<picture>` block from [Use it](#use-it) into the README of the repository that publishes the SVGs. For a GitHub profile, that repository is `YOUR_USERNAME/YOUR_USERNAME`. The first `<source>` is the dark SVG (`prefers-color-scheme: dark`), the second is the light SVG, and the `<img>` is the light file. Those URLs load the files from the `output` branch: `https://raw.githubusercontent.com/OWNER/REPO/output/tetris-contrib.svg` and `tetris-contrib-dark.svg`.

### Which branch do the SVGs get published to, and why?

The action writes both files in the job workspace. The defaults are `dist/tetris-contrib.svg` and `dist/tetris-contrib-dark.svg`. The example workflow then publishes the `dist/` directory to a branch named `output` with `crazy-max/ghaction-github-pages`, so those SVGs sit at the root of that branch and the raw URLs above resolve. `main` stays the action source. This repo's [`.github/workflows/tetris.yml`](.github/workflows/tetris.yml) publishes the seeded `demo/` calendar (via `calendar_json: demo/contributions.json`) to `output` on the daily schedule, on `workflow_dispatch`, and on pushes to `main`. It does not fetch or publish anyone's live contribution graph. Pull requests run the test job only.

### How often does it update, and how do I change the schedule?

The schedule is the workflow's cron. The example and this repo both use `41 7 * * *` (07:41 UTC every day). Both also set `workflow_dispatch`, so the workflow can be run from the Actions tab. Change that cron to change how often the SVGs are regenerated.

### What token and permissions does it need?

`token` defaults to the calling workflow's `GITHUB_TOKEN` (`${{ github.token }}`). When `calendar_json` is omitted, the action sends that token as a bearer token to `https://api.github.com/graphql` and reads that login's contribution calendar. The public calendar is readable with that default token. An empty token fails the step when fetching live. When `calendar_json` is set, the action reads that JSON file instead and does not use `token`. Publishing the `output` branch needs `contents: write` on the job that pushes. The example sets that at the workflow level. This repo's workflow leaves the default at `contents: read` and sets `contents: write` only on the publish job.

### Why is the name Contribution Brickfall when usage is `uses: KenYanL/contrib-tetris@v1`?

`name: Contribution Brickfall` in [`action.yml`](action.yml) is the display name. The action was formerly Contribution Tetris. `uses:` selects the repository and the ref, which are still `KenYanL/contrib-tetris` and `v1`, so the workflow line stays `uses: KenYanL/contrib-tetris@v1`.

### How big are the files, and does it install anything?

The action installs nothing. It runs `generate.py` with Python 3.10 or newer from the standard library, which `ubuntu-latest` already has. Each result is pure SVG and CSS (no `<script>`). The pinned sample in `sample/` is 45,354 bytes (light) and 45,357 bytes (dark). `generate.py` prints the byte size of each file as it writes it.

### What happens with an empty or very small calendar?

Days with no activity are still drawn. Level 0 is a flat square with no stud, and the caption is the real total: `0 contributions in the last year`, or `1 contribution in the last year` when the total is 1. If the API returns no days, the action fails with `no contribution days returned for <login>`. An unknown login fails with `GitHub user '<login>' was not found`. A rejected token or a network error fails with the GitHub error. In each of those cases the step prints that reason and writes no SVG. The board is 7 rows by the weeks in the profile window (53 in the pinned sample), and every cell is covered. When `7 × weeks` is not divisible by 4, the leftover cells are a tromino, a domino, or a single brick. The pinned 53-week sample leaves 3 such cells.

## How it is drawn

The profile grid is 7 rows by about 53 weeks. Those cells are packed into I, O, T, S, Z, L, and J tetrominoes, rotations included. `7 × columns` is not always divisible by 4, so the remainder becomes a tromino, domino, or single brick. Each cell keeps that day's contribution level. Days with activity get a stud and a bevel; empty days stay flat squares. One CSS animation drops the pieces. If animation is disabled, the finished graph remains.

Colors follow the contribution graph shipped on github.com. The default palette is Primer `--contribution-default-bgColor-0` through `-4`: light `#eff2f5 #aceebb #4ac26b #2da44e #116329`, dark `#151b23 #033a16 #196c2e #2ea043 #56d364`.

`palette: halloween` (CLI: `--palette halloween`) paints both SVGs with Primer `--contribution-halloween-bgColor-1` through `-4` from [@primer/primitives](https://github.com/primer/primitives) 11.10.0 (`dist/css/functional/themes/light.css` and `dark.css`). Level 0 keeps `--contribution-default-bgColor-0`, because the Halloween tokens start at level 1. Light `#eff2f5 #f0db3d #ffd642 #f68c41 #1f2328`, dark `#151b23 #fac68f #c46212 #984b10 #e3d04f`. On the dark graph that is pale peach, orange, burnt orange, then yellow.

`palette: christmas` (CLI: `--palette christmas`) paints both SVGs from [Coolors' most popular Christmas palette](https://coolors.co/palettes/popular/christmas) (`386641`, `6a994e`, `a7c957`, `f2e8cf`, `bc4749`). The cream `#f2e8cf` is dropped. Level 0 again keeps `--contribution-default-bgColor-0`, so empty cells stay the neutral GitHub background and the graph stays readable. The other four colors are ordered by contrast against that background. Light `#eff2f5 #a7c957 #6a994e #bc4749 #386641`, dark `#151b23 #386641 #bc4749 #6a994e #a7c957`.

`palette: newyear` (CLI: `--palette newyear`) paints both SVGs from [Color Hunt's gold gradient palette](https://colorhunt.co/palette/f9e6a8f2a900cc6f004d2a00) (`#f9e6a8`, `#f2a900`, `#cc6f00`, `#4d2a00`). Level 0 again keeps `--contribution-default-bgColor-0`, so empty cells stay the neutral GitHub background and the graph stays readable. The other four colors are ordered by contrast against that background. Light `#eff2f5 #f9e6a8 #f2a900 #cc6f00 #4d2a00`, dark `#151b23 #4d2a00 #cc6f00 #f2a900 #f9e6a8`.

`palette: valentine` (CLI: `--palette valentine`) paints both SVGs from [SchemeColor's Valentine's Hearts palette](https://www.schemecolor.com/valentines-hearts.php) (`#f7aee8`, `#fd647c`, `#f6383a`, `#d81a37`). Level 0 again keeps `--contribution-default-bgColor-0`, so empty cells stay the neutral GitHub background and the graph stays readable. The four source colors are used exactly, lightest to darkest. Light `#eff2f5 #f7aee8 #fd647c #f6383a #d81a37`, dark `#151b23 #d81a37 #f6383a #fd647c #f7aee8`.

`palette: lunarnewyear` (CLI: `--palette lunarnewyear`) paints both SVGs from [SchemeColor's Chinese Gold & Red palette](https://www.schemecolor.com/chinese-gold-red.php) (`#960316`, `#ebc862`, `#e4b034`, `#ca9d08`, `#c50100`, `#830010`). Scarlett `#960316` and Chinese Gold `#ca9d08` are dropped as near-duplicates. Level 0 again keeps `--contribution-default-bgColor-0`, so empty cells stay the neutral GitHub background and the graph stays readable. The other four colors run from lightest to darkest. Light `#eff2f5 #ebc862 #e4b034 #c50100 #830010`, dark `#151b23 #830010 #c50100 #e4b034 #ebc862`.

`palette: midautumn` (CLI: `--palette midautumn`) paints both SVGs from [ColorsWall's Mooncake egg yolk autumn lantern festival palette](https://colorswall.com/palette/85955) (`#fca454`, `#eb710f`, `#ce5704`, `#a57547`, `#964802`, `#946444`). `#ce5704` and `#946444` are dropped. Level 0 again keeps `--contribution-default-bgColor-0`, so empty cells stay the neutral GitHub background and the graph stays readable. The other four colors run from lightest to darkest. Light `#eff2f5 #fca454 #eb710f #a57547 #964802`, dark `#151b23 #964802 #a57547 #eb710f #fca454`.

`palette: thanksgiving` (CLI: `--palette thanksgiving`) paints both SVGs from [SchemeColor's Thanksgiving Color Scheme](https://www.schemecolor.com/thanksgiving-color-palette.php) (`#5a391e`, `#b78c55`, `#f9f1d9`, `#808834`, `#b95328`, `#dc6d27`). `#f9f1d9` and `#808834` are dropped. Level 0 again keeps `--contribution-default-bgColor-0`, so empty cells stay the neutral GitHub background and the graph stays readable. The other four colors run from lightest to darkest. Light `#eff2f5 #b78c55 #dc6d27 #b95328 #5a391e`, dark `#151b23 #5a391e #b95328 #dc6d27 #b78c55`. `auto` uses these colors on US Thanksgiving, the fourth Thursday of November (UTC), which is always 22-28 November (26 November 2026, 25 November 2027). That day does not share a date with Halloween, Christmas, New Year, Valentine's Day, Lunar New Year, or Mid-Autumn Festival.

`snow: auto` (CLI: `--snow auto`, the default) adds a light snowfall to both SVGs when the `christmas` palette is painted, so `palette: auto` snows on 24 and 25 December. The snow is a pure CSS animation of small flakes in three layers, with no JavaScript. `snow: on` (`--snow on`) adds the same snowfall with every palette, and `snow: off` (`--snow off`) never adds it. Flakes are pale `#f4f7fb` on the dark SVG. The light SVG has a near-white background, so its flakes are a cool slate `#9bb6d6` that stays visible there. The flakes come from a fixed seed, so the same calendar always gets the same snow. When the viewer asks for reduced motion, the snow is hidden and the graph is unchanged.

`palette: auto` (CLI: `--palette auto`) uses the Halloween colors on 31 October, the Christmas colors on 24 and 25 December, the New Year colors on 1 January, the Valentine colors on 14 February, the Lunar New Year colors on the festival day and the two following days, the Mid-Autumn colors on that festival day and the two following days, the Thanksgiving colors on US Thanksgiving (the fourth Thursday of November), and the default green palette on every other date, including 31 December and 2 January. When a Chinese traditional festival and a Western holiday share a day, `auto` starts on the Chinese palette and then the Chinese colors crumble into ash, sweeping left to right one week column at a time, revealing the Western palette underneath, so both holidays are visible in one loop. 14 February 2029 falls inside the Lunar New Year window, so that day fades from `lunarnewyear` to `valentine`. 14 February in other years, including 2032 (the day after that year's 11-13 February window), stays the Valentine palette with no fade. Mid-Autumn in 2026-2035 does not share a day with a Western holiday in the catalog. 1 January stays the New Year palette. `palette: lunarnewyear>valentine` (CLI: `--palette 'lunarnewyear>valentine'`, quoted so the shell does not read `>` as a redirect) paints that same fade on any day. Lunar New Year and Mid-Autumn Festival do not fall on the same Gregorian day each year, so those days come from fixed tables of dates for 2026-2035. Lunar New Year dates are the first day of the first lunar month in the [Hong Kong Observatory Gregorian-Lunar conversion tables](https://www.hko.gov.hk/en/gts/time/conversion.htm): 2026-02-17, 2027-02-06, 2028-01-26, 2029-02-13, 2030-02-03, 2031-01-23, 2032-02-11, 2033-01-31, 2034-02-19, and 2035-02-08. Mid-Autumn Festival dates are the 15th day of the 8th lunar month in the same tables (also listed by [Wikipedia](https://en.wikipedia.org/wiki/Mid-Autumn_Festival) and [timeanddate](https://www.timeanddate.com/holidays/china/mid-autumn-festival)): 2026-09-25, 2027-09-15, 2028-10-03, 2029-09-22, 2030-09-12, 2031-10-01, 2032-09-19, 2033-09-08, 2034-09-27, and 2035-09-16. Both festivals use a three-day window: the tabulated day and the next two (17-19 February 2026, 25-27 September 2026, and 31 January through 2 February 2033 when Lunar New Year is on 31 January). A year that is not in the table, such as 2025 or 2036, stays on the green graph for those festivals. Every one of these days is the calendar day in the `timezone` input (UTC by default), so with `timezone: America/Chicago` a holiday starts and ends at midnight Chicago time. For the two festivals that day is the Gregorian date in the Observatory table. Omit `palette` to keep the green graph on every day, including those holidays.

## Develop

No third-party packages. Python 3.10 or newer.

```bash
python3 -m unittest test_brickfall.py
python3 generate.py --input sample/contributions.json --out dist
python3 generate.py --username KenYanL --token "$GITHUB_TOKEN" --out dist
python3 generate.py --input sample/contributions.json --out dist --palette halloween
python3 generate.py --input sample/contributions.json --out dist --palette christmas
python3 generate.py --input sample/contributions.json --out dist --palette newyear
python3 generate.py --input sample/contributions.json --out dist --palette lunarnewyear
python3 generate.py --input sample/contributions.json --out dist --palette midautumn
python3 generate.py --input sample/contributions.json --out dist --palette thanksgiving
python3 generate.py --input sample/contributions.json --out dist --palette valentine
python3 generate.py --input sample/contributions.json --out dist --palette 'lunarnewyear>valentine'
python3 generate.py --input sample/contributions.json --out dist --palette auto
python3 generate.py --input sample/contributions.json --out dist --palette auto --palette-date 2029-02-14
```

`--palette` is the same choice as the action's `palette` input. `auto` reads today's date in the `timezone` when the process starts (UTC unless `--timezone` or the `timezone` input says otherwise). Halloween is 31 October. Christmas is 24 and 25 December. New Year's Day is 1 January. Valentine's Day is 14 February. Lunar New Year and Mid-Autumn Festival are the tabulated date and the two following days, for 2026-2035 only. Thanksgiving is the fourth Thursday of November. When a Chinese festival and a Western holiday coincide, the graph starts in the Chinese festival colors and, left to right, those bricks crumble into ash to reveal the Western holiday colors. `lunarnewyear>valentine` paints that fade on any day. Quote a fade value on the command line (`--palette 'lunarnewyear>valentine'`); unquoted, the shell treats `>` as a redirect, renders plain `lunarnewyear`, and writes an empty file named `valentine`.

`--timezone NAME` (CLI: `--timezone`, action input `timezone`) chooses the IANA timezone whose calendar day `palette: auto` follows, for example `--timezone America/Chicago`. The default is `UTC`. With `America/Chicago`, the holiday changes at midnight Chicago time instead of midnight UTC: at 2026-12-24 03:00 UTC it is still 23 December in Chicago, so `auto` stays green, and at 2026-12-26 03:00 UTC it is still 25 December in Chicago, so `auto` is still `christmas`. `--palette-date` is used as written and is not shifted by the timezone. An unknown or empty name fails before any SVG is written.

`--palette-date YYYY-MM-DD` (CLI only) makes `auto` pick colors as if the date were that day, ignoring `timezone`, so a holiday can be previewed before it arrives. `--palette auto --palette-date 2029-02-14` shows the Lunar New Year to Valentine fade. Only the colors change: the calendar is still read from `--input` or fetched for today.

`.github/workflows/tetris.yml` runs the tests on every push and pull request. On a daily cron (`41 7 * * *`), on `workflow_dispatch`, and on pushes to `main`, it renders the seeded `demo/contributions.json` calendar (username label `demo`) and writes:

- `tetris-contrib.svg`
- `tetris-contrib-dark.svg`

to the `output` branch only. It does not fetch a live contribution calendar.

## Prior art & credits

Similar projects exist. None of their code is copied or wrapped. This generator was written for this repo.

| Project | License | What it does | How this differs |
| --- | --- | --- | --- |
| [debba/gh-contributions-tetris-gif-maker](https://github.com/debba/gh-contributions-tetris-gif-maker) | MIT | Single 1×1 cells fall down each column into place. GIF only, Python/Pillow. | Whole tetrominoes (with smaller leftovers) lock into the real 7×53 grid. Pure SVG/CSS, light and dark. |
| [leereilly/contribution-graph-art](https://github.com/leereilly/contribution-graph-art) | none | Tetrominoes fall through the graph as decoration. They do not build it. | Pieces land on the exact cells of the contribution calendar and stay there until the loop resets. |
| [JuhaP2/contribution-tetris](https://github.com/JuhaP2/contribution-tetris) | MIT | A bot plays a real game on a 10×20 board. | The board is the contribution grid, not a separate Tetris well. |
| [arndom/github-contribution-tetris](https://github.com/arndom/github-contribution-tetris) | MIT, archived | Splits a graph into tetrominoes for a game you play in the browser. | The split is automatic and played back as a README SVG. No game loop to play. |
| [Sur1ive/contribution-fx](https://github.com/Sur1ive/contribution-fx) | MIT | Gravity, plus other effects: cells drop to the bottom of the column and float back. | Cells do not pile up at the bottom. Each brick locks in its real week and weekday. |

The idea that a contribution grid can be shown as falling blocks is shared with those projects. The packer, the LEGO studs, the SVG timeline, and the workflow are separate.

## License

[MIT](LICENSE). Copyright (c) 2026 KenYanL.
