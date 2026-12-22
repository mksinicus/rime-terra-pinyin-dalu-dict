#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 JSON 里的带声调拼音转换为数字声调格式（stdin JSON -> stdout JSON）。

示例:
    wǔ       -> wu3
    nǐ hǎo   -> ni3 hao3
    lǜ       -> lv4     (默认，ü 用 v 表示)
    lǜ       -> lü4     (加 --v-to-u)

用法:
    输入顶层必须是 list；每个元素是带 pinyin 字段的对象，其他字段原样保留。
    轻声一律用数字 5 表示。

    uv run pinyin_convert.py < in.json > out.json
    some-json | uv run pinyin_convert.py --v-to-u | from json

与旧版的分词差异:
    * 空格、连字符、撇号都是输入明确给出的边界，先保留边界，只在连续
      的拼音字母内部做分词。
    * 连续拼音内部，a/o/e 开头的零声母音节必须写撇号才合法，因此第二
      个音节起不能再出现零声母。这样能排除把下一音节的声母 g/n 并进上
      一音节的分法，例如 fǎn gē 不会再被切成 fang e，chà nà 不会再被
      切成 chan a。
"""

from __future__ import annotations

import argparse
import json
import sys

from pypinyin.contrib.tone_convert import tone_to_normal, tone_to_tone3
from pypinyin.pinyin_dict import pinyin_dict


def _convert_syllable(s, v_to_u=False, neutral_five=True):
    stripped = s.strip()
    if not stripped:
        return s

    # 儿化音 r 单独转换
    if stripped.lower() == 'r':
        return 'r5'

    try:
        normal = tone_to_normal(stripped).replace('ü', 'v').lower()
        if normal not in _VALID_SYLLABLES:
            return s
    except Exception:
        return s

    try:
        out = tone_to_tone3(stripped, neutral_tone_with_five=neutral_five)
        if v_to_u:
            out = out.replace('v', 'ü')
        return out
    except Exception:
        return s


# ===== 音节切分相关 =====
_TONE_CHARS = set(
    'āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ'
    'ńňǹḿ'
    'ĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙǕǗǙǛ'
    'ŃŇǸḾ'
)
# 只归一化 IPA 字母；带声调的 ǖ ǘ ǚ ǜ 是拼音，不能在这里丢掉声调。
_IPA_TO_ASCII = str.maketrans({
    'ɑ': 'a', 'ɡ': 'g', 'ɩ': 'i', 'ʋ': 'v',
})
_TONE_MARKS = {
    'a': 'āáǎà', 'e': 'ēéěè', 'i': 'īíǐì',
    'o': 'ōóǒò', 'u': 'ūúǔù', 'ü': 'ǖǘǚǜ',
    'A': 'ĀÁǍÀ', 'E': 'ĒÉĚÈ', 'I': 'ĪÍǏÌ',
    'O': 'ŌÓǑÒ', 'U': 'ŪÚǓÙ', 'Ü': 'ǕǗǙǛ',
}
_BOUNDARY_CHARS = frozenset("'‘’–—-‐‑‒―")


def _normalize_digit_tones(text):
    """'a3' -> 'ǎ'，'e5' -> 'e'（轻声去掉数字），非元音后的数字也去掉。"""
    out = []
    i = 0
    while i < len(text):
        ch = text[i]
        if i + 1 < len(text) and text[i + 1] in '12345':
            d = text[i + 1]
            if d == '5':
                out.append(ch)
            elif ch in _TONE_MARKS:
                out.append(_TONE_MARKS[ch][int(d) - 1])
            else:
                out.append(ch)
            i += 2
        else:
            out.append(ch)
            i += 1
    return ''.join(out)


def _build_valid_syllables():
    valid = set()
    for value in pinyin_dict.values():
        items = value if isinstance(value, (list, tuple)) else str(value).split(',')
        for py in items:
            py = py.strip()
            if not py:
                continue
            try:
                normal = tone_to_normal(py)
            except Exception:
                continue
            normal = ''.join(ch for ch in normal if not ch.isdigit())
            normal = normal.replace('ü', 'v').lower()
            if normal:
                valid.add(normal)
    valid.add('r')          # 儿化音 r 作为独立音节
    return frozenset(valid)


_VALID_SYLLABLES = _build_valid_syllables()
_MAX_SYLLABLE_LEN = max(map(len, _VALID_SYLLABLES))


def _is_pinyin_char(ch):
    return (
        ('a' <= ch <= 'z')
        or ('A' <= ch <= 'Z')
        or ch in _TONE_CHARS
        or ch in 'üÜ'
    )


def _tone_count(s):
    return sum(1 for ch in s if ch in _TONE_CHARS)


def _find_syllable_bounds(text):
    """把一段不含分隔符的拼音切成音节，返回 [(start, end), ...]。

    无解时返回 None。a/o/e 开头的零声母音节如果不在段首，说明它前面
    本应有撇号，所以不把它当作合法的后一个音节。
    """
    normal = tone_to_normal(text).replace('ü', 'v').lower()
    if len(normal) != len(text):
        return None

    n = len(normal)
    tone_prefix = [0] * (n + 1)
    for i, ch in enumerate(text):
        tone_prefix[i + 1] = tone_prefix[i] + (ch in _TONE_CHARS)

    # prev[end] = 以 end 结尾的某个合法音节起点；同时也是前缀 end 可达的标记。
    prev = [None] * (n + 1)
    prev[0] = -1
    for end in range(1, n + 1):
        for start in range(max(0, end - _MAX_SYLLABLE_LEN), end):
            if prev[start] is None:
                continue
            cand = normal[start:end]
            if cand not in _VALID_SYLLABLES:
                continue
            if tone_prefix[end] - tone_prefix[start] > 1:
                continue
            if start and cand[0] in 'aoe':
                continue
            prev[end] = start
            break
    if prev[n] is None:
        return None

    bounds = []
    end = n
    while end > 0:
        start = prev[end]
        bounds.append((start, end))
        end = start
    bounds.reverse()
    return bounds


def _segment_syllables(text):
    bounds = _find_syllable_bounds(text)
    if bounds is None:
        return [(i, i + 1) for i in range(len(text))]
    return bounds


def _convert_segment(segment, v_to_u=False, neutral_five=True):
    bounds = _find_syllable_bounds(segment)
    if bounds is None:
        bounds = [(i, i + 1) for i in range(len(segment))]
    return ' '.join(
        _convert_syllable(segment[s:e], v_to_u, neutral_five)
        for s, e in bounds
    )


def convert_text(text, v_to_u=False, neutral_five=True):
    if not isinstance(text, str) or not text:
        return text

    text = text.translate(_IPA_TO_ASCII)
    text = _normalize_digit_tones(text)

    out = []
    pending_space = False
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if _is_pinyin_char(ch):
            j = i
            while j < n and _is_pinyin_char(text[j]):
                j += 1
            run = text[i:j]
            bounds = _find_syllable_bounds(run)
            if bounds is None:
                converted = _convert_segment(run, v_to_u, neutral_five)
            else:
                converted = ' '.join(
                    _convert_syllable(run[s:e], v_to_u, neutral_five)
                    for s, e in bounds
                )
            if pending_space and out and out[-1] != ' ':
                out.append(' ')
            pending_space = False
            out.append(converted)
            i = j
        elif ch.isspace() or ch in _BOUNDARY_CHARS:
            pending_space = True
            i += 1
        else:
            if pending_space and out and out[-1] != ' ':
                out.append(' ')
            pending_space = False
            out.append(ch)
            i += 1

    return ''.join(out)


def convert_value(value, v_to_u=False, neutral_five=True):
    """递归处理 str / list / dict。"""
    if isinstance(value, str):
        return convert_text(value, v_to_u, neutral_five)
    if isinstance(value, list):
        return [convert_value(v, v_to_u, neutral_five) for v in value]
    if isinstance(value, dict):
        return {k: convert_value(v, v_to_u, neutral_five) for k, v in value.items()}
    return value


def convert_record(record, v_to_u=False):
    """转换 list 中的一项：带 pinyin 字段的对象，或裸字符串。"""
    if isinstance(record, dict):
        if 'pinyin' in record:
            record['pinyin'] = convert_value(record['pinyin'], v_to_u)
        return record
    if isinstance(record, str):
        return convert_text(record, v_to_u)
    return record


def main():
    ap = argparse.ArgumentParser(
        description='从 stdin 读取 JSON list，转换带声调拼音后写到 stdout'
    )
    ap.add_argument('--v-to-u', action='store_true',
                    help='输出保留 ü（默认输出 v）')
    ap.add_argument('--ensure-ascii', action='store_true',
                    help='输出 JSON 时把非 ASCII 转义')
    args = ap.parse_args()

    data = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    if not isinstance(data, list):
        raise SystemExit('输入 JSON 顶层必须是数组')

    data = [convert_record(record, args.v_to_u) for record in data]

    payload = json.dumps(data, ensure_ascii=args.ensure_ascii, indent=2)
    sys.stdout.buffer.write(payload.encode('utf-8'))


if __name__ == '__main__':
    main()
