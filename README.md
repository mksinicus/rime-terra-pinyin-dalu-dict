# 地球拼音·大陆 - Terra Pinyin Mainland Patch

[English](README.en.md)

为地球拼音词库打补丁的中国大陆读音词库，读音提取自《[中華語文大辭典](https://github.com/g0v/moedict-data-csld/blob/master/中華語文大辭典全稿-20160620.csv)》，基于实际情况有部分修改。

本词表目的并非新增词汇，所以与最新版本的[地球拼音](https://github.com/rime/rime-terra-pinyin)词库取交集，得到4468行；然后去除地球拼音词库已经包含的读音，得2499行。使用方式为作为子词典导入：

```yaml
import_tables:
  - terra_pinyin.dalu
```

一、不 等字不变调的处理方法使其也适合用于基于地球拼音的国语罗马字输入方案，
如 [fuzy112/rime-romatzyh](https://github.com/fuzy112/rime-romatzyh)。

## 构建

我的构建脚本用Nushell手工编写，可跨平台运行。除Nushell外唯一的外部依赖是uv，用来管理项目的Python环境。

直接运行 `nu build.nu` 即可构建。构建脚本里有一些工具命令，以模组形式导入 `build.nu` 即可使用。

## 修正

《中華語文大辭典》中收录的大陆拼音存在几个影响拼音格式转换的拼写错误：

| 词   | 错误写法 | 正确写法 |
| ---- | -------- | -------- |
| 芥藍 | gàì lán  | gài lán  |
| 褪   | tùì      | tuì      |
| 朊   | uǎn      | ruǎn     |

收录于 [parse_patch.nuon](parse_patch.nuon)， 构建脚本进行了批量修正。修正后，这三项皆被构建脚本顺利排除在最终产物之外。

以下是目前为止发现的不符合大陆词典实际注音的：

| 词  | 原写法 | 现写法 |
| --- | ------ | ------ |
| 呱  | gua3   | gua1   |

收录于 [dalu_patch.nuon](dalu_patch.nuon)，也在构建脚本进行批量修正。
