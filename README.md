# Bandizip 离线注册补丁器

面向 **Bandizip 8.0.0.1 (build 94496, x64, 2025-12-10)** 的离线版授权补丁：一键把 Standard 版切换为 **Professional**，无需联网、不需要序列号，随时可还原官方原版。

> v2.0 起只支持 8.0 系列。7.47 的补丁点（`0x1316C0`）在 8.0 中已不存在，旧版请用旧版本仓库。

![Bandizip 补丁器界面](ui.png)

打补丁后，Bandizip 标题栏与状态显示 **Professional**：

![Bandizip Professional](bandizip-professional.png)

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
2. 程序自动定位安装目录 —— 依次检查注册表 `HKLM\SOFTWARE\Bandizip\ProgramFolder`、`App Paths`、运行中的进程、`%ProgramFiles%\Bandizip`；找不到时点「浏览…」手动选，或把安装文件夹**拖进窗口**；
3. 状态框会显示 `版本 8.0.0.1  状态：官方原版，可以打补丁`；
4. 点 **一键打补丁** → 确认，程序会：结束运行中的 Bandizip → 备份 `Bandizip.exe.bak` → 写入 64 字节补丁 → 校验 SHA256 → 关闭自动更新 → 自动启动 Bandizip。

需要还原时点 **还原官方原版**，用 `.bak` 覆盖回去并校验哈希。

界面状态实时识别三种情况，避免误操作：

| 状态 | 含义 | 可用操作 |
|---|---|---|
| 官方原版 | 哈希或函数特征匹配 8.0.0.1 | 打补丁 |
| 已破解（Professional） | 哈希等于补丁版 | 还原 |
| 未识别的版本 / 文件 | 其它版本或已被篡改 | 全部禁用，不会写入任何字节 |

> 首次给 8.0 打补丁时，如果目录里还留着旧版本（如 7.47）的 `Bandizip.exe.bak`，工具会自动把它改名归档为
> `Bandizip.exe.bak.<旧哈希前8位>.bak`，不会覆盖或丢失。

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

## 工作原理

8.0 把授权状态拆成了三个全局单例（RVA 均为文件内偏移，基址 `0x140000000`）：

| RVA | 作用 |
|---|---|
| `0x2CC50` | **edition 计算函数**（config 单例成员函数，本补丁的修改点，函数体 `0x22D` 字节） |
| `0x2C8E0` | config 单例 getter（`base+0x53F4E0`） |
| `0x24C10` | app 单例 getter（`base+0x53EE30`） |
| `0x5E5A0` | license 对象 getter（`base+0x53F720`） |
| `0x20DC0` | `std::wstring::assign(const wchar_t*)` |
| `0x2C840` | edition 数值 → 显示名（Standard / Professional / Enterprise） |
| `0x2AF50` | edition 解码小工具（各处比较前调用） |
| `0x5EDC0` | `License::Refresh`：解析 `HKCU\Software\Bandizip\l` 的授权数据 |

关键字段：

| 对象 | 偏移 | 含义 |
|---|---|---|
| config 单例 | `+0x168` | edition 混淆值 |
| app 单例 | `+0x10` | `std::wstring` 版本串（`STD` / `PRO` / `ENT`） |
| license 对象 | `+0x28` | 授权里的版本串（`PRO` / `ENT` / `PRV`） |
| license 对象 | `+0x50` / `+0x58` / `+0x60` | 授权码 / 时间戳 / 状态（`ok` 表示有效） |

`0x2CC50` 做的事：读 license 的 `+0x60` 判断是否 `"ok"`，把 `+0x28` 的版本串拷进 `app+0x10`，再与 `L"PRO"` / `L"ENT"` 比较，最后把混淆后的 edition 写进 `config+0x168`：

```
out = ((v >> 1) & 0x55555555) | ((v & 0xd5555555) << 1)

STD -> v=0x98   -> out=100   -> Standard
PRO -> v=0x3D4  -> out=1000  -> Professional
ENT -> v=0x1B20 -> out=10000 -> Enterprise
```

未注册时 `HKLM\SOFTWARE\Bandizip\Edition=STD`，`config+0x168` 保持 `0x98` ⇒ 标题/状态显示 Standard。

### 补丁内容

