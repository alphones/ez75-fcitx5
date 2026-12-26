#!/usr/bin/env python3
"""Clean ez75-merged.txt.gz, auto-encode ez75-modern-extra.txt, and compile ez75-ov-ori.main.dict."""

import argparse
import collections
import gzip
import itertools
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_GZ = ROOT / "ez75-merged.txt.gz"
EXTRA_TXT = ROOT / "ez75-modern-extra.txt"
OUTPUT_DICT = ROOT / "ez75-ov-ori.main.dict"

# Include '~' for '～'; keep '%', '"', '|', and uppercase A-Z excluded
# from compiled KeyCode to avoid changing Shift/symbol input behavior.
KEYCODE = r"!$&'()*+,-./0123456789:;<=>?@[\]^_`abcdefghijklmnopqrstuvwxyz{}~"
KEYCODE_SET = set(KEYCODE)
MAX_LENGTH = 6

RE_PUA = re.compile(r"[\ue000-\uf8ff]")
RE_OLD_TECH = re.compile(
    r"^(Internet Explorer|IE [3456]|Windows ?(3\.1|95|98|2000|NT|ME|XP)|"
    r"Netscape|MS-DOS|DOS ?[56]|Lotus|WordPerfect|dBASE|FoxPro|\.WK[13])\b",
    re.IGNORECASE,
)
RE_OLD_COUNTY = re.compile(r"(台北縣|臺北縣|台中縣|臺中縣|台南縣|臺南縣|高雄縣|桃園縣)")
RE_OLD_CITY = re.compile(
    r"(板橋市|三重市|中和市|永和市|新莊市|新店市|土城市|蘆洲市|樹林市|汐止市|"
    r"豐原市|大里市|太平市|永康市|鳳山市|中壢市|平鎮市|八德市|楊梅市|蘆竹市)"
)


def classify_noise(word: str) -> str | None:
    if RE_PUA.search(word):
        return "pua"
    if len(word) > 2 and word.startswith('"') and word.endswith('"'):
        return "quoted"
    if RE_OLD_TECH.search(word):
        return "old_tech"
    if RE_OLD_COUNTY.search(word):
        return "old_county"
    if RE_OLD_CITY.search(word):
        return "old_city"
    return None


def load_source(path: Path):
    header = []
    entries = []
    in_data = False
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not in_data:
                header.append(line)
                if line == "[Data]":
                    in_data = True
                continue
            if not line:
                continue
            parts = line.split(" ", 1)
            if len(parts) != 2 or not parts[0] or not parts[1]:
                continue
            entries.append((parts[0], parts[1]))
    return header, entries


def build_char_code_table(entries):
    """Build canonical 1-2 char EZ75 radical codes per single CJK character."""
    raw = collections.defaultdict(list)
    for code, word in entries:
        if len(word) != 1:
            continue
        if len(code) > 2 or len(code) == 0:
            continue
        if code.startswith("\\"):
            continue
        if any(ch not in KEYCODE_SET for ch in code):
            continue
        if code not in raw[word]:
            raw[word].append(code)

    table = {}
    for ch, codes in raw.items():
        # Prefer non-'/' prefix codes if any exist; keep 1-key or 2-key radical codes
        non_slash = [c for c in codes if not c.startswith("/")]
        candidates = non_slash if non_slash else codes
        # Prefer shorter codes first while preserving original dictionary order
        one_key = [c for c in candidates if len(c) == 1]
        two_key = [c for c in candidates if len(c) == 2]
        ordered = []
        if one_key:
            ordered.append(one_key[0])
        for c in two_key:
            if c not in ordered:
                ordered.append(c)
            if len(ordered) >= 2:
                break
        if not ordered:
            ordered = candidates[:2]
        table[ch] = ordered
    return table


def encode_word(word: str, char_table: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    missing = [ch for ch in word if ch not in char_table]
    if missing:
        return [], missing

    n = len(word)
    codes = []
    if n == 1:
        codes = list(char_table[word])
    elif n == 2:
        c0 = char_table[word[0]][:2]
        c1 = char_table[word[1]][:2]
        # Prefer primary code combos first
        for a, b in itertools.product(c0, c1):
            code = a + b
            if len(code) <= MAX_LENGTH and code not in codes:
                codes.append(code)
    else:
        # EZ75 phrase rule: 1st key of each char (first 4 chars for 4+ char words)
        selected = word[:4]
        key_lists = []
        for ch in selected:
            firsts = []
            for c in char_table[ch][:2]:
                if c[0] not in firsts:
                    firsts.append(c[0])
            key_lists.append(firsts)
        for combo in itertools.product(*key_lists):
            code = "".join(combo)
            if code not in codes:
                codes.append(code)
    return codes, []


def load_extra_terms(path: Path):
    explicit = []
    auto_words = []
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) == 2:
                explicit.append((parts[0], parts[1]))
            else:
                auto_words.append(parts[0])
    return explicit, auto_words


