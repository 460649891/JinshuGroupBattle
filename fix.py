import re, os

def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()

    lines = text.split('\n')
    out = []
    buf = []
    buf_len = 0
    
    for line in lines:
        l = line.strip()
        if not l:
            if buf:
                out.append(''.join(buf))
                buf = []
                buf_len = 0
            out.append('')
            continue
            
        if l.startswith('## '):
            if buf:
                out.append(''.join(buf))
                buf = []
                buf_len = 0
            out.append(l)
            continue
            
        # Add to buffer
        buf.append(l)
        buf_len += len(l)
        
        # If the buffered paragraph is long enough, emit it
        if buf_len >= 55 and buf_len <= 140:
            out.append(''.join(buf))
            buf = []
            buf_len = 0
        elif buf_len > 140:
            out.append(''.join(buf[:-1]))
            buf = [buf[-1]]
            buf_len = len(buf[-1])

    if buf:
        out.append(''.join(buf))
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))

paths = [
    r'C:\Users\tempadmin\.gemini\antigravity\brain\5a14919b-7741-4adb-9157-eb3bf8bd2f89\scratch\v2_chapters\ch353.md',
    r'C:\Users\tempadmin\.gemini\antigravity\brain\5a14919b-7741-4adb-9157-eb3bf8bd2f89\scratch\v2_chapters\ch354.md',
    r'C:\Users\tempadmin\.gemini\antigravity\brain\5a14919b-7741-4adb-9157-eb3bf8bd2f89\scratch\v2_chapters\ch355.md'
]
for p in paths:
    fix_file(p)
