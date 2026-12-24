#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 JSON 里的带声调拼音转换为数字声调格式（stdin JSON -> stdout JSON）。

示例:
    wǔ       -> wu3
    nǐ hǎo   -> ni3 hao3
    lǜ       -> lv4     (ü 用 v 表示)

用法:
    输入顶层必须是 list，每个元素是一个带声调拼音字符串。

    uv run pinyin_convert.py < in.json > out.json
    some-json | uv run pinyin_convert.py | from json
"""

import argparse
import json
import re
import sys

from pypinyin.contrib.tone_convert import tone_to_normal, tone_to_tone3
from pypinyin.pinyin_dict import pinyin_dict


_TONE_CHARS = (
    'āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜńňǹḿ'
    'ĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙǕǗǙǛŃŇǸḾ'
)
_PINYIN_RUN = re.compile('[A-Za-züÜ' + _TONE_CHARS + ']+')


def _convert_syllable(s):
    if tone_to_normal(s).replace('ü', 'v').lower() not in _VALID_SYLLABLES:
        return s
    return tone_to_tone3(s, neutral_tone_with_five=True)


def _build_valid_syllables():
    items = (py.strip() for value in pinyin_dict.values() for py in value.split(','))
    normals = (tone_to_normal(py).replace('ü', 'v').lower() for py in items)
    return frozenset(filter(None, normals)) | {'r'}


_VALID_SYLLABLES = _build_valid_syllables()
_MAX_SYLLABLE_LEN = max(map(len, _VALID_SYLLABLES))


def _find_syllable_bounds(text):
    """把一段不含分隔符的拼音切成音节，返回 [(start, end), ...]。

    无解时返回 None。a/o/e 开头的零声母音节如果不在段首，说明它前面
    本应有撇号，所以不把它当作合法的后一个音节。
    """
    normal = tone_to_normal(text).replace('ü', 'v').lower()
    if len(normal) != len(text):
        return None

    n = len(normal)
    # prev[end] = 以 end 结尾的某个合法音节起点；同时也是前缀 end 可达的标记。
    prev = [None] * (n + 1)
    prev[0] = -1
    for end in range(1, n + 1):
        for start in range(max(0, end - _MAX_SYLLABLE_LEN), end):
            cand = normal[start:end]
            if (
                prev[start] is not None
                and cand in _VALID_SYLLABLES
                and not (start and cand[0] in 'aoe')
                and sum(ch in _TONE_CHARS for ch in text[start:end]) <= 1
            ):
                prev[end] = start
                break
    if prev[n] is None:
        return None

    bounds = []
    end = n
    while end:
        bounds.append((prev[end], end))
        end = prev[end]
    return bounds[::-1]


def convert_text(text):
    def convert(match):
        segment = match.group()
        bounds = _find_syllable_bounds(segment) or [(i, i + 1) for i in range(len(segment))]
        return ' '.join(_convert_syllable(segment[s:e]) for s, e in bounds)

    return _PINYIN_RUN.sub(convert, ' '.join(text.split()))


def main():
    ap = argparse.ArgumentParser(description='从 stdin 读取 JSON list，转换带声调拼音后写到 stdout')
    ap.add_argument('--ensure-ascii', action='store_true', help='输出 JSON 时把非 ASCII 转义')
    args = ap.parse_args()

    data = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    if not isinstance(data, list):
        raise SystemExit('输入 JSON 顶层必须是数组')

    data = [convert_text(text) for text in data]
    payload = json.dumps(data, ensure_ascii=args.ensure_ascii, indent=2)
    sys.stdout.buffer.write(payload.encode('utf-8'))


if __name__ == '__main__':
    main()
