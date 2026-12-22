# -*- coding: utf-8 -*-
"""Bandizip 8.03 (build 95583, PE FileVersion 8.3.0.1) 离线注册补丁 —— 可重复使用脚本

用法：
    python apply_patch.py            打补丁
    python apply_patch.py --restore  还原官方原版（从 Bandizip.exe.bak）
    python apply_patch.py --check    只检测当前状态

原理（静态逆向 + Frida 运行时验证，详见 README）：
  config 单例（getter RVA 0x2B820，base+0x5424F0）在 +0x168 保存 edition 混淆值：
      0x98  -> 解码 100   -> Standard
      0x3D4 -> 解码 1000  -> Professional
      0x1B20-> 解码 10000 -> Enterprise
  解码公式：out = ((v>>1) & 0x55555555) | ((v & 0xd5555555) << 1)

  这个值由 RVA 0x2BB40 的函数计算：它读 license 对象（getter RVA 0x5FDB0，
  base+0x542730）的 +0x60（状态，"ok" 表示授权有效）和 +0x28（版本串 PRO/ENT），
  把版本串拷进 app 对象（getter RVA 0x243D0）的 +0x10（std::wstring），
  再与 L"PRO"/L"ENT" 比较后写入 config+0x168。

  本补丁把 0x2BB40 开头 72 字节替换为：
      app = getApp(); assign(app+0x10, L"PRO", 3)
      config+0x168 = 0x3D4
      return L"PRO"
  （8.03 的 std::wstring::assign 是 3 参 this/src/count，长度由调用点传入。）
  补丁体（含 L"PRO" 数据）全部落在该函数原有 0x138 字节范围内，
  不新增节、不改 PE 头、文件大小不变。
"""
import hashlib
import os
import shutil
import struct
import sys

try:
    import winreg
except ImportError:  # 非 Windows 环境仅做离线计算
    winreg = None

# ------------------------------------------------------------------ 常量
ORIG_SHA = '13face43d3a596d7650ae8a5bea8f6bdfc9090f24c2acc872b233b39891eed0b'
PATCH_SHA = '7dd441006fa5de85e1e7c7c901b829950ec452c9f77fc8c9a744c51629ef1508'

FUNC = 0x2BB40          # edition mapper（config 单例成员函数，函数体 0x138 字节）
GETAPP = 0x243D0        # app 单例 getter
ASSIGN = 0x205E0        # std::wstring::assign(this, const wchar_t*, size_t)

# 原函数头部（用于识别未打补丁的 8.03 / FileVersion 8.3.0.1）
SIGNATURE = bytes.fromhex('48 89 5c 24 08 48 89 74 24 10 57 48 83 ec 20 48 8b f9')

# 72 字节补丁体：
#   push rbx / sub rsp,0x20 / mov rbx,rcx
#   call getApp / lea rcx,[rax+0x10] / lea rdx,[PRO] / mov r8d,3 / call assign
#   mov dword [rbx+0x168],0x3D4 / lea rax,[PRO] / add rsp,0x20 / pop rbx / ret
#   数据槽 0x40: L"PRO"
PATCH = bytes.fromhex(
    '53 48 83 ec 20 48 89 cb e8 83 88 ff ff 48 8d 48 10 48 8d 15 28 00 00 00'
    ' 41 b8 03 00 00 00 e8 7d 4a ff ff c7 83 68 01 00 00 d4 03 00 00 48 8d 05 0c 00 00 00'
    ' 48 83 c4 20 5b c3 00 00 00 00 00 00 50 00 52 00 4f 00 00 00'
)

UPDATE_VALUES = [('update', 0), ('updateChk', 0), ('updateBeta', 0)]


# ------------------------------------------------------------------ PE 工具
def rva_to_offset(data, rva):
    e = struct.unpack_from('<I', data, 0x3C)[0]
    nsec = struct.unpack_from('<H', data, e + 6)[0]
    opt_size = struct.unpack_from('<H', data, e + 20)[0]
    st = e + 24 + opt_size
    for i in range(nsec):
        o = st + i * 40
        vsize, va, rsize, raw = struct.unpack_from('<IIII', data, o + 8)
        size = max(vsize, rsize)
        if va <= rva < va + size:
            return raw + (rva - va)
    raise ValueError('RVA 0x%X 不在任何 PE 节内' % rva)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(path):
    with open(path, 'rb') as f:
        return sha(f.read())


