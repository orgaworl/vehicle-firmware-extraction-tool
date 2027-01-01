# ecux

> English documentation: [README.md](README.md)

一个汽车 ECU 固件容器提取与分析工具，可将各类复杂汽车固件格式统一转换为 Intel HEX `.hex`、Motorola S-record `.s19` 或二进制 `.bin`。

工具优先基于文件头与内容特征识别输入类型，必要时再回退到文件后缀。

## 支持格式

| 类型 | 后缀 | 识别特征 | 处理方式 |
| --- | --- | --- | --- |
| VAG/Bosch SGO | `.sgo` | `SGML Object File` | 解析元数据与烧写块，自动尝试 BCB Type1 解码 |
| TI MATT / RPRC | `.matt`、`.bin` | `MATT` + `MSTR@0x400` | 解析 `MSTR` 主表及各 `RPRC` 子镜像段 |
| SGM | `.sgm` | `DATENBLOCK` | 去除 MIME 头并 Base64 解码带地址数据块 |
| ODX | `.odx`、`.odx-f` | `FLASHDATA` | 提取 `DATA` 十六进制载荷并按连续地址布局 |
| FRF | `.frf`、`.frf-f` | 解密后为 ZIP | 密钥解密并展开 ZIP，继续解析内部 ODX/SGM |
| 压缩包 | `.zip`、`.tar`、`.tgz`、`.tar.gz`、`.tbz`、`.tbz2`、`.tar.bz2`、`.txz`、`.tar.xz`、`.7z`、`.rar` | 压缩包魔数 | 展开成员并继续解析内部 `.odx`、`.odx-f`、`.sgm` |
| Motorola S-record | `.mot`、`.s19`、`.srec` | `S1`/`S2`/`S3` 记录 | 校验字节计数与校验和，重组地址段 |
| Intel HEX | `.hex`、`.ihex` | `:LLAAAATT...` 记录 | 校验校验和，支持 `02`/`04` 扩展地址记录 |
| 原始二进制 | `.bin`、`.sox`、`.stt`、`.iso`、`.zzz`、`.xsl`、`.txt` | 按后缀回退 | 按指定基地址载入原始字节并转换输出 |

## 安装

- Python `>= 3.10`
- [`uv`](https://github.com/astral-sh/uv)
- 可选：`7z` / `7zz` / `7za`，仅解压 `.7z` 和 `.rar` 时需要

通过 `uv tool install` 全局安装：

```bash
# 从 GitHub 安装
uv tool install git+https://github.com/orgaworl/vehicle-firmware-extraction-tool.git

# 或从本地仓库安装
uv tool install .
```

本地开发运行：

```bash
uv sync
uv run ecux --help
```

## 使用方法

```bash
# 提取 SGO，默认输出 Intel HEX
ecux firmware/VW/example.sgo

# 指定输出为 S19 或 BIN
ecux firmware/VW/example.sgo --output-format s19
ecux firmware/VW/example.sgo --output-format bin

# 提取 SGM
ecux firmware/VW/example.sgm

# 提取 ODX，指定输出目录与最小数据阈值
ecux firmware/AUDI/example.odx -o extracted/audi_odx
ecux firmware/AUDI/example.odx --odx-min-data-size 0x10

# 提取 TI MATT/RPRC 多核镜像，自动识别 .bin 文件头
ecux firmware/TI/LRR2_TI_ARM_0x00000000.bin --output-format hex

# 转换原始二进制文件，必须指定 --base
ecux firmware/ECU/raw.bin --base 0x00158000 --output-format hex

# 查看版本号或完整命令行帮助
ecux --version
ecux --help
```

## 致谢与许可

- 本项目包含的 `src/ecux/data/frf.key` 来自 [`VW_Flash`](https://github.com/bri3d/VW_Flash)，用于 FRF 容器解密。
- 本项目基于 [MIT License](LICENSE) 开源。
