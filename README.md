# Bandizip 离线注册补丁器

[![version](https://img.shields.io/badge/release-v3.0.1-2f81f7)](https://github.com/1754164240/bandizip-pro-patcher/releases/latest)
[![target](https://img.shields.io/badge/Bandizip-8.02%20(build%2095125)-58a6ff)](#兼容性)
[![platform](https://img.shields.io/badge/Windows-x64-0078d4)](#快速开始)

给 **Bandizip 8.02 (build 95125, x64，PE FileVersion 8.2.0.1)** 用的离线授权补丁：把 Standard 版切成 **Professional**，不联网、不要序列号、不需要注册机。改的是程序里那段 edition 判定逻辑（原地 64 字节），随时可以一键还原成官方原版。

> 纯逆向练习项目：补丁点、解码公式、汇编清单全部写在 [工作原理](#工作原理) 里，可自行复现。

![Bandizip 补丁器界面](ui.png)

---

## 打补丁前后

| Bandizip (Standard) | Bandizip (Professional) |
|---|---|
| ![打补丁前](bandizip-standard.png) | ![打补丁后](bandizip-professional.png) |

---

## 特性

- **原地打补丁**：只改 `0x2D180` 函数开头 64 字节，不新增节、不改 PE 头、文件大小不变；
- **三种用法**：图形界面（一键）、命令行（`/patch` `/restore` `/quiet`）、Python 脚本（无需 .NET）；
- **自动定位**：注册表 `ProgramFolder` → `App Paths` → 运行中进程 → `%ProgramFiles%\Bandizip`，也能手动选或把文件夹拖进窗口；
- **不会误伤**：状态机识别「官方原版 / 已破解 / 未识别」，未识别版本一律禁用按钮、不写任何字节；
- **可还原**：首次打补丁生成 `Bandizip.exe.bak`，一键还原并校验哈希；旧版本残留的 `.bak` 会自动改名归档（`Bandizip.exe.bak.<hash8>.bak`），不会覆盖；
- **防回滚**：默认把 `update` / `updateChk` / `updateBeta` 关掉，避免自动更新把补丁冲掉；
- **可验证**：`apply_patch.py --check` 查状态，`tools/verify.py` 用 Frida 读运行中的 edition 实际值。

---

## 兼容性

| Bandizip 版本 | 支持 | 说明 |
|---|---|---|
| **8.02** (build 95125；PE FileVersion 8.2.0.1) | ✅ | 本项目 v3.0.0 起支持、v3.0.1 更正版本号，补丁点 `0x2D180` |
| 8.0.0.1 (FileVersion，build 94496) | ⚠️ 仅历史版 | 补丁点 `0x2CC50`，请用 [v2.0.0](https://github.com/1754164240/bandizip-pro-patcher/releases/tag/v2.0.0) |
| 7.47.0.1 (build 71912) | ⚠️ 仅历史版 | 授权结构完全不同（补丁点 `0x1316C0`），请用 [v1.0.0](https://github.com/1754164240/bandizip-pro-patcher/releases/tag/v1.0.0) |
| 其它版本 | ❌ | 状态显示「未识别的版本」，不会写入任何字节 |

---

## 下载

前往 **[Releases](https://github.com/1754164240/bandizip-pro-patcher/releases/latest)** 下载：

| 文件 | 说明 |
|---|---|
| `BandizipPatcher.exe` | 图形化一键补丁器（约 20 KB，需 .NET Framework 4.x，Windows 10/11 自带） |
| `SHA256SUMS.txt` | 校验和 |

也可以直接克隆仓库，用 `apply_patch.py`（Python 版，无需 .NET）：

```bash
git clone https://github.com/1754164240/bandizip-pro-patcher.git
cd bandizip-pro-patcher
python apply_patch.py --check    # 只检测状态
python apply_patch.py            # 打补丁
python apply_patch.py --restore  # 还原官方原版
```

---

## 快速开始

1. 双击 `BandizipPatcher.exe`（会弹出 UAC 请求管理员权限，因为要写 `Program Files`）；
2. 程序自动定位安装目录；找不到时点「浏览…」手动选，或把安装文件夹**拖进窗口**；
3. 状态框显示 `版本 8.2.0.1 (8.02)  状态：官方原版，可以打补丁`；
4. 点 **一键打补丁** → 确认，程序会：结束运行中的 Bandizip → 备份 `Bandizip.exe.bak` → 写入 64 字节补丁 → 校验 SHA256 → 关闭自动更新 → 自动启动 Bandizip。

需要还原时点 **还原官方原版**，用 `.bak` 覆盖回去并校验哈希。

| 状态 | 含义 | 可用操作 |
|---|---|---|
| 官方原版 | 哈希或函数特征匹配 8.02（FileVersion 8.2.0.1） | 打补丁 |
| 已破解（Professional） | 哈希等于补丁版 | 还原 |
| 未识别的版本 / 文件 | 其它版本或已被篡改 | 全部禁用，不会写入任何字节 |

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
| `/patch`（默认） | 打补丁 |
| `/restore` | 还原官方原版 |
| `/silent` | 执行完弹提示框（60 秒自动关闭） |
| `/quiet` | 完全静默，用退出码表示结果（`0` 成功 / `1` 失败） |

也支持把安装文件夹或 `Bandizip.exe` 拖到 exe 图标上直接执行。

---

## 更新记录

### v3.0.1 — 版本号更正为 8.02

上一版把 Windows 资源里的 PE `FileVersion`（8.2.0.1）当成了产品版本号。实际上官方产品版本是 **8.02**（卸载项 `DisplayVersion=8.02`），PE 内部仍是 8.2.0.1 —— 两个都对，只是口径不同。本版统一对外写法为 **Bandizip 8.02 (build 95125, FileVersion 8.2.0.1)**：

- 补丁器标题、状态栏、错误提示改为 `v3.0.1 (适用于 8.02)` / `版本 8.2.0.1 (8.02)`；版本识别仍按 `FileVersion` 前缀 `8.2` 匹配，逻辑不变，补丁字节不变；
- `apply_patch.py`、`tools/build_patch.py`（新增别名 `8.02`）、README、Release 说明同步更正；`ui.png` 用 v3.0.1 重拍；
- 已装好的补丁版无需重打：补丁版哈希仍是 `96325256…20B89B9`，与 v3.0.0 相同。

### v3.0.0 — 适配 Bandizip 8.02 (build 95125)

8.02 仍然是 8.0 那套「config / app / license 三个单例」结构，字段偏移也没变，但代码整体重排，所有 RVA 都漂移了。重新定位后逐项核对：

| 项 | 8.0.0.1 | 8.02 (FileVersion 8.2.0.1) |
|---|---|---|
| edition mapper（补丁点） | `0x2CC50` | **`0x2D180`** |
| config 单例 getter | `0x2C8E0` (base+0x53F4E0) | `0x2CE10` (base+0x5524F0) |
| app 单例 getter | `0x24C10` (base+0x53EE30) | `0x24C80` (base+0x551E20) |
| license 对象 getter | `0x5E5A0` (base+0x53F720) | `0x5EBA0` (base+0x552730) |
| `std::wstring::assign` | `0x20DC0` | `0x20E30` |
| edition → 显示名 | `0x2C840` | `0x2CD70` |
| edition 解码小工具 | `0x2AF50` | `0x2B480` |
| 字段偏移 | `config+0x168` / `app+0x10` / `lic+0x28,0x50,0x58,0x60` | 不变 |

- 补丁器与 `apply_patch.py` 换成 8.2 的 RVA、特征码、哈希；补丁体重新生成（64 字节，仍在原函数 `0x22D` 字节范围内）；
- 旧备份自动归档：从 8.0 升到 8.2 后首次打补丁，原 `Bandizip.exe.bak`（8.0 原版）改名为 `Bandizip.exe.bak.0db02880.bak`，再为 8.2 生成新备份；
- `tools/build_patch.py` 改为多版本 profile（8.2.0.1 / 8.0.0.1 均可复算补丁字节），`tools/verify.py` 适配 8.2；
- README 截图全部在 8.02（FileVersion 8.2.0.1）上重拍。

### v2.0.0 — 适配 Bandizip 8.0.0.1 (build 94496)

Bandizip 8.0 把授权状态从「app 对象上的几个字符串」拆成了 **config / app / license 三个全局单例**，7.47 的补丁点 `0x1316C0` 在 8.0 里不存在。v2.0.0 基于 8.0.0.1 重新做了静态逆向 + Frida 运行时验证，补丁点 `0x2CC50`。

---

## 工作原理

8.02（FileVersion 8.2.0.1）的授权相关单例（RVA 均为文件内偏移，基址 `0x140000000`）：

| RVA | 作用 |
|---|---|
| `0x2D180` | **edition 计算函数**（config 单例成员，本补丁的修改点，函数体 `0x22D` 字节） |
| `0x2CE10` | config 单例 getter（`base+0x5524F0`） |
| `0x24C80` | app 单例 getter（`base+0x551E20`） |
| `0x5EBA0` | license 对象 getter（`base+0x552730`） |
| `0x20E30` | `std::wstring::assign(const wchar_t*)` |
| `0x2CD70` | edition 数值 → 显示名（Standard / Professional / Enterprise） |
| `0x2B480` | edition 解码小工具（各处比较前调用） |

关键字段：

| 对象 | 偏移 | 含义 |
|---|---|---|
| config 单例 | `+0x168` | edition 混淆值 |
| app 单例 | `+0x10` | `std::wstring` 版本串（`STD` / `PRO` / `ENT`） |
| license 对象 | `+0x28` | 授权里的版本串（`PRO` / `ENT` / `PRV`） |
| license 对象 | `+0x50` / `+0x58` / `+0x60` | 授权码 / 时间戳 / 状态（`ok` 表示有效） |

`0x2D180` 做的事：读 license 的 `+0x60` 判断是否 `"ok"`，把 `+0x28` 的版本串拷进 `app+0x10`，再与 `L"PRO"` / `L"ENT"` 比较，最后把混淆后的 edition 写进 `config+0x168`：

```
out = ((v >> 1) & 0x55555555) | ((v & 0xd5555555) << 1)

STD -> v=0x98   -> out=100   -> Standard
PRO -> v=0x3D4  -> out=1000  -> Professional
ENT -> v=0x1B20 -> out=10000 -> Enterprise
```

未注册时 `HKLM\SOFTWARE\Bandizip\Edition=STD`，`config+0x168` 保持 `0x98` ⇒ 标题/状态显示 Standard。

### 补丁内容

把 `0x2D180` 函数开头 64 字节替换为自写逻辑（代码 56 字节 + 数据槽 `L"PRO"`，全部落在原函数 `0x22D` 字节范围内，**不新增节、不改 PE 头、文件大小不变**）：

```asm
push rbx
sub  rsp, 0x20                  ; x64 shadow space
mov  rbx, rcx                   ; this = config 单例
call 0x24C80                    ; app = getApp()
lea  rcx, [rax+0x10]
lea  rdx, [rip+0x2D1B8]         ; L"PRO"（0x2D1B8 = 0x2D180+0x38，函数内数据槽）
call 0x20E30                    ; app->edition_str = L"PRO"
mov  dword [rbx+0x168], 0x3D4   ; Professional
lea  rax, [rip+0x2D1B8]         ; 返回值仍是版本串指针
add  rsp, 0x20
pop  rbx
ret
```

对应的 64 字节：

```
53 48 83 EC 20 48 89 CB E8 F3 7A FF FF 48 8D 48 10 48 8D 15 20 00 00 00
E8 93 3C FF FF C7 83 68 01 00 00 D4 03 00 00 48 8D 05 0A 00 00 00
48 83 C4 20 5B C3 00 00 00 00 50 00 52 00 4F 00 00 00
```

设计要点：

- 复用程序自身的 `std::wstring::assign`（`0x20E30`），不手工拼 `std::wstring` 内存布局；
- `sub rsp,0x20` 必须保留，否则会踩坏调用者栈帧；
- 只用 RIP 相对寻址，天然兼容 ASLR；
- `0x2D180` 的全部调用点（`0x2D47F` / `0x3F013` / `0x4ABBA` / `0x7DC09` / `0x96C17`）都先 `call 0x2CE10` 取 config 单例放进 `rcx`，写 `this+0x168` 不会误伤别的对象；
- 返回值保持为版本串指针，兼容调用方可能的读取；
- 修改后数字签名失效，但功能不受影响。

### 运行时验证（Frida，实机 8.02 / FileVersion 8.2.0.1）

原始文件（只读探针，hook `0x2D180` 返回时读取）：

```
mapper 的 this == config getter(0x2CE10) 的返回值
edition_raw     = 0x98
edition_decoded = 100           # -> Standard
app+0x10        = "STD"
窗口标题        = "… - Bandizip (Standard)"
```

打补丁后（启动已补丁的 `Bandizip.exe` 再附加读取）：

```
edition_raw     = 0x3d4
edition_decoded = 1000          # -> Professional
app+0x10        = "PRO"
license+0x60    = "ok"
窗口标题        = "chipgenius-main.zip - Bandizip (Professional)"
```

---

## 文件清单

```
BandizipPatcher.exe       图形化一键补丁器（Release 附件）
apply_patch.py            Python 版补丁脚本（--check / --restore）
src/BandizipPatcher.cs    补丁器源码（C# 5）
src/app.manifest          管理员权限清单
tools/build_patch.py      补丁字节生成/自校验（多版本 profile，capstone 反汇编复核）
tools/verify.py           Frida 附加运行中的 Bandizip 8.02（8.2.0.1），读取 edition 实际值
tools/pe_util.py          PE 节表 / RVA 换算 / 引用扫描小工具
ui.png                    补丁器界面（v3.0.1，8.02 官方原版状态）
bandizip-standard.png     打补丁前的 Bandizip 8.02 (Standard)
bandizip-professional.png 打补丁后的 Bandizip 8.02 (Professional)
```

自行编译（无需 Visual Studio，用系统自带 csc）：

```
csc /nologo /target:winexe /platform:x64 /codepage:65001 ^
    /win32manifest:src\app.manifest /optimize+ /out:BandizipPatcher.exe ^
    src\BandizipPatcher.cs
```

---

## 常见问题

**Q：提示「未识别的版本」，不能打补丁？**
只支持 `8.02 (build 95125, FileVersion 8.2.0.1)`。产品版本可看卸载项 `DisplayVersion` 或帮助 → 关于，其它版本请勿使用。

**Q：还支持 8.0 / 7.47 吗？**
当前版本只支持 8.02（FileVersion 8.2.0.1）。8.0.0.1 请用 v2.0.0，7.47.0.1 请用 v1.0.0 —— 各版本 RVA 不同，拿旧补丁器往新版本写会直接损坏文件。

**Q：更新/重装后又变回 Standard 了？**
升级会覆盖 `Bandizip.exe`，重新运行补丁器即可。补丁器默认会把 `HKCU\Software\Bandizip` 下的 `update`、`updateChk`、`updateBeta` 置 `0` 关闭自动更新。

**Q：能还原吗？**
可以。补丁器在首次打补丁时生成 `Bandizip.exe.bak`，点「还原官方原版」或 `apply_patch.py --restore` 即可，还原后哈希回到官方值 `3E956E4D…956C2`。

**Q：目录里以前留下的 8.0 / 7.47 备份会被覆盖吗？**
不会。检测到 `.bak` 不是 8.2 官方哈希时，会先把它改名成 `Bandizip.exe.bak.<hash8>.bak` 归档，再写新备份。

**Q：杀软报毒？**
补丁修改了已签名的商业程序，签名失效 + 代码段字节变化是典型触发点。添加到信任即可，源码完全公开可审计。

**Q：会影响 `bz.exe`、Bandiview、Uninstall.exe 吗？**
不会，只修改 `Bandizip.exe`。

---

## 校验和

| 版本 | SHA256 |
|---|---|
| 官方原版 8.02 (FileVersion 8.2.0.1) | `3E956E4D13637B9117AE6A06847A7A8285537B7CB3F27A2FD379DEB9186956C2` |
| 补丁版 8.02 (FileVersion 8.2.0.1) | `963252567684D04FF275DA66FD0463308899A62BB00A7F0735AE4E62720B89B9` |
| 官方原版 8.0.0.1（FileVersion，v2.x 历史） | `0DB028801BE25ED547B80224A9C06D76165DB67F58D3DAB6D1B1AAFFE6CCDA3F` |
| 补丁版 8.0.0.1（FileVersion，v2.x 历史） | `E7180EFB32EDCD2C93776D61B33B90D55127CA92A5AE638D25A4E9A6163D9BC4` |
| 官方原版 7.47.0.1（v1.x 历史） | `2D733A26500A8CFF7DB04291C396B3D48E9D7275753E2A06BF3564C9F9591DC8` |

---

## 免责声明

本项目仅供**逆向工程与软件安全学习**使用，不得用于任何商业用途或二次分发破解版本。
Bandizip 是 Bandisoft International Inc. 的商业软件，请在试用后购买正版授权：<https://www.bandisoft.com/bandizip/>。
使用者应自行承担因使用本项目产生的一切后果，作者不对任何直接或间接损失负责。
