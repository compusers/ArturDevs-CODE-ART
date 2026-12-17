"""CLI adapter for a normalized CODE ART request, portable state, or grouped menu."""
import argparse
import json
from pathlib import Path
from production_config import resolve
from production_state import new_project, plan, submit_menu, revise, load_state, save_state


def read_object(path):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError("request too large")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("resolve", "init"):
        p = commands.add_parser(command)
        p.add_argument("request", type=Path)
        p.add_argument("--initial-audio-validated", action="store_true")
        p.add_argument("--show-menu", action="store_true")
        if command == "init":
            p.add_argument("--state", type=Path, required=True)
    for command in ("resume", "submit", "revise"):
        p = commands.add_parser(command)
        p.add_argument("state", type=Path)
        if command == "submit":
            p.add_argument("menu_id")
            p.add_argument("answers", type=Path)
        elif command == "revise":
            p.add_argument("patch", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "resolve":
            result = resolve(read_object(args.request), initial_audio_valid=args.initial_audio_validated,
                             show_menu=args.show_menu)
        elif args.command == "init":
            if args.state.exists() or args.state.is_symlink():
                raise ValueError("project already exists; use resume")
            state = new_project(read_object(args.request), initial_audio_valid=args.initial_audio_validated,
                                show_menu=args.show_menu)
            result = plan(state)
            save_state(args.state, state)
        else:
            state = load_state(args.state)
            if args.command == "submit":
                answers = read_object(args.answers)
                if set(answers) == {"menu_id", "answers"}:
                    if answers["menu_id"] != args.menu_id:
                        raise ValueError("menu response ID mismatch")
                    answers = answers["answers"]
                result = submit_menu(state, args.menu_id, answers)
            elif args.command == "revise":
                result = revise(state, read_object(args.patch))
            else:
                result = plan(state)
            save_state(args.state, state)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"Blocked: {exc}\n")


if __name__ == "__main__":
    main()
