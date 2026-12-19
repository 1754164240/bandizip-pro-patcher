# -*- coding: utf-8 -*-
"""Bandizip 8.x 补丁字节生成与自校验。

用法: python tools/build_patch.py [Bandizip.exe 路径] [版本]
  版本缺省取 8.2.0.1（对应 Bandizip 8.02，build 95125）；也接受别名 8.02。8.0.0.1 为 8.00 世代的 PE FileVersion 口径。

原理：config 单例在 +0x168 保存 edition 混淆值
      0x98->100 Standard / 0x3D4->1000 Professional / 0x1B20->10000 Enterprise
      解码 out = ((v>>1)&0x55555555) | ((v&0xd5555555)<<1)
补丁替换 mapper 函数开头：写 app+0x10 = L"PRO"，写 config+0x168 = 0x3D4，返回 L"PRO"。
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pe_util import PE

DEFAULT_SRC = r'D:\Program Files\Bandizip\Bandizip.exe'

# 每个受支持版本：mapper / getApp / wstring::assign 的 RVA，以及 patch 数据槽偏移
PROFILES = {
    '8.2.0.1': dict(func=0x2D180, getapp=0x24C80, assign=0x20E30, data_off=0x38,
                    func_len=0x22D, orig_sha='3e956e4d13637b9117ae6a06847a7a8285537b7cb3f27a2fd379deb9186956c2'),
    '8.0.0.1': dict(func=0x2CC50, getapp=0x24C10, assign=0x20DC0, data_off=0x38,
                    func_len=0x22D, orig_sha='0db028801be25ed547b80224a9c06d76165db67f58d3dab6d1b1aaffe6ccda3f'),
}


def build_blob(func, getapp, assign, data_off=0x38):
    c = bytearray()
    c += b'\x53'                                    # push rbx
    c += b'\x48\x83\xec\x20'                        # sub rsp,0x20
    c += b'\x48\x89\xcb'                            # mov rbx,rcx
    p1 = len(c)
    c += b'\xe8\0\0\0\0'                            # call getApp
    c += b'\x48\x8d\x48\x10'                        # lea rcx,[rax+0x10]
    l1 = len(c)
    c += b'\x48\x8d\x15\0\0\0\0'                    # lea rdx,[rip+PRO]
    p2 = len(c)
    c += b'\xe8\0\0\0\0'                            # call assign
    c += bytes.fromhex('c78368010000d4030000')      # mov dword [rbx+0x168],0x3D4
    l2 = len(c)
    c += b'\x48\x8d\x05\0\0\0\0'                    # lea rax,[rip+PRO]
    c += b'\x48\x83\xc4\x20'                        # add rsp,0x20
    c += b'\x5b'                                    # pop rbx
    c += b'\xc3'                                    # ret

    def rel(field, inst_off, inst_len, target):
        struct.pack_into('<i', c, field, target - (func + inst_off + inst_len))

    rel(p1 + 1, p1, 5, getapp)
    rel(l1 + 3, l1, 7, func + data_off)
    rel(p2 + 1, p2, 5, assign)
    rel(l2 + 3, l2, 7, func + data_off)
    assert len(c) <= data_off, len(c)
    c += b'\0' * (data_off - len(c))
    c += 'PRO'.encode('utf-16le') + b'\0\0'
    return bytes(c)


def sha(b):
    return hashlib.sha256(b).hexdigest()


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    p = PE(src)
    # 版本号由调用方指定；缺省对应当前安装的 8.02（PE FileVersion 8.2.0.1）
    ver = sys.argv[2] if len(sys.argv) > 2 else '8.2.0.1'
    if ver == '8.02':
        ver = '8.2.0.1'  # 官方产品版本号 -> PE FileVersion profile
    prof = PROFILES[ver]
    blob = build_blob(prof['func'], prof['getapp'], prof['assign'], prof['data_off'])
    data = bytearray(open(src, 'rb').read())
    off = p.off(prof['func'])
    print('version  :', ver)
    print('source   :', src)
    print('sha256   :', sha(bytes(data)))
    print('func off : 0x%X' % off)
    print('func head:', data[off:off + 24].hex(' '))
    print('blob len :', len(blob))
    print('blob     :', blob.hex(' '))
    out = bytearray(data)
    out[off:off + len(blob)] = blob
    print('patched  :', sha(bytes(out)))

    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    print('--- disassembly ---')
    for ins in md.disasm(blob[:prof['data_off']], p.image_base + prof['func']):
        print('%08X  %-20s %s %s' % (ins.address - p.image_base, ins.bytes.hex(), ins.mnemonic, ins.op_str))
    print('--- data @ +0x%X ---' % prof['data_off'], repr(blob[prof['data_off']:prof['data_off'] + 8].decode('utf-16le')))
