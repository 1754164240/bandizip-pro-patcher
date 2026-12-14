# -*- coding: utf-8 -*-
"""Bandizip PE 静态分析辅助：节表、RVA/offset 转换、宽字符串定位、RIP 相对引用扫描。"""
import struct
import pefile


class PE:
    def __init__(self, path):
        self.path = path
        self.data = open(path, 'rb').read()
        self.pe = pefile.PE(path, fast_load=True)
        self.image_base = self.pe.OPTIONAL_HEADER.ImageBase
        self.sections = []
        for s in self.pe.sections:
            self.sections.append(dict(
                name=s.Name.rstrip(b'\0').decode('latin1'),
                va=s.VirtualAddress,
                vsize=s.Misc_VirtualSize,
                raw=s.PointerToRawData,
                rsize=s.SizeOfRawData,
            ))

    def off(self, rva):
        for s in self.sections:
            size = max(s['vsize'], s['rsize'])
            if s['va'] <= rva < s['va'] + size:
                return s['raw'] + (rva - s['va'])
        raise ValueError('rva 0x%X not mapped' % rva)

    def rva(self, off):
        for s in self.sections:
            if s['raw'] <= off < s['raw'] + s['rsize']:
                return s['va'] + (off - s['raw'])
        raise ValueError('offset 0x%X not mapped' % off)

    def section_of_rva(self, rva):
        for s in self.sections:
            size = max(s['vsize'], s['rsize'])
            if s['va'] <= rva < s['va'] + size:
                return s
        return None

    def text_ranges(self):
        out = []
        for s in self.sections:
            if s['name'] in ('.text', 'CODE'):
                out.append((s['va'], s['va'] + s['rsize'], s['raw']))
        return out

    def find_w(self, s):
        """查找 UTF-16LE 字符串（不要求终止符），返回 RVA 列表。"""
        pat = s.encode('utf-16le')
        res, i = [], 0
        while True:
            i = self.data.find(pat, i)
            if i < 0:
                return res
            try:
                res.append(self.rva(i))
            except ValueError:
                pass
            i += 1

    def find_b(self, pat):
        res, i = [], 0
        while True:
            i = self.data.find(pat, i)
            if i < 0:
                return res
            try:
                res.append(self.rva(i))
            except ValueError:
                pass
            i += 1

    def read(self, rva, n):
        o = self.off(rva)
        return self.data[o:o + n]

    def xrefs(self, targets, window=None):
        """扫描 .text 中的 RIP 相对 lea/mov 引用，返回 (rva, target, opcode 长度)。"""
        targets = set(targets)
        hits = []
        for start, end, raw in self.text_ranges():
            i = 0
            blob = self.data[raw:raw + (end - start)]
            n = len(blob)
            while i < n - 8:
                b0 = blob[i]
                if b0 in (0x48, 0x4C):
                    b1 = blob[i + 1]
                    # REX.W + 8D /r  lea
                    if b1 == 0x8D:
                        modrm = blob[i + 2]
                        if modrm & 0xC7 == 0x05:  # rip-relative
                            disp = struct.unpack_from('<i', blob, i + 3)[0]
                            tgt = start + i + 7 + disp
                            if tgt in targets:
                                hits.append((start + i, tgt, 7))
                            i += 7
                            continue
                    # REX.W + 8B/89 mov r64,[rip+disp]
                    if b1 in (0x8B, 0x89, 0x8D):
                        modrm = blob[i + 2]
                        if modrm & 0xC7 == 0x05:
                            disp = struct.unpack_from('<i', blob, i + 3)[0]
                            tgt = start + i + 7 + disp
                            if tgt in targets:
                                hits.append((start + i, tgt, 7))
                            i += 7
                            continue
                i += 1
        return hits
