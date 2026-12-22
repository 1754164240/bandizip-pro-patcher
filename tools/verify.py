# -*- coding: utf-8 -*-
"""附加到运行中的 Bandizip 8.03（FileVersion 8.3.0.1），读取 edition 实测值（只读，不修改进程）。

用法: python tools/verify.py <pid>
"""
import sys
import time
import frida

pid = int(sys.argv[1])
src = r'''
const B = Module.findBaseAddress('Bandizip.exe');
const getApp = new NativeFunction(B.add(0x243D0), 'pointer', []);
const getCfg = new NativeFunction(B.add(0x2B820), 'pointer', []);
const getLic = new NativeFunction(B.add(0x5FDB0), 'pointer', []);
function readStdWStr(a) {
  const cap = a.add(0x18).readU64(), size = a.add(0x10).readU64();
  if (size > 4096) return '<bad>';
  let buf = a; if (cap > 7n) buf = a.readPointer();
  return buf.readUtf16String(Number(size));
}
function readRefStr(p) {
  if (p.isNull()) return '<null>';
  const n = p.sub(0x10).readU32();
  return n < 4096 ? p.readUtf16String(n) : '<len ' + n + '>';
}
const cfg = getCfg(), app = getApp(), lic = getLic();
const ed = cfg.add(0x168).readU32();
const dec = (((ed >>> 1) & 0x55555555) | (((ed & 0xd5555555) << 1) >>> 0)) >>> 0;
send({
  base: B.toString(),
  edition_raw: '0x' + ed.toString(16),
  edition_decoded: dec,
  app_0x10: readStdWStr(app.add(0x10)),
  lic_0x28: readRefStr(lic.add(0x28).readPointer()),
  lic_0x60: readRefStr(lic.add(0x60).readPointer()),
});
'''
session = frida.attach(pid)
script = session.create_script(src)
script.on('message', lambda msg, data: print(msg['payload'] if msg['type'] == 'send' else msg))
script.load()
time.sleep(1.5)
session.detach()
