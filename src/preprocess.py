#!/usr/bin/env python3
"""
src/preprocess.py — extract clean conversation exchanges from raw JSONL sessions.

Input:  RAWEVERYTHING/{Windows,macOS,export}/projects/**/*.jsonl
Output: RAWEVERYTHING/processed/corpus.txt

Converts raw session files into a single, compact text file that Claude reads
for character analysis — no JSONL parsing, no metadata noise, fingerprint stats
pre-computed. Run automatically by run.py before the analysis step.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median

BASE = Path(__file__).parent.parent.resolve()
RAW  = BASE / "RAWEVERYTHING"
OUT  = RAW / "processed"

# Max chars to display per user message (verbatim). Longer messages get a
# truncation note — they're almost always file pastes or skill injections.
USER_PREVIEW    = 1200
# Max chars to show from the assistant's combined text response per exchange.
ASST_PREVIEW    = 200

# Prefixes that mark system-injected or tool-return content, not human text.
_SKIP_PREFIXES = (
    "<local-command",
    "<command-name>",
    "<command-message>",
    "<command-args>",
    "<local-command-stdout>",
    "<system-reminder>",
    "<user-prompt-submit-hook>",
    "<parameter",
    "<function_calls>",
    "Base directory for this skill:",
    "Human: ",
    "Assistant: ",
)

# Regex for blocks that are purely XML/tag scaffolding even if prefix doesn't match.
_TAG_HEAVY = re.compile(r"^<[a-zA-Z_-]+[\s>]")


def _is_injected(text: str) -> bool:
    """Return True if this text is system/skill scaffolding, not human input."""
    s = text.strip()
    if not s:
        return True
    if any(s.startswith(p) for p in _SKIP_PREFIXES):
        return True
    # Long blocks that look like markdown skill docs injected into the turn
    if len(s) > 3000 and _TAG_HEAVY.match(s):
        return True
    return False


def _get_user_text(content: list | str) -> str | None:
    """Extract the human-typed text from a user message content. None if not human."""
    if isinstance(content, str):
        return None if _is_injected(content) else (content.strip() or None)
    if not isinstance(content, list):
        return None
    parts: list[str] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        btype = block.get("type")
        if btype == "text":
            txt = block.get("text", "").strip()
            if txt and not _is_injected(txt):
                parts.append(txt)
        # Skip tool_result, tool_use, thinking, image blocks entirely
    return "\n".join(parts) if parts else None


def _has_user_text(content: list | str) -> bool:
    return _get_user_text(content) is not None


def _get_assistant_text(content: list | str) -> str:
    """Extract assistant prose text, skipping tool_use/thinking blocks."""
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            txt = block.get("text", "").strip()
            if txt:
                parts.append(txt)
    return " ".join(parts)


def _parse_ts(ts: str) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


# ── Session parsing ────────────────────────────────────────────────────────────

def _parse_session(path: Path) -> list[dict]:
    """Parse one JSONL file into a flat list of {role, content, ts} dicts."""
    rows: list[dict] = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for raw_line in fh:
                raw_line = raw_line.strip()
                if not raw_line:
                    continue
                try:
                    obj = json.loads(raw_line)
                except json.JSONDecodeError:
                    continue
                role = obj.get("type")
                if role not in ("user", "assistant"):
                    continue
                msg = obj.get("message", {})
                content = msg.get("content", [])
                rows.append({
                    "role":    role,
                    "content": content,
                    "ts":      obj.get("timestamp", ""),
                })
    except OSError:
        pass
    return rows


def _make_exchanges(rows: list[dict]) -> list[dict]:
    """Group rows into (user_text, assistant_text, ts) exchange dicts."""
    exchanges: list[dict] = []
    i = 0
    while i < len(rows):
        row = rows[i]
        if row["role"] == "user" and _has_user_text(row["content"]):
            user_text = _get_user_text(row["content"]) or ""
            ts = row["ts"]
            # Collect all assistant text until the next real user message.
            # Skip over tool-result-only user turns in between.
            asst_parts: list[str] = []
            j = i + 1
            while j < len(rows):
                nxt = rows[j]
                if nxt["role"] == "assistant":
                    t = _get_assistant_text(nxt["content"])
                    if t:
                        asst_parts.append(t)
                    j += 1
                elif nxt["role"] == "user" and not _has_user_text(nxt["content"]):
                    j += 1  # tool result turn — part of same exchange
                else:
                    break   # next real user message starts a new exchange
            asst_text = " ".join(asst_parts)
            exchanges.append({
                "user": user_text,
                "asst": asst_text,
                "ts":   ts,
            })
            i = j
        else:
            i += 1
    return exchanges


# ── Statistics ─────────────────────────────────────────────────────────────────

def _compute_stats(
    all_exchanges: list[dict],
    session_count: int,
    project_count: int,
    platforms: list[str],
) -> dict:
    user_msgs = [e["user"] for e in all_exchanges if e["user"]]
    lengths   = [len(m) for m in user_msgs]

    hourly = [0] * 24
    dates:  set = set()
    for ex in all_exchanges:
        dt = _parse_ts(ex["ts"])
        if dt:
            hourly[dt.hour] += 1
            dates.add(dt.date())

    if lengths:
        micro     = sum(1 for l in lengths if 1   <= l <= 10)
        short     = sum(1 for l in lengths if 11  <= l <= 50)
        medium    = sum(1 for l in lengths if 51  <= l <= 200)
        long_     = sum(1 for l in lengths if 201 <= l <= 500)
        very_long = sum(1 for l in lengths if l > 500)
        modal_c   = Counter(lengths).most_common(1)[0][0]
        median_c  = int(median(lengths))
        mean_c    = int(mean(lengths))
    else:
        micro = short = medium = long_ = very_long = modal_c = median_c = mean_c = 0

    sorted_dates = sorted(dates)
    if len(sorted_dates) >= 2:
        span_days = (sorted_dates[-1] - sorted_dates[0]).days + 1
        period    = f"{sorted_dates[0]} → {sorted_dates[-1]}"
    elif sorted_dates:
        span_days, period = 1, str(sorted_dates[0])
    else:
        span_days, period = 0, "unknown"

    # Top UTC hours by message count
    top_hours = sorted(range(24), key=lambda h: hourly[h], reverse=True)[:4]
    peak_str  = ", ".join(f"UTC {h:02d}:00" for h in sorted(top_hours) if hourly[h] > 0)

    return {
        "sessions":        session_count,
        "user_messages":   len(user_msgs),
        "span_days":       span_days,
        "period":          period,
        "active_projects": project_count,
        "platforms":       ", ".join(platforms),
        "hourly":          hourly,
        "micro":           micro,
        "short":           short,
        "medium":          medium,
        "long":            long_,
        "very_long":       very_long,
        "modal_chars":     modal_c,
        "median_chars":    median_c,
        "mean_chars":      mean_c,
        "peak_hours":      peak_str,
    }


def _compute_platform_splits(session_data: list[tuple[str, list[dict]]]) -> dict:
    """Per-platform session counts and hourly activity arrays."""
    splits: dict = {}
    for label, exchanges in session_data:
        plat = label.split("/")[0]  # "Windows", "macOS", "export"
        if plat not in splits:
            splits[plat] = {"sessions": 0, "hourly": [0] * 24}
        splits[plat]["sessions"] += 1
        for ex in exchanges:
            dt = _parse_ts(ex["ts"])
            if dt:
                splits[plat]["hourly"][dt.hour] += 1
    return splits


# ── Output formatting ──────────────────────────────────────────────────────────

def _fmt_user(text: str) -> str:
    if len(text) <= USER_PREVIEW:
        return text
    return text[:USER_PREVIEW].rstrip() + f"\n  […{len(text) - USER_PREVIEW} more chars — large paste/doc, not conversational]"


def _fmt_asst(text: str) -> str:
    if not text:
        return ""
    if len(text) <= ASST_PREVIEW:
        return text
    return text[:ASST_PREVIEW].rstrip() + f"… [{len(text)} chars total]"


def _format_corpus(
    session_data:    list[tuple[str, list[dict]]],
    stats:           dict,
    platform_splits: dict | None = None,
) -> str:
    lines: list[str] = []

    # ── Statistics header ──────────────────────────────────────────
    lines += [
        "# ABTI SESSION CORPUS",
        f"# Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "#",
        "# ── PRE-COMPUTED STATISTICS ─────────────────────────────────────",
        "# Use these values directly in profile.json — do not recompute.",
        "#",
        f"sessions:             {stats['sessions']}",
        f"user_messages:        {stats['user_messages']}",
        f"observation_span:     {stats['span_days']} days",
        f"observation_period:   {stats['period']}",
        f"active_projects:      {stats['active_projects']}",
        f"platforms:            {stats['platforms']}",
        "",
        f"hourly_activity_utc:  {json.dumps(stats['hourly'])}",
        "  ^ 24 integers indexed by UTC hour → activity_fingerprint.hourly_activity",
        "",
        "message_length_distribution:",
        f"  micro_1_10:         {stats['micro']}",
        f"  short_11_50:        {stats['short']}",
        f"  medium_51_200:      {stats['medium']}",
        f"  long_201_500:       {stats['long']}",
        f"  very_long_500plus:  {stats['very_long']}",
        f"  modal_chars:        {stats['modal_chars']}",
        f"  median_chars:       {stats['median_chars']}",
        f"  mean_chars:         {stats['mean_chars']}",
        f"  peak_hours:         {stats['peak_hours']}",
    ]

    if platform_splits:
        lines.append("")
        lines.append("platform_splits:")
        for plat, data in sorted(platform_splits.items()):
            key = plat.lower()
            lines.append(f"  {key}_sessions: {data['sessions']}")
            lines.append(f"  {key}_hourly:   {json.dumps(data['hourly'])}")

    lines += [
        "#",
        "# ── EXCHANGES ────────────────────────────────────────────────────",
        "# Format:",
        "#   > user message (verbatim, capped at 1200 chars)",
        "#   < assistant response (first 200 chars)",
        "#",
    ]

    # ── Exchange blocks ────────────────────────────────────────────
    for label, exchanges in session_data:
        if not exchanges:
            continue
        first_dt  = _parse_ts(exchanges[0]["ts"])
        date_str  = first_dt.strftime("%Y-%m-%d") if first_dt else "unknown"
        lines.append(f"\n=== {label} | {date_str} | {len(exchanges)} exchanges ===\n")

        for idx, ex in enumerate(exchanges, 1):
            dt = _parse_ts(ex["ts"])
            time_str = dt.strftime("%H:%M UTC") if dt else ""
            lines.append(f"[{idx}]{' ' + time_str if time_str else ''}")
            lines.append(f"> {_fmt_user(ex['user'])}")
            asst = _fmt_asst(ex["asst"])
            if asst:
                lines.append(f"< {asst}")
            lines.append("")

    return "\n".join(lines)


# ── Discovery ──────────────────────────────────────────────────────────────────

def _find_sessions(raw: Path) -> list[tuple[str, Path]]:
    """Return (label, path) for every non-subagent, non-observer .jsonl file.

    Observer sessions (claude-mem, other plugin-driven observers) have user
    messages that are system-generated prose ("You are a ..."), not typed by
    the subject. Their content contaminates any behavioral read and their
    counts inflate the activity-fingerprint stats. Skip them at discovery.
    """
    sessions: list[tuple[str, Path]] = []
    for platform in ("Windows", "macOS", "export"):
        proj_dir = raw / platform / "projects"
        if not proj_dir.exists():
            continue
        for jsonl in sorted(proj_dir.rglob("*.jsonl")):
            if "subagents" in jsonl.parts:
                continue
            if jsonl.name.startswith("._"):   # macOS resource forks
                continue
            # Skip observer/plugin-driven session folders. Match on any path
            # component containing "observer" or "claude-mem" — catches typical
            # `*-observer-sessions/` folders and claude-mem plugin dirs whose
            # "user" turns are system-generated rather than typed by the subject.
            lowered_parts = [p.lower() for p in jsonl.parts]
            if any("observer" in p or "claude-mem" in p for p in lowered_parts):
                continue
            label = f"{platform}/{jsonl.relative_to(proj_dir.parent)}".replace("\\", "/")
            sessions.append((label, jsonl))
    return sessions


# ── Entry point ────────────────────────────────────────────────────────────────

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    sessions = _find_sessions(RAW)
    if not sessions:
        print("  ⚠  preprocess: no session files found in RAWEVERYTHING/")
        return

    session_data: list[tuple[str, list[dict]]] = []
    all_exchanges:  list[dict]                 = []

    for label, path in sessions:
        rows      = _parse_session(path)
        exchanges = _make_exchanges(rows)
        if exchanges:
            session_data.append((label, exchanges))
            all_exchanges.extend(exchanges)

    # Count unique project directories using the actual Path objects so that
    # Windows backslash separators don't break the split.
    project_dirs: set[str] = set()
    for _, path in sessions:
        for i, part in enumerate(path.parts):
            if part == "projects" and i + 1 < len(path.parts):
                project_dirs.add(path.parts[i + 1])
                break
    platforms_used = sorted({label.split("/")[0] for label, _ in sessions})

    stats = _compute_stats(
        all_exchanges,
        session_count = len(session_data),
        project_count = len(project_dirs),
        platforms     = platforms_used,
    )
    platform_splits = _compute_platform_splits(session_data)

    corpus = _format_corpus(session_data, stats, platform_splits)

    out_path = OUT / "corpus.txt"
    out_path.write_text(corpus, encoding="utf-8")

    size_kb = out_path.stat().st_size // 1024
    print(f"  ok  corpus.txt written ({size_kb} KB)")
    print(f"     {stats['sessions']} sessions · "
          f"{stats['user_messages']} user messages · "
          f"{stats['span_days']} day span")


if __name__ == "__main__":
    main()
