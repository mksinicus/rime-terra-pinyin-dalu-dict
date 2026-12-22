# AGENTS.md

## 发布打包

release zip 只包含以下 4 个文件，且为扁平结构（包内不带目录）：

- `README.md`
- `README.en.md`
- `LICENSE`
- `terra_pinyin.dalu.dict.yaml`（取自 `out/`）

流程：

1. 版本号取自 `terra_pinyin.dalu.dict.partial.yaml` 头部的 `version`（`YYYY.MM.DD`）。
2. 运行 `nu build.nu` 生成 `out/terra_pinyin.dalu.dict.yaml`；产物头部会继承该版本号。
3. 把这 4 个文件复制到临时目录，在该目录中打包，输出到仓库根目录：

   ```sh
   mkdir /tmp/rime-terra-dalu-release
   cp README.md README.en.md LICENSE out/terra_pinyin.dalu.dict.yaml /tmp/rime-terra-dalu-release/
   # 在临时目录内执行
   7z a -tzip <repo>/rime-terra-pinyin-dalu-dict-<version>.zip README.md README.en.md LICENSE terra_pinyin.dalu.dict.yaml
   ```

4. 用 `7z l <zip>` 确认包内只有这 4 个文件、无目录。
5. 清理临时目录。
