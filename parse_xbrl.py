"""Extract quarterly facts (with segment/region dimensions) from Avantor 10-Q/10-K inline XBRL."""
import re, sys, json, glob, html
from collections import defaultdict
def parse(path):
    t = open(path, encoding='utf-8', errors='ignore').read()
    ctx = {}
    for m in re.finditer(r'<xbrli:context id="([^"]+)">(.*?)</xbrli:context>', t, re.S):
        cid, body = m.group(1), m.group(2)
        s = re.search(r'<xbrli:startDate>([^<]+)', body); e = re.search(r'<xbrli:endDate>([^<]+)', body); inst = re.search(r'<xbrli:instant>([^<]+)', body)
        dims = tuple(sorted((a.split(':')[-1], v.split(':')[-1]) for a, v in re.findall(r'<xbrldi:explicitMember dimension="([^"]+)">([^<]+)<', body)))
        ctx[cid] = (s.group(1) if s else None, e.group(1) if e else (inst.group(1) if inst else None), dims)
    facts = []
    for m in re.finditer(r'<ix:nonFraction([^>]*)>(.*?)</ix:nonFraction>', t, re.S):
        a = m.group(1); name = re.search(r'name="([^"]+)"', a).group(1); cref = re.search(r'contextRef="([^"]+)"', a).group(1)
        sc = re.search(r'scale="(-?\d+)"', a); sign = '-' if re.search(r'sign="-"', a) else ''
        raw = re.sub(r'<[^>]+>', '', m.group(2)).replace(',', '').strip()
        if raw in ('', '-', '—'): raw = '0'
        try: v = float(sign + raw) * (10 ** int(sc.group(1)) if sc else 1)
        except ValueError: continue
        s, e, dims = ctx.get(cref, (None, None, ()))
        facts.append((name.split(':')[-1], s, e, dims, v))
    return facts
out = {}
for p in sorted(glob.glob(sys.argv[1] + '/avtr-*.htm')):
    out[p.split('/')[-1]] = parse(p)
json.dump(out, open(sys.argv[2], 'w'))
f = out['avtr-20260930.htm']
names = defaultdict(set)
for n, s, e, d, v in f:
    if d: names[n].add(d)
for n in sorted(names):
    if any(k in n for k in ['Revenue', 'GrossProfit', 'OperatingIncome', 'SegmentReportingInformation', 'Adjusted']):
        print(n, sorted(names[n])[:8])
