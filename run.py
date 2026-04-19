#!/usr/bin/env python3
"""
run.py — ABTI × Reflected-Self data prep.

Sets up RAWEVERYTHING/, preprocesses session logs, collects quiz answers.
After it finishes, invoke the profile skill inside Claude Code to run the
analysis — the skill dispatches abti-analyst + self-report-analyst subagents
and assembles the final profile.

Usage:
    python run.py                 # full prep: sync sessions, preprocess, collect quiz
    python run.py --no-quiz       # same but skip the quiz step
    python run.py --retake        # force re-taking quiz even if results exist
    python run.py --quiz-only     # just serve the quiz and wait for submission
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass


# ── Paths ─────────────────────────────────────────────────────────────────────

BASE          = Path(__file__).parent.resolve()
RAW           = BASE / "RAWEVERYTHING"
GEN           = BASE / "generated"
QUIZ_RESULTS  = BASE / "quiz-results.json"
PREPROCESS_PY = BASE / "src" / "preprocess.py"
QUIZ_HTML     = BASE / "app" / "quiz.html"
DOWNLOADS     = Path.home() / "Downloads"

QUIZ_PORT    = 7891
QUIZ_TIMEOUT = 60 * 60   # 1 hour


# ── Platform / setup ──────────────────────────────────────────────────────────

def detect_platform() -> str:
    s = platform.system()
    if s == "Windows": return "Windows"
    if s == "Darwin":  return "macOS"
    return "Linux"


def setup_raweverything() -> None:
    """Create folder structure and sync .claude/projects into it."""
    for sub in ("macOS", "Windows", "export"):
        (RAW / sub).mkdir(parents=True, exist_ok=True)
    GEN.mkdir(parents=True, exist_ok=True)

    current_platform = detect_platform()
    src = Path.home() / ".claude" / "projects"
    dst = RAW / current_platform / "projects"

    if not src.exists():
        print(f"  ⚠  {src} not found — skipping sync (run from a machine with Claude Code sessions)")
        return

    print(f"  →  Syncing {src}")
    print(f"     into   {dst}")
    shutil.copytree(str(src), str(dst), dirs_exist_ok=True)
    session_count = sum(1 for _ in dst.rglob("*.jsonl") if "subagents" not in str(_))
    print(f"     {session_count} session files synced")


def run_preprocess() -> None:
    """Extract clean exchanges from raw JSONL sessions → RAWEVERYTHING/processed/corpus.txt."""
    try:
        result = subprocess.run([sys.executable, str(PREPROCESS_PY)], cwd=str(BASE))
        if result.returncode != 0:
            print("  ⚠  preprocess.py exited with errors — continue anyway")
    except Exception as exc:
        print(f"  ⚠  Could not run preprocess.py: {exc}")


def sync_latest_quiz_from_downloads() -> None:
    """If Downloads has a newer abti-results-*.json than quiz-results.json, copy it over."""
    if not DOWNLOADS.exists():
        return
    candidates = sorted(
        DOWNLOADS.glob("abti-results-*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        return
    newest = candidates[0]
    if QUIZ_RESULTS.exists() and QUIZ_RESULTS.stat().st_mtime >= newest.stat().st_mtime:
        return
    shutil.copy2(str(newest), str(QUIZ_RESULTS))
    print(f"  →  Synced latest quiz: {newest.name} → quiz-results.json")


# ── Quiz server ───────────────────────────────────────────────────────────────

_quiz_done  = threading.Event()
_quiz_data: dict | None = None


class _QuizHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self) -> None:
        self.send_response(200)
        self._cors_headers()
        self.end_headers()

    def do_POST(self) -> None:
        if self.path != "/quiz-done":
            self.send_response(404); self.end_headers(); return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body   = self.rfile.read(length)
            global _quiz_data
            _quiz_data = json.loads(body)
            QUIZ_RESULTS.write_text(json.dumps(_quiz_data, indent=2), encoding="utf-8")
            _quiz_done.set()
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
            print("\n  ✓  Quiz results received")
        except Exception as exc:
            self.send_response(500); self.end_headers()
            print(f"\n  ✗  Quiz server error: {exc}")

    def _cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin",  "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, *_) -> None:
        pass


def _start_quiz_server() -> HTTPServer:
    srv = HTTPServer(("localhost", QUIZ_PORT), _QuizHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def open_quiz() -> None:
    callback = f"http://localhost:{QUIZ_PORT}"
    url = f"{QUIZ_HTML.as_uri()}?server={callback}"
    webbrowser.open(url)
    print(f"  →  Quiz opened in browser")
    print(f"     Complete it and click 'Done' — or press Ctrl+C here to skip")


def collect_quiz(retake: bool = False) -> bool:
    """Returns True if quiz-results.json is ready on disk."""
    if QUIZ_RESULTS.exists() and not retake:
        try:
            qdata  = json.loads(QUIZ_RESULTS.read_text(encoding="utf-8"))
            # Schema: 14-thread taxonomy + ECR-R + MBTI translation caption.
            if "traits" in qdata:
                mt = (qdata.get("mbti_translation") or {}).get("code", "?")
                style = (qdata.get("attachment") or {}).get("style", "?")
                tr_n  = len((qdata.get("traits") or {}).get("raw_responses", []))
                att_n = len((qdata.get("attachment") or {}).get("raw_responses", []))
                if tr_n + att_n == 0:
                    print(f"  →  Existing quiz-results.json is empty (no raw_responses) — will re-launch quiz")
                    # Fall through to the launch path by returning False.
                    return False
                print(f"  →  Existing quiz found: {style} attachment · translates as {mt} — {tr_n + att_n} responses")
            else:
                print(f"  →  Existing quiz-results.json has unrecognized shape — will re-launch quiz")
                return False
        except Exception:
            pass
        return True

    print("  →  Launching quiz — submit to continue")
    srv = _start_quiz_server()
    open_quiz()
    try:
        got = _quiz_done.wait(timeout=QUIZ_TIMEOUT)
    except KeyboardInterrupt:
        print("\n  →  Quiz skipped")
        got = False
    srv.shutdown()
    return got


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="ABTIxMBTI — data prep for the profile skill")
    parser.add_argument("--no-quiz",   action="store_true", help="Skip the quiz step")
    parser.add_argument("--retake",    action="store_true", help="Re-take the quiz even if results exist")
    parser.add_argument("--quiz-only", action="store_true", help="Just serve the quiz, skip session sync/preprocess")
    args = parser.parse_args()

    print("\n╔═══════════════════════════════════════════╗")
    print("║   ABTI × Reflected-Self — data prep       ║")
    print("╚═══════════════════════════════════════════╝\n")

    if args.quiz_only:
        print("[ quiz ]  Collecting quiz answers")
        collect_quiz(retake=args.retake)
        print("\n  →  Done. Invoke the profile skill in Claude Code to generate the analysis.\n")
        return

    print("[ 1 / 3 ]  Syncing Claude Code sessions")
    setup_raweverything()

    print("\n[ 2 / 3 ]  Preprocessing session corpus")
    run_preprocess()
    sync_latest_quiz_from_downloads()

    if args.no_quiz:
        print("\n[ 3 / 3 ]  Quiz skipped (--no-quiz)")
    else:
        print("\n[ 3 / 3 ]  Collecting quiz answers")
        collect_quiz(retake=args.retake)

    print("\n  →  Data prep complete.")
    print("     Next: invoke the profile skill inside Claude Code.")
    print("     The skill will dispatch abti-analyst + self-report-analyst and render profile.html.\n")


if __name__ == "__main__":
    main()
