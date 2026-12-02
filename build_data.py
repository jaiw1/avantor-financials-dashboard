"""Build the dashboard dataset from Avantor 10-Q/10-K inline-XBRL facts (output of parse_xbrl.py).
Quarterly values come straight from each 10-Q's three-month columns. Q4 = full year (10-K) minus nine months (Q3 10-Q).
When a later filing restates a period (e.g. 2026 10-Qs recast 2025 under new segments), the later filing wins."""
import json, sys
from datetime import date
F = json.load(open(sys.argv[1]))
order = sorted(F)  # filenames sort by period end
def days(s, e): return (date.fromisoformat(e) - date.fromisoformat(s)).days
def facts(name, dims):
    out = {}  # (kind, end) -> (value, filename)
    for fn in order:
        for n, s, e, d, v in F[fn]:
            if n != name or not s or tuple(x[1] for x in d) != dims: continue
            L = days(s, e); kind = 'Q' if 80 <= L <= 100 else '9M' if 260 <= L <= 280 else 'FY' if 350 <= L <= 380 else None
            if kind: out[(kind, e)] = (v / 1e6, fn)
    return out
Q_ENDS = [f'{y}-{md}' for y in (2024, 2025, 2026) for md in ('03-31', '06-30', '09-30', '12-31')][:11]
LABEL = {e: f"Q{['03-31','06-30','09-30','12-31'].index(e[5:]) + 1} {e[:4]}" for e in Q_ENDS}
def quarterly(name, dims):
    f = facts(name, dims); out, src = {}, {}
    for e in Q_ENDS:
        if ('Q', e) in f: out[e], src[e] = round(f[('Q', e)][0], 1), f[('Q', e)][1]
        elif e.endswith('12-31') and ('FY', e) in f and ('9M', e[:4] + '-09-30') in f:
            out[e] = round(f[('FY', e)][0] - f[('9M', e[:4] + '-09-30')][0], 1); src[e] = f[('FY', e)][1] + ' minus 9M'
    return out, src
def q9(name, dims):  # 9M segment values when only FY+Q exist: derive Q4 = FY - (Q1+Q2+Q3)
    f = facts(name, dims); out = {}
    for e in Q_ENDS:
        if ('Q', e) in f: out[e] = round(f[('Q', e)][0], 1)
    for y in ('2024', '2025'):
        fy = f.get(('FY', y + '-12-31'))
        qs = [out.get(f'{y}-{m}') for m in ('03-31', '06-30', '09-30')]
        if fy and all(q is not None for q in qs): out[y + '-12-31'] = round(fy[0] - sum(qs), 1)
    return out
cons = {}
for key, nm in [('sales', 'Revenues'), ('gross', 'GrossProfit'), ('op', 'OperatingIncomeLoss'), ('adjop', 'AdjustedOperatingIncome')]:
    v, src = quarterly(nm, ())
    cons[key] = v; cons[key + '_src'] = src
# adjusted operating income 2024 Q1-Q3 only exists as segment rows: total = segments + corporate
for e in Q_ENDS:
    if e not in cons['adjop']:
        parts = [q9('AdjustedOperatingIncome', d).get(e) for d in [('OperatingSegmentsMember', 'LaboratorySolutionsSegmentMember'), ('OperatingSegmentsMember', 'BioscienceProductionSegmentMember'), ('CorporateNonSegmentMember',)]]
        if all(p is not None for p in parts): cons['adjop'][e] = round(sum(parts), 1); cons['adjop_src'][e] = 'sum of segments + corporate'
OS = 'OperatingSegmentsMember'
def seg_rev(m):  # segment sales appear with and without the ConsolidationItems axis
    a = q9('Revenues', (OS, m)); b = q9('Revenues', (m,))
    return {e: a.get(e, b.get(e)) for e in Q_ENDS if a.get(e, b.get(e)) is not None}
segs = {
  'current': {'note': 'Segments as reported from 2026: VWR Distribution & Services and Bioscience & Medtech Products. The 2026 10-Qs recast 2025 quarters on this basis; Q4 2025 was not recast in a 10-Q, so it is left out.',
              'names': ['VWR Distribution & Services', 'Bioscience & Medtech Products'],
              'sales': [seg_rev('VWRDistributionServicesSegmentMember'), seg_rev('BioscienceMedtechProductsSegmentMember')],
              'adjop': [q9('AdjustedOperatingIncome', (OS, 'VWRDistributionServicesSegmentMember')), q9('AdjustedOperatingIncome', (OS, 'BioscienceMedtechProductsSegmentMember'))]},
  'prior': {'note': 'Segments as reported in 2024 and 2025: Laboratory Solutions and Bioscience Production. Q4 values are full year (10-K) minus Q1–Q3.',
            'names': ['Laboratory Solutions', 'Bioscience Production'],
            'sales': [seg_rev('LaboratorySolutionsSegmentMember'), seg_rev('BioscienceProductionSegmentMember')],
            'adjop': [q9('AdjustedOperatingIncome', (OS, 'LaboratorySolutionsSegmentMember')), q9('AdjustedOperatingIncome', (OS, 'BioscienceProductionSegmentMember'))]}
}
for k in segs:  # keep only quarters belonging to that basis
    keep = [e for e in Q_ENDS if (e >= '2025' if k == 'current' else e < '2026')]
    for arr in ('sales', 'adjop'):
        segs[k][arr] = [{e: d[e] for e in keep if e in d} for d in segs[k][arr]]
    # current basis: drop 2025 Q4 if present
    if k == 'current':
        for arr in ('sales', 'adjop'):
            for d in segs[k][arr]: d.pop('2025-12-31', None)
region = {}
for y in ('2022', '2023', '2024', '2025'):
    us = facts('Revenues', ('US',)).get(('FY', y + '-12-31')); ot = facts('Revenues', ('AllOtherCountriesMember',)).get(('FY', y + '-12-31'))
    if us and ot: region[y] = {'United States': round(us[0], 1), 'Rest of world': round(ot[0], 1)}
out = {'quarters': Q_ENDS, 'labels': LABEL, 'cons': cons, 'segs': segs, 'region': region,
       'filings': {fn: fn.replace('avtr-', '').replace('.htm', '') for fn in order}}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
for e in Q_ENDS:
    s, g, o, a = cons['sales'].get(e), cons['gross'].get(e), cons['op'].get(e), cons['adjop'].get(e)
    print(LABEL[e], s, g, o, a, f'GM {g/s:.1%}' if s and g else '', f'AdjOM {a/s:.1%}' if s and a else '')
for k, v in segs.items():
    print(k, v['names']); [print('  sales', d) for d in v['sales']]; [print('  adjop', d) for d in v['adjop']]
print(region)