# ------------------------------------------------------------------ 安装目录
def find_install_dir():
    cand = []
    if winreg:
        for hive, view, sub, name in (
            (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY, r'SOFTWARE\Bandizip', 'ProgramFolder'),
            (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY, r'SOFTWARE\Bandizip', 'ProgramFolder'),
            (winreg.HKEY_CURRENT_USER, 0, r'Software\Bandizip', 'ProgramFolder'),
        ):
            try:
                with winreg.OpenKey(hive, sub, 0, winreg.KEY_READ | view) as k:
                    cand.append(winreg.QueryValueEx(k, name)[0])
            except OSError:
                pass
    for base in (os.environ.get('ProgramFiles'), os.environ.get('ProgramFiles(x86)'),
                 os.environ.get('LOCALAPPDATA', '') + r'\Programs'):
        if base:
            cand.append(os.path.join(base, 'Bandizip'))
    cand += [r'D:\Program Files\Bandizip', r'C:\Program Files\Bandizip']
    for d in cand:
        if d and os.path.isfile(os.path.join(d, 'Bandizip.exe')):
            return d
    return os.path.dirname(os.path.abspath(sys.argv[0]))


# ------------------------------------------------------------------ 状态
def detect(path):
    if not os.path.isfile(path):
        return 'missing', ''
    h = file_sha(path)
    if h == PATCH_SHA:
        return 'patched', h
    if h == ORIG_SHA:
        return 'original', h
    # 哈希不同但函数特征一致 → 仍视为官方 8.03（FileVersion 8.3.0.1，例如被其它工具改写 PE 字段）
    try:
        data = open(path, 'rb').read()
        off = rva_to_offset(data, FUNC)
        if data[off:off + len(SIGNATURE)] == SIGNATURE:
            return 'original-signature', h
        if data[off:off + 4] == PATCH[:4] and data[off + 13:off + 20] == PATCH[13:20]:
            return 'patched-signature', h
    except Exception:
        pass
    return 'unknown', h


def disable_update():
    if not winreg:
        return 'skip'
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Bandizip') as k:
            for name, val in UPDATE_VALUES:
                winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, val)
        return 'ok'
    except OSError as e:
        return 'fail: %s' % e


# ------------------------------------------------------------------ 动作
def apply(dir_path):
    exe = os.path.join(dir_path, 'Bandizip.exe')
    bak = exe + '.bak'
    state, h = detect(exe)
    print('目标   : %s' % exe)
    print('状态   : %s  sha256=%s' % (state, h))
    if state == 'missing':
        raise SystemExit('该目录下没有 Bandizip.exe')
    if state in ('patched', 'patched-signature'):
        print('已经是 Professional 补丁版，无需重复打补丁。')
        return 0
    if state == 'unknown':
        raise SystemExit('未识别的版本（本补丁只支持 Bandizip 8.03 build 95583，FileVersion 8.3.0.1）')

    # 备份：已有 .bak 且不是本版本原版时，先归档，避免覆盖别的版本备份
    if os.path.isfile(bak):
        bak_sha = file_sha(bak)
        if bak_sha != ORIG_SHA:
            old = '%s.%s.bak' % (bak, bak_sha[:8])
            shutil.move(bak, old)
            print('已归档旧备份: %s' % old)
    if not os.path.isfile(bak):
        shutil.copy2(exe, bak)
        print('已创建备份: %s' % bak)

    data = bytearray(open(exe, 'rb').read())
    off = rva_to_offset(data, FUNC)
    if data[off:off + len(SIGNATURE)] != SIGNATURE:
        raise SystemExit('目标函数特征不匹配，已中止（未写入任何字节）')
    data[off:off + len(PATCH)] = PATCH
    with open(exe, 'wb') as f:
        f.write(data)

    new = file_sha(exe)
    print('已写入 %d 字节补丁' % len(PATCH))
    print('新 sha256: %s' % new)
    if new != PATCH_SHA:
        raise SystemExit('写入后校验失败！请用备份还原：%s' % bak)
    print('关闭自动更新:', disable_update())
    print('完成。启动 Bandizip 后标题应显示 Bandizip (Professional)。')
    return 0


def restore(dir_path):
    exe = os.path.join(dir_path, 'Bandizip.exe')
    bak = exe + '.bak'
    if not os.path.isfile(exe):
        raise SystemExit('找不到 %s' % exe)
    if not os.path.isfile(bak):
        raise SystemExit('没有备份文件 %s' % bak)
    shutil.copy2(bak, exe)
    h = file_sha(exe)
    print('已用备份覆盖，sha256=%s' % h)
    if h != ORIG_SHA:
        print('注意：备份哈希与官方 8.03（8.3.0.1）不一致（备份可能不是原始文件）')
    else:
        print('已还原为官方原版。')
    return 0


def main():
    args = [a.lower() for a in sys.argv[1:]]
    target = None
    for a in sys.argv[1:]:
        if os.path.isdir(a):
            target = a
        elif os.path.isfile(a):
            target = os.path.dirname(a)
    if target is None:
        target = find_install_dir()

    if '--check' in args:
        exe = os.path.join(target, 'Bandizip.exe')
        st, h = detect(exe)
        print('%s  %s  %s' % (st, h, exe))
        return 0
    if '--restore' in args:
        return restore(target)
    return apply(target)


if __name__ == '__main__':
    sys.exit(main())
