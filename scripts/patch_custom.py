#!/usr/bin/env python3
"""Merge the neural rerank filter into rime_ice.custom.yaml."""

from __future__ import annotations

import argparse
from pathlib import Path

FILTER_LINE = "    - lua_filter@*neural_rerank"
MAX_SENTENCES = "  translator/max_sentences: 5"


def merge_custom(path: Path) -> str:
    if not path.exists():
        path.write_text(
            "patch:\n"
            f"{MAX_SENTENCES}\n"
            "  engine/filters/+:\n"
            f"{FILTER_LINE}\n",
            encoding="utf-8",
        )
        return "created"

    text = path.read_text(encoding="utf-8")
    changed = False
    if "lua_filter@*neural_rerank" not in text:
        if "engine/filters/+:" in text:
            lines = text.splitlines()
            out = []
            inserted = False
            for i, line in enumerate(lines):
                out.append(line)
                if line.strip() == "engine/filters/+:":
                    # Insert after the existing list items of this key.
                    j = i + 1
                    while j < len(lines) and (
                        lines[j].startswith("    - ") or lines[j].strip() == ""
                    ):
                        out.append(lines[j])
                        j += 1
                    out.append(FILTER_LINE)
                    out.extend(lines[j:])
                    inserted = True
                    break
            if not inserted:
                out.append("  engine/filters/+:")
                out.append(FILTER_LINE)
            text = "\n".join(out) + "\n"
        elif "patch:" in text:
            if not text.endswith("\n"):
                text += "\n"
            text += "  engine/filters/+:\n" + FILTER_LINE + "\n"
        else:
            if text and not text.endswith("\n"):
                text += "\n"
            text += "patch:\n  engine/filters/+:\n" + FILTER_LINE + "\n"
        changed = True

    if "translator/max_sentences:" not in text:
        if "patch:" in text:
            text = text.replace("patch:\n", "patch:\n" + MAX_SENTENCES + "\n", 1)
        else:
            text += "patch:\n" + MAX_SENTENCES + "\n"
        changed = True

    if changed:
        path.write_text(text, encoding="utf-8")
        return "updated"
    return "unchanged"


def remove_filter(path: Path) -> str:
    if not path.exists():
        return "missing"
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if "lua_filter@*neural_rerank" not in line]
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    return "removed"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["merge", "remove"])
    parser.add_argument("custom_yaml")
    args = parser.parse_args()
    path = Path(args.custom_yaml)
    if args.action == "merge":
        print(merge_custom(path))
    else:
        print(remove_filter(path))


if __name__ == "__main__":
    main()
