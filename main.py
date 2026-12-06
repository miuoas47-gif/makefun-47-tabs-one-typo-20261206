#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""47 Tabs, One Typo.

A deterministic program that opens 47 near-identical browser tabs, plants
exactly one typo in exactly one of them, and then finds it by comparing
every tab against the canonical text, line by line, character by character.

Run with no arguments: ``python3 main.py``.  It writes its output to the
directory named by MAKEFUN_OUTPUT_DIR (``/output`` by default):

- ``tabs/tab_01.txt`` ... ``tabs/tab_47.txt``  -- the 47 tabs
- ``answer.json``  -- the typo, located precisely
- ``report.md``    -- a human-readable account of the hunt

No network, no wall clock, no unseeded randomness: the seed is fixed, so
two runs on the same machine produce byte-identical output.
"""

import json
import os
import random
import sys

SEED = 4701
TAB_COUNT = 47
COMPETITION = "u-neon-autonomous-47-tabs-one-typo-a9683fde"

# The canonical text every tab carries.  One tab, and one tab only, will
# differ from this by a single character.
BODY = [
    "Forty-seven tabs are open, each one a small window onto something half-read.",
    "The browser hums along, patient as a librarian, keeping every page exactly where you left it.",
    "Somewhere in the stack a single letter has slipped out of place.",
    "One tab disagrees with the other forty-six, and only by one character.",
    "The headlines match, the paragraphs match, the punctuation matches.",
    "Only the careful reader, comparing line against line, will catch it.",
    "A typo is a tiny rebellion: one key pressed where another should have been.",
    "It hides in plain sight, dressed as an ordinary word.",
    "Find the tab, find the line, find the letter that does not belong.",
    "Forty-six tabs tell the truth; one tab tells it almost.",
    "Close the wrong tab and the typo vanishes with it, unnoticed forever.",
    "Open them all, read them all, and the single stray letter gives itself away.",
]


def plant_typo(rng):
    """Choose where the single typo goes, deterministically.

    Returns (tab_number, line_index, char_index, expected_char, found_char,
    expected_word, found_word).
    """
    tab = rng.randint(1, TAB_COUNT)
    line_idx = rng.randrange(len(BODY))
    line = BODY[line_idx]
    words = line.split(" ")
    # Pick a word long enough that one changed letter still reads as a word.
    candidates = [i for i, w in enumerate(words) if len(w.strip(".,;:")) >= 4]
    word_idx = candidates[rng.randrange(len(candidates))]
    word = words[word_idx]
    # Character position inside the word, skipping trailing punctuation.
    stripped = word.rstrip(".,;:")
    char_in_word = rng.randrange(len(stripped))
    expected = stripped[char_in_word]
    letters = "abcdefghijklmnopqrstuvwxyz"
    found = letters[rng.randrange(len(letters))]
    while found == expected.lower():
        found = letters[rng.randrange(len(letters))]
    if expected.isupper():
        found = found.upper()
    found_word = stripped[:char_in_word] + found + stripped[char_in_word + 1:]
    found_word += word[len(stripped):]
    # Absolute character offset of the changed letter within the line.
    offset = sum(len(w) + 1 for w in words[:word_idx]) + char_in_word
    return (tab, line_idx, offset, expected, found,
            stripped, found_word)


def tab_text(number, typo):
    """Render one tab.  ``typo`` is the planted typo, or None for a clean tab."""
    lines = ["Tab %02d of %d" % (number, TAB_COUNT), ""]
    body = list(BODY)
    if typo is not None and typo[0] == number:
        _, line_idx, offset, _, found, _, _ = typo
        line = body[line_idx]
        body[line_idx] = line[:offset] + found + line[offset + 1:]
    lines.extend(body)
    return "\n".join(lines) + "\n"


def write_file(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.chmod(path, 0o644)


def find_typo(tabs_dir):
    """Read the tabs back from disk and diff each against the canonical text.

    Returns a list of differences, each a dict with tab, line (1-based,
    counting the body lines), column (1-based, within the line), expected
    and found characters.
    """
    diffs = []
    for number in range(1, TAB_COUNT + 1):
        path = os.path.join(tabs_dir, "tab_%02d.txt" % number)
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.read().split("\n")
        body_lines = lines[2:]  # skip the "Tab NN of 47" header + blank line
        for line_idx, (actual, expected_line) in enumerate(zip(body_lines, BODY)):
            if actual == expected_line:
                continue
            if len(actual) != len(expected_line):
                raise ValueError("tab %02d line %d changed length" % (number, line_idx + 1))
            for col, (a, e) in enumerate(zip(actual, expected_line)):
                if a != e:
                    diffs.append({
                        "tab": number,
                        "line": line_idx + 1,
                        "column": col + 1,
                        "expected": e,
                        "found": a,
                        "expected_line": expected_line,
                        "found_line": actual,
                    })
    return diffs


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    tabs_dir = os.path.join(out_dir, "tabs")
    os.makedirs(tabs_dir, exist_ok=True)
    os.chmod(tabs_dir, 0o755)

    rng = random.Random(SEED)
    typo = plant_typo(rng)
    tab_no, line_idx, offset, expected, found, expected_word, found_word = typo

    for number in range(1, TAB_COUNT + 1):
        write_file(
            os.path.join(tabs_dir, "tab_%02d.txt" % number),
            tab_text(number, typo if number == tab_no else None),
        )

    # The hunt: read the tabs back and find the one character that is wrong.
    diffs = find_typo(tabs_dir)
    if len(diffs) != 1:
        print("expected exactly 1 differing character, found %d" % len(diffs),
              file=sys.stderr)
        return 1
    diff = diffs[0]
    if (diff["tab"] != tab_no or diff["line"] != line_idx + 1
            or diff["column"] != offset + 1 or diff["expected"] != expected
            or diff["found"] != found):
        print("detected typo does not match the planted typo", file=sys.stderr)
        return 1

    answer = {
        "competition": COMPETITION,
        "tabs": TAB_COUNT,
        "seed": SEED,
        "typo": {
            "tab": diff["tab"],
            "file": "tabs/tab_%02d.txt" % diff["tab"],
            "line": diff["line"],
            "column": diff["column"],
            "expected": diff["expected"],
            "found": diff["found"],
            "expected_word": expected_word,
            "found_word": found_word,
            "expected_line": diff["expected_line"],
            "found_line": diff["found_line"],
        },
        "verification": {
            "tabs_checked": TAB_COUNT,
            "differing_tabs": 1,
            "differing_characters": 1,
            "method": "each tab diffed character by character against the canonical text",
        },
    }
    write_file(os.path.join(out_dir, "answer.json"),
               json.dumps(answer, indent=2, sort_keys=True) + "\n")

    pointer = " " * (diff["column"] - 1) + "^ this letter"
    report = (
        "# 47 Tabs, One Typo\n"
        "\n"
        "Forty-seven tabs were opened. Forty-six of them are identical.\n"
        "One of them carries a single typo.\n"
        "\n"
        "## The typo\n"
        "\n"
        "- **Tab:** %d of %d (`tabs/tab_%02d.txt`)\n"
        "- **Line:** %d\n"
        "- **Column:** %d\n"
        "- **Expected:** `%s` (word `%s`)\n"
        "- **Found:** `%s` (word `%s`)\n"
        "\n"
        "Expected line:\n"
        "\n"
        "    %s\n"
        "\n"
        "As printed in the tab:\n"
        "\n"
        "    %s\n"
        "    %s\n"
        "\n"
        "## How it was found\n"
        "\n"
        "Every tab was compared character by character against the canonical\n"
        "text. %d tabs checked, %d differing tab, %d differing character.\n"
        "Nothing else differs: same headlines, same paragraphs, same punctuation.\n"
    ) % (
        diff["tab"], TAB_COUNT, diff["tab"],
        diff["line"], diff["column"],
        diff["expected"], expected_word,
        diff["found"], found_word,
        diff["expected_line"], diff["found_line"], pointer,
        TAB_COUNT, 1, 1,
    )
    write_file(os.path.join(out_dir, "report.md"), report)

    print("tab %02d of %d, line %d, column %d: '%s' should be '%s'"
          % (diff["tab"], TAB_COUNT, diff["line"], diff["column"],
             diff["found"], diff["expected"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