def load_orig_ranks_from_git(rev: str) -> dict[tuple[str, str], int]:
    """Extract <rev>:ez75-ov-ori.main.dict, dump via libime_tabledict, and record per-code order."""
    with tempfile.TemporaryDirectory() as td:
        orig_dict = Path(td) / "orig.dict"
        orig_txt = Path(td) / "orig.txt"
        res = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{rev}:ez75-ov-ori.main.dict"],
            check=True,
            capture_output=True,
        )
        orig_dict.write_bytes(res.stdout)
        subprocess.run(
            ["libime_tabledict", "-d", str(orig_dict), str(orig_txt)],
            check=True,
        )
        ranks: dict[tuple[str, str], int] = {}
        code_pos: collections.Counter[str] = collections.Counter()
        in_data = False
        with open(orig_txt, "r", encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\r\n")
                if not in_data:
                    if line == "[Data]":
                        in_data = True
                    continue
                if not line:
                    continue
                parts = line.split(" ", 1)
                if len(parts) != 2:
                    continue
                c, w = parts
                idx = code_pos[c]
                code_pos[c] += 1
                ranks[(c, w)] = idx
                if len(w) >= 2 and w.startswith('"') and w.endswith('"'):
                    unq = w[1:-1].replace('\\"', '"')
                    ranks.setdefault((c, unq), idx)
        return ranks


def reorder_by_orig_ranks(
    pairs: list[tuple[str, str]], orig_ranks: dict[tuple[str, str], int]
) -> tuple[list[tuple[str, str]], int]:
    """Group by code (preserving first-seen code order) and stably sort each code by orig_ranks."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for pair in pairs:
        grouped.setdefault(pair[0], []).append(pair)
    out: list[tuple[str, str]] = []
    reordered_codes = 0
    for code, items in grouped.items():
        if len(items) > 1:
            sorted_items = sorted(
                items,
                key=lambda p: (0, orig_ranks[p]) if p in orig_ranks else (1, 0),
            )
            if sorted_items != items:
                reordered_codes += 1
            out.extend(sorted_items)
        else:
            out.extend(items)
    return out, reordered_codes


def is_verified_phrase_slice(
    code: str, word: str, all_phrases: dict[str, list[str]]
) -> bool:
    """Return True iff (code, word) is strictly redundant with a phrase-prefix dynamic lookup."""
    if len(word) != 1 or len(code) < 4:
        return False
    last = code[-1]
    if last not in "123456789":
        return False
    d = int(last)

    candidates = [code[:-1]]
    if len(code) >= 5:
        if code.startswith("\\") and code[-2] == "\\":
            candidates.append(code[:-2])
        elif (not code.startswith("\\")) and code[-2] == "`":
            candidates.append(code[:-2])

    for prefix in candidates:
        for pw in all_phrases.get(prefix, ()):
            if 1 <= d <= len(pw) and pw[d - 1] == word:
                return True
    return False


def is_orphan_phrase_slice(code: str, word: str) -> bool:
    """Return True for leftover len 4-6 digit-ending 1-char phrase slices,
    excluding '/' stroke/radical codes and out-of-KeyCode entries."""
    if len(word) != 1 or len(code) < 4:
        return False
    if code.startswith("/") or any(ch not in KEYCODE_SET for ch in code):
        return False
    return code[-1] in "123456789"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update-source",
        action="store_true",
        help="Write cleaned base entries back to ez75-merged.txt.gz (preserving out-of-KeyCode research entries).",
    )
    parser.add_argument(
        "--restore-order-from-git",
        metavar="REV",
        help="Restore per-code EZ75 frequency order from <REV>:ez75-ov-ori.main.dict.",
    )
    parser.add_argument(
        "--keep-phrase-slices",
        action="store_true",
        help="Keep static phrase-slice entries instead of stripping verified redundant slices.",
    )
    args = parser.parse_args()

    header, entries = load_source(SOURCE_GZ)
    print(f"Loaded {len(entries):,} entries from {SOURCE_GZ.name}")

    orig_ranks = {}
    if args.restore_order_from_git:
        orig_ranks = load_orig_ranks_from_git(args.restore_order_from_git)
        print(
            f"Loaded {len(orig_ranks):,} original rank entries from {args.restore_order_from_git}:ez75-ov-ori.main.dict"
        )

    all_phrases: dict[str, list[str]] = collections.defaultdict(list)
    if not args.keep_phrase_slices:
        for code, word in entries:
            if len(word) >= 2:
                all_phrases[code].append(word)

    removed_counts = collections.Counter()
    removed_samples = collections.defaultdict(list)
    cleaned_source = []
    valid_for_dict = []
    skipped_keycode = 0
    skipped_maxlen = 0
    seen_dict = set()

    for code, word in entries:
        reason = classify_noise(word)
        if reason is None and not args.keep_phrase_slices:
            if is_verified_phrase_slice(code, word, all_phrases):
                reason = "phrase_slice"
        if reason is None and not args.keep_phrase_slices:
            if is_orphan_phrase_slice(code, word):
                reason = "orphan_slice"
        if reason is not None:
            removed_counts[reason] += 1
            if len(removed_samples[reason]) < 5:
                removed_samples[reason].append((code, word))
            continue

        cleaned_source.append((code, word))

        if len(code) > MAX_LENGTH:
            skipped_maxlen += 1
            continue
        if any(ch not in KEYCODE_SET for ch in code):
            skipped_keycode += 1
            continue

        pair = (code, word)
        if pair not in seen_dict:
            seen_dict.add(pair)
            valid_for_dict.append(pair)

    total_removed = sum(removed_counts.values())
    print(f"\nRemoved noise/outdated/redundant entries: {total_removed:,}")
    for reason in ("pua", "quoted", "old_tech", "old_county", "old_city", "phrase_slice", "orphan_slice"):
        cnt = removed_counts[reason]
        print(f"  - {reason}: {cnt:,} (sample: {removed_samples[reason][:3]})")
    print(f"Retained in cleaned source: {len(cleaned_source):,}")
    print(f"Skipped during .dict compile (pending KeyCode research): {skipped_keycode:,}")
    print(f"Skipped during .dict compile (> Length {MAX_LENGTH}): {skipped_maxlen:,}")

    if orig_ranks:
        cleaned_source, src_reordered = reorder_by_orig_ranks(cleaned_source, orig_ranks)
        valid_for_dict, dict_reordered = reorder_by_orig_ranks(valid_for_dict, orig_ranks)
        print(
            f"Restored original EZ75 order: {src_reordered:,} source codes / {dict_reordered:,} dict codes reordered"
        )

    char_table = build_char_code_table(valid_for_dict)
    explicit_extras, auto_words = load_extra_terms(EXTRA_TXT)

    added_entries = []
    added_words = set()
    existing_words = {w for _, w in valid_for_dict}
    new_unique_words = []
    missing_chars_report = []

    for code, word in explicit_extras:
        if any(ch not in KEYCODE_SET for ch in code) or len(code) > MAX_LENGTH:
            print(f"WARNING: skipping explicit extra ({code!r}, {word!r}) outside KeyCode/Length")
            continue
        pair = (code, word)
        if pair not in seen_dict:
            seen_dict.add(pair)
            valid_for_dict.append(pair)
            added_entries.append(pair)
            if word not in existing_words and word not in added_words:
                new_unique_words.append(word)
            added_words.add(word)

    for word in auto_words:
        codes, missing = encode_word(word, char_table)
        if missing:
            missing_chars_report.append((word, missing))
            continue
        word_added = False
        for code in codes:
            pair = (code, word)
            if pair not in seen_dict:
                seen_dict.add(pair)
                valid_for_dict.append(pair)
                added_entries.append(pair)
                word_added = True
        if word_added:
            if word not in existing_words and word not in added_words:
                new_unique_words.append(word)
            added_words.add(word)

    print(f"\nAdded from {EXTRA_TXT.name}: {len(added_entries):,} entries across {len(added_words)} words ({len(new_unique_words)} brand-new unique words)")
    if missing_chars_report:
        print("WARNING: Missing single-char codes for:")
        for w, m in missing_chars_report:
            print(f"  {w}: missing {m}")

    if args.update_source:
        tmp_gz = SOURCE_GZ.with_suffix(".gz.tmp")
        with gzip.open(tmp_gz, "wt", encoding="utf-8", compresslevel=6) as f:
            for h in header:
                f.write(h + "\n")
            for code, word in cleaned_source:
                f.write(f"{code} {word}\n")
        os.replace(tmp_gz, SOURCE_GZ)
        print(f"\nUpdated cleaned source: {SOURCE_GZ} ({len(cleaned_source):,} entries)")

    # Write temp table text and compile with libime_tabledict
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as tf:
        tmp_txt = Path(tf.name)
        tf.write(f"KeyCode={KEYCODE}\n")
        tf.write(f"Length={MAX_LENGTH}\n")
        tf.write("[Data]\n")
        for code, word in valid_for_dict:
            tf.write(f"{code} {word}\n")

    try:
        subprocess.run(
            ["libime_tabledict", str(tmp_txt), str(OUTPUT_DICT)],
            check=True,
        )
    finally:
        tmp_txt.unlink(missing_ok=True)

    print(f"\nCompiled {OUTPUT_DICT.name}: {len(valid_for_dict):,} valid entries ({OUTPUT_DICT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
