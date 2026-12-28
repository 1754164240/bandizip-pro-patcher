# Bandizip Edition 判定逻辑：逆向分析与本地补丁实验

[![version](https://img.shields.io/badge/release-v3.1.0-2f81f7)](https://github.com/1754164240/bandizip-pro-patcher/releases/latest)
[![target](https://img.shields.io/badge/Bandizip-8.03%20(build%2095583)-58a6ff)](#兼容性)
[![platform](https://img.shields.io/badge/Windows-x64-0078d4)](#快速开始)

面向 **Bandizip 8.03 (build 95583, x64，PE FileVersion 8.3.0.1)** 的逆向工程笔记与本地实验工具。

项目记录程序内部 edition 状态字段的定位、对象布局与解码方式，并附带一个可校验、可还原的原地补丁工具，用来练习 PE 结构分析、x64 反汇编、调用约定和运行时内存观测。工具完全离线运行，不发送网络请求，也不读写账号数据。

> 纯技术研究项目：目标函数、字段偏移、解码公式、补丁字节与验证数据全部写在 [工作原理](#工作原理) 里，可自行复现。

![补丁器界面](ui.png)

---

## 工具能力

- **原地修改**：只替换 `0x2BB40` 函数开头 72 字节，不新增节、不改 PE 头、文件大小不变；
- **多种入口**：图形界面、命令行（`/patch` `/restore` `/quiet`）、Python 脚本（无需 .NET）；
- **安装目录定位**：注册表 `ProgramFolder` → `App Paths` → 运行中进程 → `%ProgramFiles%\Bandizip`，也可手动选择或把文件夹拖进窗口；
- **版本保护**：状态机区分「官方原版 / 已写入补丁 / 未识别」，未识别的文件一律禁用按钮、不写任何字节；
- **可还原**：首次写入前生成 `Bandizip.exe.bak`，还原时用备份覆盖并校验 SHA256；旧版本残留的 `.bak` 自动改名归档为 `Bandizip.exe.bak.<hash8>.bak`，不会覆盖；
- **可选关闭更新检查**：图形界面默认勾选把 `HKCU\Software\Bandizip` 下的 `update` / `updateChk` / `updateBeta` 置 `0`，避免本地文件被自动升级覆盖；取消勾选则不改动注册表；
- **可验证**：`apply_patch.py --check` 查文件状态；`tools/verify.py` 通过 Frida 只读读取运行中的字段值。

---

## 兼容性

| Bandizip 版本 | 状态 | 说明 |
|---|---|---|
| **8.03** (build 95583；PE FileVersion 8.3.0.1) | ✅ 当前支持 | 本项目 v3.1.0 起支持，修改点 `0x2BB40` |
| 8.02 (build 95125；PE FileVersion 8.2.0.1) | ⚠️ 仅历史版 | 修改点 `0x2D180`，请用 [v3.0.1](https://github.com/1754164240/bandizip-pro-patcher/releases/tag/v3.0.1) |
| 8.0.0.1 (FileVersion，build 94496) | ⚠️ 仅历史版 | 修改点 `0x2CC50`，请用 [v2.0.0](https://github.com/1754164240/bandizip-pro-patcher/releases/tag/v2.0.0) |
| 7.47.0.1 (FileVersion，build 71912) | ⚠️ 仅历史版 | 内部结构完全不同（修改点 `0x1316C0`），请用 [v1.0.0](https://github.com/1754164240/bandizip-pro-patcher/releases/tag/v1.0.0) |
| 其它版本 | ❌ 不支持 | 状态显示「未识别的版本」，不会写入任何字节 |

> 版本号有两个口径：卸载项 `DisplayVersion` 是产品版本（8.03 / 8.02），`Bandizip.exe` 资源里的 `FileVersion` 是内部版本（8.3.0.1 / 8.2.0.1）。

---

## 下载与脚本用法

前往 **[Releases](https://github.com/1754164240/bandizip-pro-patcher/releases/latest)** 下载：

| 文件 | 说明 |
|---|---|
| `BandizipPatcher.exe` | 图形化本地补丁工具（约 20 KB，需 .NET Framework 4.x） |
| `SHA256SUMS.txt` | 校验和 |

也可以直接克隆仓库使用 `apply_patch.py`（Python 版，无需 .NET）：

```bash
git clone https://github.com/1754164240/bandizip-pro-patcher.git
cd bandizip-pro-patcher
python apply_patch.py --check    # 只检测状态，不写文件
python apply_patch.py            # 对已安装副本写入实验补丁
python apply_patch.py --restore  # 从 .bak 还原原始文件
```

---

## 快速开始

1. 双击 `BandizipPatcher.exe`（会请求管理员权限，因为要写 `Program Files`）；
2. 程序自动定位安装目录；找不到时点「浏览…」手动选，或把安装文件夹**拖进窗口**；
3. 状态框显示 `版本 8.3.0.1 (8.03)  状态：官方原版，可以打补丁`；
4. 点 **一键打补丁** → 确认，程序会：结束运行中的 Bandizip → 备份 `Bandizip.exe.bak` → 写入 72 字节补丁 → 校验 SHA256 → 可选关闭更新检查 → 自动启动 Bandizip。

需要还原时点 **还原官方原版**，用 `.bak` 覆盖回去并校验哈希。

| 状态 | 含义 | 可用操作 |
|---|---|---|
| 官方原版 | 哈希或函数特征匹配 8.03（FileVersion 8.3.0.1） | 写入实验补丁 |
| 已写入补丁 | 哈希等于本地补丁结果（界面显示为已打补丁状态） | 还原 |
| 未识别的版本 / 文件 | 其它版本或已被其它工具修改 | 全部禁用，不会写入任何字节 |

---

## 命令行 / 批处理

```
BandizipPatcher.exe                                    启动图形界面
BandizipPatcher.exe "D:\Program Files\Bandizip" /patch   /quiet
BandizipPatcher.exe "D:\Program Files\Bandizip" /restore /quiet
BandizipPatcher.exe /patch /quiet                      不带目录 = 自动检测
```

| 参数 | 作用 |
|---|---|
| `/patch`（默认） | 写入实验补丁 |
| `/restore` | 从备份还原原始文件 |
| `/silent` | 执行完弹提示框（60 秒自动关闭） |
| `/quiet` | 完全静默，用退出码表示结果（`0` 成功 / `1` 失败） |

也支持把安装文件夹或 `Bandizip.exe` 拖到 exe 图标上直接执行；Python 脚本同样接受安装目录参数。

---

## 更新记录

### v3.1.0 — 跟踪 Bandizip 8.03 (build 95583)

8.03 仍是 config / app / license 三个单例的结构，字段偏移不变，但编译器重排了目标函数：mapper 函数体从 `0x22D` 缩到 `0x138`，版本串比较变成内联 `memcmp`，`std::wstring::assign` 变成 3 参形式（`wcslen` 被提到调用点），所有 RVA 再次漂移。重新定位结果：

| 项 | 8.02 (FileVersion 8.2.0.1) | 8.03 (FileVersion 8.3.0.1) |
|---|---|---|
| edition mapper（**修改点**） | `0x2D180` | **`0x2BB40`**（函数体 `0x138` 字节） |
| config 单例 getter | `0x2CE10` (base+0x5524F0) | `0x2B820` (base+0x5424F0) |
| app 单例 getter | `0x24C80` (base+0x551E20) | `0x243D0` (base+0x541E10) |
| license 对象 getter | `0x5EBA0` (base+0x552730) | `0x5FDB0` (base+0x542730) |
| 版本串写入 | `0x20E30` `assign(this, src)` 2 参 | `0x205E0` `assign(this, src, count)` **3 参** |
| edition → 显示名 | `0x2CD70` | `0x2B780` |
| edition 解码小工具 | `0x2B480` | `0x2A020` |
| 字段偏移 | `config+0x168` / `app+0x10` / `lic+0x28,0x50,0x58,0x60` | 不变 |

- 补丁体 72 字节：调用 3 参 `assign` 前显式 `mov r8d,3`，其余逻辑同前；仍在原函数 `0x138` 字节范围内；
- `0x2BB40` 的 4 个调用点（`0x2BD48` / `0x3DC79` / `0x4DA2A` / `0x98907`）都从 config getter `0x2B820` 取 `this`；
- 图形工具 v3.1.0、`apply_patch.py`、`tools/verify.py` 更新到 8.03；`tools/build_patch.py` 保留三套 profile（`8.3.0.1` / `8.2.0.1` / `8.0.0.1`，别名 `8.03` / `8.02` / `8.0`）；
- 从旧版升级后首次写入补丁，旧版原始文件的 `.bak` 自动归档为 `Bandizip.exe.bak.<hash8>.bak`。

### v3.0.1 — 版本号口径更正（8.02）

产品版本号以卸载项 `DisplayVersion` 为准（8.02），PE 资源 `FileVersion` 是 8.2.0.1；工具标题/状态栏/提示统一写成 `8.02 (8.2.0.1)`，补丁字节与识别逻辑不变。

### v3.0.0 — 跟踪 Bandizip 8.02 (build 95125)

8.02 仍是 8.0 的「config / app / license 三单例」结构，字段偏移不变，但 RVA 全部漂移：mapper `0x2D180`、config getter `0x2CE10`、app getter `0x24C80`、license getter `0x5EBA0`、assign `0x20E30`。补丁体 64 字节（2 参 assign），修改点 `0x2D180`。

### v2.0.0 — 跟踪 Bandizip 8.0.0.1 (build 94496)

8.0 把 edition 相关字段拆到三个全局单例，7.47 的修改点 `0x1316C0` 不再存在。修改点为 `0x2CC50`，补丁体 64 字节。

---

## 工作原理

8.03（FileVersion 8.3.0.1）中 edition 相关的三个单例（RVA 均为文件内偏移，基址 `0x140000000`）：

| RVA | 作用 |
|---|---|
| `0x2BB40` | **edition 计算函数**（config 单例成员，本工具的修改点，函数体 `0x138` 字节） |
| `0x2B820` | config 单例 getter（`base+0x5424F0`） |
| `0x243D0` | app 单例 getter（`base+0x541E10`） |
| `0x5FDB0` | license 对象 getter（`base+0x542730`） |
| `0x205E0` | `std::wstring::assign(this, const wchar_t*, size_t)` |
| `0x2B780` | edition 数值 → 显示名（`Standard` / `Professional` / `Enterprise`） |
| `0x2A020` | edition 解码小工具（各处比较前调用） |

关键字段：

| 对象 | 偏移 | 含义 |
|---|---|---|
| config 单例 | `+0x168` | edition 混淆后的枚举值 |
| app 单例 | `+0x10` | `std::wstring` 版本标识串（`STD` / `PRO` / `ENT`） |
| license 对象 | `+0x28` | 解析出的版本标识串（`PRO` / `ENT` / `PRV`） |
| license 对象 | `+0x50` / `+0x58` / `+0x60` | 解析结果：32 字符数据 / 时间戳 / 状态串（`"ok"`） |

`0x2BB40` 做的事（8.03 的编译器把它排得更紧凑）：

1. 取 license 对象（`0x5FDB0`），内联比较 `license+0x60` 是否等于 `"ok"`（逐字符 `'o'`、`'k'`、`0`）；是则取 `license+0x28` 的字符串，否则使用空串；
2. 取 app 单例（`0x243D0`），`wcslen` 后调用 3 参 `assign(app+0x10, 字符串, 长度)`；
3. 内联比较 `app+0x10` 是否等于 `"PRO"`（长度 3 + `memcmp`）⇒ `config+0x168 = 0x3D4`；否则比较 `"ENT"` ⇒ `0x1B20`；否则写入 `"STD"` 并置 `0x98`；
4. 尾调用释放 `config+0x60` 的临时字符串。

混淆值的解码公式：

```
out = ((v >> 1) & 0x55555555) | ((v & 0xd5555555) << 1)

v=0x98    -> out=100    -> 显示名 "Standard"
v=0x3D4   -> out=1000   -> 显示名 "Professional"
v=0x1B20  -> out=10000  -> 显示名 "Enterprise"
```

全新安装时 `HKLM\SOFTWARE\Bandizip\Edition=STD`，`config+0x168` 保持 `0x98`，解码为 `100`，映射到 `Standard`。显示名函数 `0x2B780` 只按这个解码值做整数分支，因此该字段是观测 edition 状态最直接的入口。

### 实验补丁内容

把 `0x2BB40` 函数开头 72 字节替换为如下本地实验逻辑：将 `app+0x10` 写成 `L"PRO"`、将 `config+0x168` 写成 `0x3D4`，并返回 `L"PRO"` 指针。代码 58 字节 + 对齐 + 数据槽，全部落在原函数 `0x138` 字节范围内，**不新增节、不改 PE 头、文件大小不变**：

```asm
push rbx
sub  rsp, 0x20                  ; x64 shadow space
mov  rbx, rcx                   ; this = config 单例
call 0x243D0                    ; app = getApp()
lea  rcx, [rax+0x10]
lea  rdx, [rip+0x2BB80]         ; L"PRO"（0x2BB80 = 0x2BB40+0x40，函数内数据槽）
mov  r8d, 3                     ; 8.03 的 assign 是 3 参：长度显式传入
call 0x205E0                    ; app->edition_str = L"PRO"
mov  dword [rbx+0x168], 0x3D4   ; 写入 edition 枚举值 0x3D4
lea  rax, [rip+0x2BB80]         ; 返回值仍是版本串指针
add  rsp, 0x20
pop  rbx
ret
```

对应的 72 字节：

```
53 48 83 EC 20 48 89 CB E8 83 88 FF FF 48 8D 48 10 48 8D 15 28 00 00 00
41 B8 03 00 00 00 E8 7D 4A FF FF C7 83 68 01 00 00 D4 03 00 00 48 8D 05 0C 00 00 00
48 83 C4 20 5B C3 00 00 00 00 00 00 50 00 52 00 4F 00 00 00
```

设计要点：

- 复用程序自身的 `std::wstring::assign`（`0x205E0`），按 8.03 编译器的实际用法传 `(this, L"PRO", 3)`，不手工拼 `std::wstring` 内存布局；
- `sub rsp,0x20` 必须保留，否则会踩坏调用者栈帧；
- 只用 RIP 相对寻址，天然兼容 ASLR；
- `0x2BB40` 的全部调用点（`0x2BD48` / `0x3DC79` / `0x4DA2A` / `0x98907`）都从 config getter `0x2B820` 取 `this` 放进 `rcx`，写 `this+0x168` 不会误伤别的对象；
- 返回值保持为版本串指针，兼容调用方可能的读取；
- 修改后原 Authenticode 数字签名失效，这是修改已签名 PE 代码节的预期结果。

### 运行时验证（Frida，实机 8.03 / FileVersion 8.3.0.1）

基准文件（只读探针，hook `0x2BB40` 返回时读取，不修改进程）：

```
mapper 的 this == config getter(0x2B820) 的返回值
edition_raw     = 0x98
edition_decoded = 100           # -> "Standard"
app+0x10        = "STD"
窗口标题        = "… - Bandizip (Standard)"
```

写入实验补丁后（启动补丁后的 `Bandizip.exe` 再附加读取）：

```
edition_raw     = 0x3d4
edition_decoded = 1000          # -> "Professional"
app+0x10        = "PRO"
license+0x60    = "ok"
窗口标题        = "chipgenius-main.zip - Bandizip (Professional)"
```

---

## 文件清单

```
BandizipPatcher.exe       图形化本地补丁工具（Release 附件）
apply_patch.py            Python 版补丁脚本（--check / --restore）
src/BandizipPatcher.cs    图形工具源码（C# 5）
src/app.manifest          管理员权限清单
tools/build_patch.py      补丁字节生成/自校验（8.03 / 8.02 / 8.0 三套 profile，capstone 反汇编复核）
tools/verify.py           Frida 附加运行中的 Bandizip 8.03（8.3.0.1），只读读取 edition 字段实际值
tools/pe_util.py          PE 节表 / RVA 换算 / 引用扫描小工具
ui.png                    工具界面截图（v3.1.0，8.03 基准状态）
bandizip-standard.png     8.03 基准状态的界面记录
bandizip-professional.png 8.03 写入本地补丁后的界面记录（用于确认字段写入生效）
```

自行编译（无需 Visual Studio，用系统自带 csc）：

```
csc /nologo /target:winexe /platform:x64 /codepage:65001 ^
    /win32manifest:src\app.manifest /optimize+ /out:BandizipPatcher.exe ^
    src\BandizipPatcher.cs
```

---

## 常见问题

**Q：提示「未识别的版本」，不能写入？**
工具只针对 `8.03 (build 95583, FileVersion 8.3.0.1)` 的原始文件哈希与函数特征；其它版本请在「兼容性」表里找对应的历史版本工具。

**Q：还支持 8.02 / 8.0 / 7.47 吗？**
当前版本只针对 8.03。8.02 请用 v3.0.1，8.0.0.1 请用 v2.0.0，7.47.0.1 请用 v1.0.0 —— 各版本 RVA 与调用约定不同（例如 8.03 的 `assign` 是 3 参），旧工具往新版本写会损坏文件。

**Q：更新/重装后补丁被覆盖了怎么办？**
升级会覆盖 `Bandizip.exe`，重新运行工具即可；若希望避免自动升级覆盖本地文件，可保留默认勾选的「同时关闭自动更新」（写入 `HKCU\Software\Bandizip` 的 `update` / `updateChk` / `updateBeta`）。

**Q：能还原吗？**
可以。工具在首次写入补丁时生成 `Bandizip.exe.bak`，点「还原官方原版」或执行 `apply_patch.py --restore` 即可；还原后会校验哈希是否回到官方值 `13FACE43…91EED0B`。

**Q：目录里以前留下的 8.02 / 8.0 / 7.47 备份会被覆盖吗？**
不会。检测到 `.bak` 不是 8.03 官方哈希时，会先把它改名成 `Bandizip.exe.bak.<hash8>.bak` 归档，再写新备份（例如 8.02 原始文件 → `Bandizip.exe.bak.3e956e4d.bak`）。

**Q：`tools/verify.py` 会修改运行中的进程吗？**
不会。它只通过 Frida 附加并读取 `config` / `app` / `license` 对象字段，不注册写操作，也不改变任何状态。

**Q：杀软报毒？**
补丁改变了已签名程序的代码段字节，原 Authenticode 签名失效，这是预期现象。项目全部源码公开可审计；请仅在自己的研究环境中自行评估是否运行。

**Q：会影响 `bz.exe`、Bandiview、Uninstall.exe 吗？**
不会，只修改 `Bandizip.exe`。

---

## 校验和

| 版本 | SHA256 |
|---|---|
| 官方原版 8.03 (FileVersion 8.3.0.1) | `13FACE43D3A596D7650AE8A5BEA8F6BDFC9090F24C2ACC872B233B39891EED0B` |
| 写入补丁后 8.03 (FileVersion 8.3.0.1) | `7DD441006FA5DE85E1E7C7C901B829950EC452C9F77FC8C9A744C51629EF1508` |
| 官方原版 8.02 (FileVersion 8.2.0.1，v3.0.x 历史) | `3E956E4D13637B9117AE6A06847A7A8285537B7CB3F27A2FD379DEB9186956C2` |
| 写入补丁后 8.02 (FileVersion 8.2.0.1，v3.0.x 历史) | `963252567684D04FF275DA66FD0463308899A62BB00A7F0735AE4E62720B89B9` |
| 官方原版 8.0.0.1（FileVersion，v2.x 历史） | `0DB028801BE25ED547B80224A9C06D76165DB67F58D3DAB6D1B1AAFFE6CCDA3F` |
| 写入补丁后 8.0.0.1（v2.x 历史） | `E7180EFB32EDCD2C93776D61B33B90D55127CA92A5AE638D25A4E9A6163D9BC4` |
| 官方原版 7.47.0.1（v1.x 历史） | `2D733A26500A8CFF7DB04291C396B3D48E9D7275753E2A06BF3564C9F9591DC8` |

---

## 免责声明

本项目仅供**逆向工程与软件安全学习**使用，不得用于任何商业用途或二次分发修改后的程序文件。
Bandizip 是 Bandisoft International Inc. 的商业软件，请购买正版使用：<https://www.bandisoft.com/bandizip/>。
使用者应自行承担因使用本项目产生的一切后果，作者不对任何直接或间接损失负责。
