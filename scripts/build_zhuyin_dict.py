#!/usr/bin/env python3
"""Generate ez75-zhuyin.dict: frequency-ordered single-char Taiwan Bopomofo reverse-lookup table."""

import collections
import ctypes
import gzip
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_GZ = ROOT / "ez75-merged.txt.gz"
OUTPUT_DICT = ROOT / "ez75-zhuyin.dict"
KEYCODE = r"!$&'()*+,-./0123456789:;<=>?@[\]^_`abcdefghijklmnopqrstuvwxyz{}~"
MAX_LENGTH = 6

INITIALS = [
    "", "1", "q", "a", "z", "2", "w", "s", "x", "e", "d", "c",
    "r", "f", "v", "5", "t", "g", "b", "y", "h", "n",
]
MEDIALS = ["", "u", "j", "m"]
FINALS = ["", "8", "i", "k", ",", "9", "o", "l", ".", "0", "p", ";", "/", "-"]
TONES = [" ", "6", "3", "4", "7"]


def load_ez_chars_and_freq(path: Path):
    ez_chars = set()
    char_freq = collections.Counter()
    with gzip.open(path, "rt", encoding="utf-8") as f:
        in_data = False
        for line in f:
            line = line.rstrip("\r\n")
            if not in_data:
                if line == "[Data]":
                    in_data = True
                continue
            if not line:
                continue
            code, word = line.split(" ", 1)
            if code.startswith("\\"):
                if len(word) >= 2:
                    for ch in word:
                        if 0x4E00 <= ord(ch) <= 0x9FFF:
                            char_freq[ch] += 1
                continue
            if len(word) == 1 and 0x4E00 <= ord(word) <= 0x9FFF:
                ez_chars.add(word)
            elif len(word) >= 2:
                for ch in word:
                    if 0x4E00 <= ord(ch) <= 0x9FFF:
                        char_freq[ch] += 1
    return ez_chars, char_freq


def main():
    ez_chars, char_freq = load_ez_chars_and_freq(SOURCE_GZ)
    print(f"Loaded {len(ez_chars):,} EZ75 single CJK chars and {len(char_freq):,} freq entries")

    lib = ctypes.CDLL("libchewing.so.3")
    lib.chewing_new.restype = ctypes.c_void_p
    lib.chewing_delete.argtypes = [ctypes.c_void_p]
    lib.chewing_Reset.argtypes = [ctypes.c_void_p]
    lib.chewing_handle_Default.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.chewing_handle_Space.argtypes = [ctypes.c_void_p]
    lib.chewing_handle_Down.argtypes = [ctypes.c_void_p]
    lib.chewing_cand_TotalChoice.argtypes = [ctypes.c_void_p]
    lib.chewing_cand_Enumerate.argtypes = [ctypes.c_void_p]
    lib.chewing_cand_hasNext.argtypes = [ctypes.c_void_p]
    lib.chewing_cand_String_static.argtypes = [ctypes.c_void_p]
    lib.chewing_cand_String_static.restype = ctypes.c_char_p
    lib.chewing_set_maxChiSymbolLen.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.chewing_set_candPerPage.argtypes = [ctypes.c_void_p, ctypes.c_int]

    ctx = lib.chewing_new()
    lib.chewing_set_maxChiSymbolLen(ctx, 10)
    lib.chewing_set_candPerPage(ctx, 10)

    def query_syllable(init: str, med: str, fin: str, tone: str) -> list[str]:
        lib.chewing_Reset(ctx)
        for ch in init + med + fin:
            lib.chewing_handle_Default(ctx, ord(ch))
        if tone == " ":
            lib.chewing_handle_Space(ctx)
        else:
            lib.chewing_handle_Default(ctx, ord(tone))
        lib.chewing_handle_Down(ctx)
        n = lib.chewing_cand_TotalChoice(ctx)
        out = []
        if n > 0:
            lib.chewing_cand_Enumerate(ctx)
            while lib.chewing_cand_hasNext(ctx):
                w = lib.chewing_cand_String_static(ctx).decode("utf-8")
                if len(w) == 1 and w in ez_chars:
                    out.append(w)
        return out

    covered = set()
    full_toned: dict[str, list[str]] = collections.defaultdict(list)
    full_toneless_ranks: dict[str, dict[str, int]] = collections.defaultdict(dict)
    simp_2key_ranks: dict[str, dict[str, int]] = collections.defaultdict(dict)

    try:
        for init in INITIALS:
            for med in MEDIALS:
                for fin in FINALS:
                    base = init + med + fin
                    if not base:
                        continue
                    for tone in TONES:
                        chars = query_syllable(init, med, fin, tone)
                        if not chars:
                            continue
                        covered.update(chars)
                        # Toned full form (keep chewing frequency order; 1st tone uses Space in chewing, so store 2/3/4/neutral with tone key)
                        if tone != " ":
                            tkey = "\\" + base + tone
                            seen = set(full_toned[tkey])
                            for ch in chars:
                                if ch not in seen:
                                    seen.add(ch)
                                    full_toned[tkey].append(ch)
                        # Toneless full form
                        bkey = "\\" + base
                        bmap = full_toneless_ranks[bkey]
                        for rank, ch in enumerate(chars):
                            if ch not in bmap or rank < bmap[ch]:
                                bmap[ch] = rank
                        # 2-key simplified form (omitting medial)
                        if init and med and fin:
                            skey = "\\" + init + fin
                            smap = simp_2key_ranks[skey]
                            for rank, ch in enumerate(chars):
                                if ch not in smap or rank < smap[ch]:
                                    smap[ch] = rank
    finally:
        lib.chewing_delete(ctx)

    entries: list[tuple[str, str]] = []
    # Sort toneless & 2-key by corpus frequency DESC, then earliest chewing rank ASC
    def emit_ranked(rank_map: dict[str, dict[str, int]]):
        for code in sorted(rank_map.keys()):
            cmap = rank_map[code]
            ordered = sorted(
                cmap.keys(),
                key=lambda ch: (-char_freq[ch], cmap[ch]),
            )
            for ch in ordered:
                entries.append((code, ch))

    for code in sorted(full_toned.keys()):
        for ch in full_toned[code]:
            entries.append((code, ch))
    emit_ranked(full_toneless_ranks)
    emit_ranked(simp_2key_ranks)

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as tf:
        tmp_txt = Path(tf.name)
        tf.write(f"KeyCode={KEYCODE}\n")
        tf.write(f"Length={MAX_LENGTH}\n")
        tf.write("[Data]\n")
        for code, word in entries:
            tf.write(f"{code} {word}\n")

    try:
        subprocess.run(["libime_tabledict", str(tmp_txt), str(OUTPUT_DICT)], check=True)
    finally:
        tmp_txt.unlink(missing_ok=True)

    print(
        f"Covered {len(covered):,}/{len(ez_chars):,} EZ75 chars "
        f"({100.0 * len(covered) / max(1, len(ez_chars)):.1f}%)"
    )
    print(f"Compiled {OUTPUT_DICT.name}: {len(entries):,} entries ({OUTPUT_DICT.stat().st_size:,} bytes)")

    # Spot-check common keys
    by_code = collections.defaultdict(list)
    for c, w in entries:
        by_code[c].append(w)
    for sample in ["\\2u04", "\\2u0", "\\20", "\\cl3", "\\cl", "\\g4", "\\g", "\\fu/", "\\-4", "\\2k7"]:
        print(f"  {sample}: {by_code[sample][:8]}")


if __name__ == "__main__":
    main()
