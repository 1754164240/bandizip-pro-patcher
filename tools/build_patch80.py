# -*- coding: utf-8 -*-
"""为 Bandizip 8.0.0.1 (build 94496) 生成并校验补丁字节。

补丁点: edition 判定函数 0x2CC50（config 单例的 Edition 计算）
  this = config 单例 (base+0x53F4E0)
  [this+0x168] = edition 混淆值：0x98=Standard(100) / 0x3D4=Professional(1000) / 0x1B20=Enterprise(10000)
  解码: out = ((v>>1)&0x55555555) | ((v&0xd5555555)<<1)
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pe_util import PE

SRC = sys.argv[1] if len(sys.argv) > 1 else r'D:\Program Files\Bandizip\Bandizip.exe'
FUNC = 0x2CC50        # edition mapper
GETAPP = 0x24C10      # app 单例 getter (base+0x53EE30)
ASSIGN = 0x20DC0      # std::wstring::assign(const wchar_t*)
DATA_OFF = 0x38       # 数据槽（函数内部，0x22D 字节空间内）


def build_blob():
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
        struct.pack_into('<i', c, field, target - (FUNC + inst_off + inst_len))

    rel(p1 + 1, p1, 5, GETAPP)
    rel(l1 + 3, l1, 7, FUNC + DATA_OFF)
    rel(p2 + 1, p2, 5, ASSIGN)
    rel(l2 + 3, l2, 7, FUNC + DATA_OFF)

    assert len(c) <= DATA_OFF, len(c)
    c += b'\0' * (DATA_OFF - len(c))
    c += 'PRO'.encode('utf-16le') + b'\0\0'         # L"PRO"
    return bytes(c)


def sha(b):
    return hashlib.sha256(b).hexdigest()


if __name__ == '__main__':
    p = PE(SRC)
    data = bytearray(open(SRC, 'rb').read())
    print('source   :', SRC)
    print('sha256   :', sha(bytes(data)))
    off = p.off(FUNC)
    print('func off : 0x%X' % off)
    print('func head:', data[off:off + 24].hex(' '))

    blob = build_blob()
    print('blob len :', len(blob))
    print('blob     :', blob.hex(' '))
    out = bytearray(data)
    out[off:off + len(blob)] = blob
    open('tools/_patched_preview.exe', 'wb').write(bytes(out))
    print('patched  :', sha(bytes(out)))

    # 用 capstone 复核
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    base = p.image_base + FUNC
    print('--- disassembly ---')
    for ins in md.disasm(blob[:0x38], base):
        print('%08X  %-20s %s %s' % (ins.address - p.image_base, ins.bytes.hex(), ins.mnemonic, ins.op_str))
    print('--- data ---')
    print(repr(blob[DATA_OFF:DATA_OFF + 8].decode('utf-16le')))
