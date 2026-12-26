#!/usr/bin/env python3
"""Generate falling-brick contribution SVGs.

Examples:
  python3 generate.py --username KenYanL --token "$GITHUB_TOKEN" --out dist
  python3 generate.py --input sample/contributions.json --out dist
  python3 generate.py --username KenYanL --token "$GITHUB_TOKEN" \\
      --light dist/tetris-contrib.svg --dark dist/tetris-contrib-dark.svg --seed 1
  python3 generate.py --input sample/contributions.json --out dist --palette halloween
  python3 generate.py --input sample/contributions.json --out dist --palette christmas
  python3 generate.py --input sample/contributions.json --out dist --palette newyear
  python3 generate.py --input sample/contributions.json --out dist --palette lunarnewyear
  python3 generate.py --input sample/contributions.json --out dist --palette midautumn
  python3 generate.py --input sample/contributions.json --out dist --palette thanksgiving
  python3 generate.py --input sample/contributions.json --out dist --palette valentine
  python3 generate.py --input sample/contributions.json --out dist --palette 'lunarnewyear>valentine'
  python3 generate.py --input sample/contributions.json --out dist --palette auto
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brickfall import (  # noqa: E402
    PALETTE_NAMES,
    PALETTE_TABLES,
    CalendarParseError,
    GraphQLError,
    calendar_from_json,
    calendar_to_json,
    coverage_errors,
    fetch_calendar,
    palette_cli_help,
    palette_hint,
    parse_snow,
    today_in_timezone,
    pieces_for_calendar,
    render_svg,
    resolve_palette,
)

# Inclusive. 0 is the stable pack; any other value in range only reorders equal choices.
SEED_MIN = -2_147_483_648
SEED_MAX = 2_147_483_647

# GitHub login: 1-39 letters, digits, or single hyphens, not starting or ending with a hyphen.
_USERNAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
_USERNAME_HINT = (
    "a GitHub login of 1-39 letters, digits, or single hyphens, "
    "not starting or ending with a hyphen (for example octocat)"
)


class InputError(ValueError):
    """An action input or CLI flag is missing or not usable."""


def fail(message: str) -> int:
    print(f"contrib-tetris: {message}", file=sys.stderr)
    return 1


def parse_seed(raw: object) -> int:
    """Return a packing seed, or raise InputError naming seed and the valid range."""
    if isinstance(raw, bool) or not isinstance(raw, (int, str)):
        raise InputError(
            f"seed (--seed) is {raw!r}, which is not an integer from {SEED_MIN} to {SEED_MAX}. "
            "Use 0 for the stable pack, or another integer in that range."
        )
    if isinstance(raw, str):
        try:
            value = int(raw.strip())
        except ValueError:
            raise InputError(
                f"seed (--seed) is {raw!r}, which is not an integer from {SEED_MIN} to {SEED_MAX}. "
                "Use 0 for the stable pack, or another integer in that range."
            ) from None
    else:
        value = raw
    if value < SEED_MIN or value > SEED_MAX:
        raise InputError(
            f"seed (--seed) is {value}, which is outside {SEED_MIN} to {SEED_MAX}. "
            "Use 0 for the stable pack, or another integer in that range."
        )
    return value


def parse_palette(raw: object) -> str:
    """Return a palette name, or raise InputError naming palette.

    Concrete names and ``auto`` match ``PALETTE_NAMES``. ``auto`` follows
    ``PALETTE_CATALOG`` (UTC month-days and year-specific dates); every other
    day stays on default. A fade such as ``lunarnewyear>valentine`` is also
    accepted. The rejection sentence comes from ``palette_hint``.
    """
    hint = palette_hint()
    if not isinstance(raw, str):
        raise InputError(f"palette (--palette) is {raw!r}, which is not a known palette. {hint}")
    value = raw.strip().lower()
    if ">" in value:
        start, end = (part.strip() for part in value.split(">", 1))
        if start in PALETTE_TABLES and end in PALETTE_TABLES and start != end:
            return f"{start}>{end}"
        raise InputError(f"palette (--palette) is {raw!r}, which is not a known palette. {hint}")
    if value not in PALETTE_NAMES:
        raise InputError(f"palette (--palette) is {raw!r}, which is not a known palette. {hint}")
    return value


def parse_speed(raw: object) -> float:
    """Return a positive animation multiplier, or raise InputError naming speed.

    1 keeps the normal pace. 2 plays twice as fast and 0.5 plays at half speed.
    """
    hint = "Use 1 for the normal pace, 2 to play twice as fast, or 0.5 to play at half speed."
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        raise InputError(f"speed (--speed) is {raw!r}, which is not a positive number. {hint}")
    if isinstance(raw, str):
        try:
            value = float(raw.strip())
        except ValueError:
            raise InputError(
                f"speed (--speed) is {raw!r}, which is not a positive number. {hint}"
            ) from None
    else:
        value = float(raw)
    if not math.isfinite(value) or value <= 0:
        raise InputError(f"speed (--speed) is {raw!r}, which is not a positive number. {hint}")
    return value


def parse_palette_date(raw: object) -> date:
    """Return the calendar day ``auto`` should pick colors for, or raise InputError.

    Only ``YYYY-MM-DD`` is accepted, so a holiday can be previewed on any day.
    The day is used as written; ``--timezone`` does not shift it.
    """
    hint = "Use a calendar day written YYYY-MM-DD, for example 2029-02-14."
    if not isinstance(raw, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw.strip()):
        raise InputError(f"--palette-date is {raw!r}, which is not a YYYY-MM-DD date. {hint}")
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        raise InputError(f"--palette-date is {raw!r}, which is not a real calendar day. {hint}") from None


def checked_username(username: str | None, *, required: bool) -> str | None:
    """Return a usable login, or None when an optional override was omitted."""
    if username is None or username == "":
        if required:
            raise InputError(
                f"github_user_name (--username) is empty. Set it to {_USERNAME_HINT}."
            )
        return None
    if _USERNAME.fullmatch(username) is None:
        raise InputError(
            f"github_user_name (--username) is {username!r}, which is not a GitHub login. "
            f"Use {_USERNAME_HINT}."
        )
    return username


def _relative_paths_required() -> bool:
    # action.yml sets this so SVG and calendar JSON paths stay inside the
    # workspace. The CLI leaves it unset and still accepts absolute paths.
    return os.environ.get("TETRIS_REQUIRE_RELATIVE") == "1"


def validate_output_path(raw: str, name: str, *, example: str, relative: bool) -> Path:
    """Return the SVG path to write, or raise InputError naming that input."""
    if raw.strip() == "":
        raise InputError(f"{name} is empty. Pass a file path ending in .svg, for example {example}.")
    if raw != raw.strip() or any(ord(char) < 32 or ord(char) == 127 for char in raw):
        raise InputError(
            f"{name} is {raw!r}, which is not a valid file path. "
            "Pass a file path ending in .svg with no leading or trailing whitespace "
            f"and no control characters, for example {example}."
        )
    if raw.endswith(("/", "\\")):
        raise InputError(
            f"{name} is {raw!r}, which points at a directory. "
            f"Pass a file path ending in .svg, for example {example}."
        )
    path = Path(raw)
    if any(part == ".." for part in path.parts):
        raise InputError(
            f"{name} is {raw!r}, which must not contain '..'. "
            f"Pass a file path ending in .svg, for example {example}."
        )
    if path.suffix.lower() != ".svg":
        raise InputError(
            f"{name} is {raw!r}, which must be a file path ending in .svg, for example {example}."
        )
    if relative and path.is_absolute():
        raise InputError(
            f"{name} is {raw!r}, which must be relative to the workspace, not an absolute path. "
            f"Pass a file path ending in .svg, for example {example}."
        )
    return path


def validate_input_path(raw: str, name: str, *, example: str, relative: bool) -> Path:
    """Return the calendar JSON path to read, or raise InputError naming that input."""
    if raw.strip() == "":
        raise InputError(f"{name} is empty. Pass a file path ending in .json, for example {example}.")
    if raw != raw.strip() or any(ord(char) < 32 or ord(char) == 127 for char in raw):
        raise InputError(
            f"{name} is {raw!r}, which is not a valid file path. "
            "Pass a file path ending in .json with no leading or trailing whitespace "
            f"and no control characters, for example {example}."
        )
    if raw.endswith(("/", "\\")):
        raise InputError(
            f"{name} is {raw!r}, which points at a directory. "
            f"Pass a file path ending in .json, for example {example}."
        )
    path = Path(raw)
    if any(part == ".." for part in path.parts):
        raise InputError(
            f"{name} is {raw!r}, which must not contain '..'. "
            f"Pass a file path ending in .json, for example {example}."
        )
    if path.suffix.lower() != ".json":
        raise InputError(
            f"{name} is {raw!r}, which must be a file path ending in .json, for example {example}."
        )
    if relative and path.is_absolute():
        raise InputError(
            f"{name} is {raw!r}, which must be relative to the workspace, not an absolute path. "
            f"Pass a file path ending in .json, for example {example}."
        )
    return path


def _same_output(left: Path, right: Path) -> bool:
    def key(path: Path) -> tuple[str, ...]:
        return tuple(part for part in path.parts if part != ".")

    return key(left) == key(right)


def _blocking_file(path: Path) -> Path | None:
    """Return an existing file that stops ``path`` from being created.

    Ancestors that do not exist yet are walked. An existing directory does
    not block its children. ``path`` itself is not inspected.
    """
    current = path.parent
    seen: set[Path] = set()
    while current not in seen:
        seen.add(current)
        if current.exists():
            if current.is_dir():
                return None
            return current
        if current.parent == current:
            return None
        current = current.parent
    return None


def _ensure_directory(path: Path) -> None:
    """``--out`` has to be a directory, whether or not it exists yet."""
    shown = str(path)
    if path.exists() and not path.is_dir():
        raise InputError(
            f"--out {shown!r} is a file, not a directory. "
            "Pass a directory, for example dist."
        )
    blocker = _blocking_file(path)
    if blocker is not None:
        raise InputError(
            f"--out {shown!r} cannot be created because {str(blocker)!r} is a file. "
            "Pass a directory, for example dist."
        )


def _ensure_writable_file(path: Path, *, label: str, hint: str) -> None:
    """A file output cannot be an existing directory or sit under a file."""
    shown = str(path)
    if path.is_dir():
        raise InputError(f"{label} is {shown!r}, which is a directory. {hint}")
    blocker = _blocking_file(path)
    if blocker is not None:
        raise InputError(
            f"{label} is {shown!r}, which cannot be written because {str(blocker)!r} is a file. {hint}"
        )


def _reject_dump_collision(dump: Path, out: Path | None, outputs: dict[str, Path]) -> None:
    """``--dump-json`` must not be the output directory or either SVG."""
    shown = str(dump)
    if out is not None and _same_output(dump, out):
        raise InputError(
            f"--dump-json {shown!r} is the same path as --out. "
            "--out is the directory the SVGs are written to. "
            "Pass a file inside it, for example dist/contributions.json."
        )
    for kind, path in outputs.items():
        if _same_output(dump, path):
            raise InputError(
                f"--dump-json {shown!r} is the same file as the {kind} SVG ({path}). "
                "Pass a different file, for example dist/contributions.json."
            )


def _checked_token(token: str | None) -> str:
    if token is None or token.strip() == "":
        raise InputError(
            "token (--token or $GITHUB_TOKEN) is empty. "
            "Pass a non-empty GitHub token that can read the contribution calendar. "
            "On the action, token defaults to the calling workflow's GITHUB_TOKEN."
        )
    if token != token.strip():
        raise InputError(
            "token (--token or $GITHUB_TOKEN) has leading or trailing whitespace. "
            "Pass a non-empty GitHub token with no spaces around it. "
            "On the action, token defaults to the calling workflow's GITHUB_TOKEN."
        )
    return token


def main(argv: list[str] | None = None, *, today: date | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a Tetris-style contribution calendar SVG.")
    parser.add_argument("--username", help="GitHub login whose calendar should be drawn")
    parser.add_argument("--token", help="GitHub token with access to the contribution calendar. Defaults to $GITHUB_TOKEN")
    parser.add_argument("--input", help="Read a previously saved contributions JSON instead of calling the API")
    parser.add_argument(
        "--dump-json",
        type=Path,
        help=(
            "Write the normalized calendar JSON (count and integer level) to this path. "
            "That file can be passed back to --input. "
            "It must be a file, and it must not be the --out directory or either SVG"
        ),
    )
    parser.add_argument("--out", type=Path, help="Directory for tetris-contrib.svg and tetris-contrib-dark.svg")
    parser.add_argument("--light", help="Write the light SVG to this path")
    parser.add_argument("--dark", help="Write the dark SVG to this path")
    parser.add_argument(
        "--seed",
        default="0",
        help=(
            "Packing seed. An integer from -2147483648 to 2147483647. "
            "0 is the stable default; any other integer in that range reorders equal tetromino choices"
        ),
    )
    parser.add_argument(
        "--speed",
        default="1.0",
        help=(
            "Animation speed as a positive multiplier. "
            "1 is the normal pace; 2 plays twice as fast and 0.5 plays at half speed. "
            "The bricks and the resting calendar stay the same"
        ),
    )
    parser.add_argument(
        "--palette",
        default="default",
        help=palette_cli_help(),
    )
    parser.add_argument(
        "--snow",
        default="auto",
        help=(
            "auto adds a pure CSS snowfall when the palette is christmas, "
            "on adds it with every palette, off never adds it. Default: auto."
        ),
    )
    parser.add_argument(
        "--palette-date",
        help=(
            "Pick the auto palette as if the date were this YYYY-MM-DD day, "
            "for example 2029-02-14 to preview the Lunar New Year to Valentine fade. "
            "Only the colors change; the calendar is still read or fetched as usual"
        ),
    )
    parser.add_argument(
        "--timezone",
        default="UTC",
        help=(
            "IANA timezone whose calendar day palette auto follows, "
            "for example America/Chicago. Default: UTC. "
            "--palette-date, when set, is used as written instead"
        ),
    )
    parser.add_argument(
        "--print-stats",
        action="store_true",
        help=(
            "Print the piece inventory and the palette actually used, "
            "for example palette=auto resolved=christmas palette_date=2026-12-25"
        ),
    )
    args = parser.parse_args(argv)

    try:
        seed = parse_seed(args.seed)
        speed = parse_speed(args.speed)
        palette_name = parse_palette(args.palette)
        day = today if today is not None else datetime.now(timezone.utc).date()
        try:
            # Only the auto palette day follows the timezone. The calendar
            # window above stays on the UTC day, as before.
            zone_day = today_in_timezone(args.timezone, label="timezone (--timezone)")
            if today is not None:
                # An explicit ``today`` (tests and callers) is the palette day as given.
                zone_day = today
        except ValueError as exc:
            raise InputError(str(exc)) from None
        palette_day = parse_palette_date(args.palette_date) if args.palette_date is not None else zone_day
        palette = resolve_palette(palette_name, palette_day)
        try:
            snow = parse_snow(args.snow)
        except ValueError as exc:
            raise InputError(str(exc)) from None
        relative = _relative_paths_required()
        used_out: Path | None = None
        if args.light is not None or args.dark is not None:
            if args.light is None or args.dark is None:
                raise InputError(
                    "svg_light_path (--light) and svg_dark_path (--dark) must both be set. "
                    "For example --light dist/tetris-contrib.svg --dark dist/tetris-contrib-dark.svg."
                )
            light = validate_output_path(
                args.light,
                "svg_light_path (--light)",
                example="dist/tetris-contrib.svg",
                relative=relative,
            )
            dark = validate_output_path(
                args.dark,
                "svg_dark_path (--dark)",
                example="dist/tetris-contrib-dark.svg",
                relative=relative,
            )
            if _same_output(light, dark):
                raise InputError(
                    "svg_light_path (--light) and svg_dark_path (--dark) point at the same file "
                    f"({args.light!r} and {args.dark!r}). "
                    "Pass two different file paths ending in .svg, "
                    "for example dist/tetris-contrib.svg and dist/tetris-contrib-dark.svg."
                )
            outputs = {"light": light, "dark": dark}
        elif args.out:
            _ensure_directory(args.out)
            used_out = args.out
            outputs = {
                "light": args.out / "tetris-contrib.svg",
                "dark": args.out / "tetris-contrib-dark.svg",
            }
        else:
            raise InputError(
                "pass an output directory with --out, or both svg_light_path (--light) and "
                "svg_dark_path (--dark). For example --out dist, or "
                "--light dist/tetris-contrib.svg --dark dist/tetris-contrib-dark.svg."
            )
        for theme, path in outputs.items():
            if used_out is None:
                if theme == "light":
                    label = "svg_light_path (--light)"
                    example = "dist/tetris-contrib.svg"
                else:
                    label = "svg_dark_path (--dark)"
                    example = "dist/tetris-contrib-dark.svg"
                hint = f"Pass a file path ending in .svg, for example {example}."
            else:
                label = "the light SVG" if theme == "light" else "the dark SVG"
                hint = "Pass --out as a directory, for example dist."
            _ensure_writable_file(path, label=label, hint=hint)
        if args.dump_json is not None:
            _reject_dump_collision(args.dump_json, used_out, outputs)
            _ensure_writable_file(
                args.dump_json,
                label="--dump-json",
                hint="Pass a file path, for example dist/contributions.json.",
            )

        if args.input is not None:
            username = checked_username(args.username, required=False)
            example = "Pass a contribution calendar JSON file, for example sample/contributions.json."
            input_path = validate_input_path(
                args.input,
                "calendar_json (--input)",
                example="sample/contributions.json",
                relative=relative,
            )
            try:
                raw_text = input_path.read_text(encoding="utf-8")
            except FileNotFoundError:
                raise InputError(f"--input {input_path} was not found. {example}") from None
            except IsADirectoryError:
                raise InputError(f"--input {input_path} is a directory. {example}") from None
            except NotADirectoryError:
                raise InputError(
                    f"--input {input_path} has a parent that is a file, not a directory. {example}"
                ) from None
            except PermissionError:
                raise InputError(f"--input {input_path} cannot be read (permission denied). {example}") from None
            except UnicodeDecodeError:
                raise InputError(f"--input {input_path} is not UTF-8 text. {example}") from None
            try:
                payload = json.loads(raw_text)
            except json.JSONDecodeError as exc:
                raise InputError(
                    f"--input {input_path} is not valid JSON ({exc.msg} on line {exc.lineno}). {example}"
                ) from None
            if isinstance(payload, dict) and username is not None:
                payload = {**payload, "username": username}
            calendar = calendar_from_json(payload)
        else:
            if args.username is None:
                username_raw = os.environ.get("GITHUB_USERNAME") or os.environ.get("GITHUB_ACTOR")
            else:
                # An explicit empty login must fail, not fall through to the actor.
                username_raw = args.username
            username = checked_username(username_raw, required=True)
            token = _checked_token(args.token or os.environ.get("GITHUB_TOKEN"))
            if username is None:
                raise InputError(
                    f"github_user_name (--username) is empty. Set it to {_USERNAME_HINT}."
                )
            calendar = fetch_calendar(username, token, today=day)
    except InputError as exc:
        return fail(str(exc))
    except CalendarParseError as exc:
        if args.input is not None:
            return fail(
                f"--input {args.input} is not a usable contribution calendar. {exc} "
                "Pass a file like sample/contributions.json."
            )
        return fail(f"the contribution calendar is not usable. {exc}")
    except GraphQLError as exc:
        # Unknown logins, empty calendars, and HTTP or network failures are
        # already GraphQLError. Leave them as that message so the action step
        # does not dump a traceback, and do not write an SVG.
        return fail(str(exc))

    pieces = pieces_for_calendar(calendar, seed=seed)
    errors = coverage_errors(pieces, 7, calendar.columns)
    if errors:
        print("tiling failed:", "; ".join(errors[:8]), file=sys.stderr)
        return 1

    if args.dump_json:
        args.dump_json.parent.mkdir(parents=True, exist_ok=True)
        args.dump_json.write_text(json.dumps(calendar_to_json(calendar), indent=2) + "\n", encoding="utf-8")

    for theme, path in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        svg = render_svg(calendar, pieces, theme, speed=speed, palette=palette, snow=snow)
        path.write_text(svg, encoding="utf-8")
        print(f"{path} {len(svg.encode())} bytes")

    if args.print_stats:
        counts: dict[str, int] = {}
        for piece in pieces:
            counts[piece.name] = counts.get(piece.name, 0) + 1
        covered = sum(piece.size for piece in pieces)
        small = sum(piece.size for piece in pieces if piece.size < 4)
        print(
            f"{calendar.username} {calendar.start.isoformat()}..{calendar.end.isoformat()} "
            f"total={calendar.total} cells={covered} pieces={len(pieces)} "
            f"leftover_cells={small}"
        )
        print(" ".join(f"{name}={counts[name]}" for name in sorted(counts)))
        print(f"palette={palette_name} resolved={palette} palette_date={palette_day.isoformat()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
