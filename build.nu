#!/usr/bin/env nu
#
# 可以作为模组使用，也可以直接运行。
# 环境要求：
# * uv

const DACIDIAN_CSV = 'ref/中華語文大辭典全稿-20160620.csv'
const TERRA_YAML = 'ref/terra_pinyin.dict.yaml'
const HANPIN_PARSE_PATCH = 'parse_patch.nuon'
const DALU_PATCH = 'dalu_patch.nuon'

type Dict = table<char: string, pinyin: string>

export def main [] {
  load-dacidian-dict-has-dalu-pinyin
  | tee { length | $'《中華語文大辭典》中收录大陆读音数：($in)' | print }
  | subset-terra
  | tee { length | $'其中在地球拼音的词库中有对应条目的读音数：($in)' | print }
  | patch-dict $HANPIN_PARSE_PATCH
  | py-convert-pinyin
  | patch-dict $DALU_PATCH
  | diff-with-terra-rimedict
  | tee { length | $'其中未收录于地球拼音词库的读音数：($in)' | print }
  | dict-to-rimedict-yaml `./terra_pinyin.dalu.dict.partial.yaml`
  | save -f `out/terra_pinyin.dalu.dict.yaml`
}

def diff-with-terra-rimedict []: Dict -> Dict {
  diff-dicts (open -r $TERRA_YAML | rimedict-to-dict)
}

# 把两个tsv做比较，只留下不一样的行。
# 考虑复杂度，其实是都转成 string 比较的性能更好
# 为测试时的灵活性还是绕绕弯，再转回 Dict
export def diff-dicts [target: Dict]: Dict -> Dict {
  let tgt = $target | dict-to-tsv | lines
  $in | dict-to-tsv | lines | where {|i| not $i in $tgt}
  | str join "\n" | tsv-to-dict
}

# 规范化拼音字符串：来源数据里的 IPA 字母转成普通字母，各类边界符转成空格
def pinyin-sanitize []: list<string> -> list<string> {
  str replace -a -r '[ɡɑɩʋ]' { match $in { 'ɡ' => 'g', 'ɑ' => 'a', 'ɩ' => 'i', 'ʋ' => 'v' } }
  | str replace -a -r "[‘’–—‐‑‒―'-]" ' '
}

# 用pypinyin转换拼音格式
def py-convert-pinyin []: Dict -> Dict {
  merge (
    $in | get pinyin | pinyin-sanitize
    | to json
    | ^uv run pinyin_convert.py
    | from json | wrap pinyin
  )
}

export def patch-dict [patch_file]: Dict -> Dict {
  let patch = open $patch_file | transpose -rd
  $in | update pinyin {|it|
    match ($patch | get --optional $it.char) {
      [$old $new] if $old == $it.pinyin => $new
      _ => $it.pinyin
    }
  }
}

def subset-terra []: Dict -> Dict {
  let terra_chars = (
    open -r $TERRA_YAML
    | rimedict-to-dict
    | get char
  )
  $in | where char in $terra_chars
}

def dict-to-rimedict-yaml [partial: path]: Dict -> string {
  dict-to-tsv
  | [
    (open -r $partial)
    $in
  ] | str join "\n"
}

# 转换回一会儿作为dict.yaml的一部分使用的tsv
export def dict-to-tsv []: Dict -> string {
  # Elegant, but not parallel in nature, thus VERY slow in this case.
  # reduce {|it, acc|
  #   [
  #     $acc
  #     $"($it.char)\t($it.pinyin)"
  #   ] | str join "\n"
  # } 
  each { $"($in.char)\t($in.pinyin)" }
  | str join "\n"
}

export def rimedict-to-dict []: string -> Dict {
  rimedict-to-tsv
  | tsv-to-dict
}

# 安全地把rime的dict.yaml格式读成表格
export def rimedict-to-tsv []: string -> string {
  lines | skip until {$in == '...'} | skip 1 | str join (char nl)
}

# drop prob, no use here
export def tsv-to-dict []: string -> Dict {
  from tsv --flexible --noheaders | rename char pinyin prob
  | default '' pinyin prob
  | reject prob
}

export def load-dacidian-dict-has-dalu-pinyin []: nothing -> Dict {
  open $DACIDIAN_CSV | select 正體字形 大陸漢拼 | rename char pinyin
  | where pinyin != ''
}


## tests

# 确保产物中没有奇怪的字符
export def detect-outliers []: Dict -> Dict {
  $in | where {|i| $i.pinyin | find -r '[^a-z0-5 ]' | is-not-empty}
}

# 确保不存在字数和音节数的错配
export def one-syllable-per-char []: Dict -> Dict {
  $in | insert char_len {|x| $x.char | str length --grapheme-clusters} | update pinyin {split words | length} | where {|x| $x.char_len != $x.pinyin }
}


