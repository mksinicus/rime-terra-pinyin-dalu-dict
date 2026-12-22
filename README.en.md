# Terra Pinyin Mainland Patch

[中文](README.md)

A patch dictionary of Mainland Chinese readings for Terra Pinyin. The pronunciations come from [中華語文大辭典](https://github.com/g0v/moedict-data-csld/blob/master/中華語文大辭典全稿-20160620.csv), with some tweaks to match actual usage.

This dictionary isn't meant to add new words. It only keeps entries that overlap with the latest [Terra Pinyin](https://github.com/rime/rime-terra-pinyin) dictionary (4468 entries), then drops readings Terra Pinyin already has, leaving 2499 entries. Import it as a sub-dictionary:

```yaml
import_tables:
  - terra_pinyin.dalu
```

Characters like 一 and 不 are left without tone sandhi, so it also works great with Gwoyeu Romatzyh input schemas built on Terra Pinyin, such as [fuzy112/rime-romatzyh](https://github.com/fuzy112/rime-romatzyh).

## Building

The build script is hand-written in Nushell and runs cross-platform. Besides Nushell, the only external dependency is uv, which manages the Python environment.

Just run `nu build.nu` to build. The script also ships a few utility commands, available by importing `build.nu` as a module.

## Corrections

The Mainland pinyin in 中華語文大辭典 has a few typos that break pinyin conversion:

| Word | Typo   | Correct |
| ---- | ------ | ------- |
| 芥藍 | gàì lán | gài lán |
| 褪   | tùì     | tuì     |
| 朊   | uǎn     | ruǎn    |

They are listed in [parse_patch.nuon](parse_patch.nuon) and fixed in bulk by the build script. Once corrected, all three are correctly filtered out of the final output.

Some readings found so far don't match what Mainland dictionaries actually give:

| Word | Original | Current |
| ---- | -------- | ------- |
| 呱   | gua3     | gua1    |

These are listed in [dalu_patch.nuon](dalu_patch.nuon) and fixed by the build script as well.