把 `0x2CC50` 函数开头 64 字节替换为自写逻辑（代码 56 字节 + 数据槽 `L"PRO"`，全部落在原函数 `0x22D` 字节范围内，**不新增节、不改 PE 头、文件大小不变**）：

```asm
push rbx
sub  rsp, 0x20                  ; x64 shadow space
mov  rbx, rcx                   ; this = config 单例
call 0x24C10                    ; app = getApp()
lea  rcx, [rax+0x10]
lea  rdx, [rip+0x2CC88]         ; L"PRO"（0x2CC88 = 函数内数据槽）
call 0x20DC0                    ; app->edition_str = L"PRO"
mov  dword [rbx+0x168], 0x3D4   ; Professional
lea  rax, [rip+0x2CC88]         ; 返回值仍是版本串指针
add  rsp, 0x20
pop  rbx
ret
```

对应的 64 字节：

```
53 48 83 EC 20 48 89 CB E8 B3 7F FF FF 48 8D 48 10 48 8D 15 20 00 00 00
E8 53 41 FF FF C7 83 68 01 00 00 D4 03 00 00 48 8D 05 0A 00 00 00
48 83 C4 20 5B C3 00 00 00 00 50 00 52 00 4F 00 00 00
```

设计要点：

- 复用程序自身的 `std::wstring::assign`（`0x20DC0`），不手工拼 `std::wstring` 内存布局；
- `sub rsp,0x20` 必须保留，否则会踩坏调用者栈帧；
- 只用 RIP 相对寻址，天然兼容 ASLR；
- `0x2CC50` 的全部调用点（`0x2CF4F` / `0x3DE81` / `0x4A30A` / `0x7D4D9` / `0x96557`）都把 config 单例放在 `rcx`，写 `this+0x168` 不会误伤别的对象；
- 返回值保持为版本串指针，兼容调用方可能的读取；
- 修改后数字签名失效，但功能不受影响。

### 运行时验证（Frida 读内存，实机 8.0.0.1）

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
tools/build_patch80.py    补丁字节生成/自校验脚本（capstone 反汇编复核）
tools/verify80.py         Frida 运行时读取 edition 实际值
ui.png                    界面截图
bandizip-professional.png 打补丁后的 Bandizip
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
只支持 `8.0.0.1 (build 94496)`。先确认 Bandizip 版本（帮助 → 关于），其它版本请勿使用。

**Q：还支持 7.47 吗？**
不支持。8.0 的授权结构（config / app / license 三个单例）与 7.47 完全不同，补丁点从 `0x1316C0` 换到 `0x2CC50`，旧补丁器写入会直接损坏 8.0。

**Q：更新/重装后又变回 Standard 了？**
升级会覆盖 `Bandizip.exe`，重新运行补丁器即可。补丁器默认会把 `HKCU\Software\Bandizip\update`、`updateChk` 置 `0` 关闭自动更新。

**Q：能还原吗？**
可以。补丁器在首次打补丁时生成 `Bandizip.exe.bak`，点「还原官方原版」或 `apply_patch.py --restore` 即可，还原后哈希回到官方值 `0DB02880…CCDA3F`。

**Q：杀软报毒？**
补丁修改了已签名的商业程序，签名失效 + 代码段字节变化是典型触发点。添加到信任即可，源码完全公开可审计。

**Q：会影响 `bz.exe`、Bandiview、Uninstall.exe 吗？**
不会，只修改 `Bandizip.exe`。

---

## 校验和

| 版本 | SHA256 |
|---|---|
| 官方原版 8.0.0.1 | `0DB028801BE25ED547B80224A9C06D76165DB67F58D3DAB6D1B1AAFFE6CCDA3F` |
| 补丁版 8.0.0.1 | `E7180EFB32EDCD2C93776D61B33B90D55127CA92A5AE638D25A4E9A6163D9BC4` |
| 官方原版 7.47.0.1（v1.x 历史） | `2D733A26500A8CFF7DB04291C396B3D48E9D7275753E2A06BF3564C9F9591DC8` |

---

## 免责声明

本项目仅供**逆向工程与软件安全学习**使用，不得用于任何商业用途或二次分发破解版本。
Bandizip 是 Bandisoft International Inc. 的商业软件，请在试用后购买正版授权：<https://www.bandisoft.com/bandizip/>。
使用者应自行承担因使用本项目产生的一切后果，作者不对任何直接或间接损失负责。
