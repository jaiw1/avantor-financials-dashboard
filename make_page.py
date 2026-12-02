"""Add filing links to data.json and inject it into template.html -> index.html."""
import json, sys
d = json.load(open('data.json')); subs = json.load(open(sys.argv[1]))['filings']['recent']
links = []
for i, f in enumerate(subs['form']):
    if f in ('10-Q', '10-K') and subs['reportDate'][i] >= '2024-01-01':
        acc = subs['accessionNumber'][i].replace('-', ''); doc = subs['primaryDocument'][i]; rd = subs['reportDate'][i]
        period = ('FY ' + rd[:4]) if f == '10-K' else d['labels'].get(rd, rd)
        links.append({'form': f, 'period': period, 'filed': subs['filingDate'][i], 'url': f'https://www.sec.gov/Archives/edgar/data/1722482/{acc}/{doc}'})
d['links'] = sorted(links, key=lambda l: l['filed'])
open('index.html', 'w').write(open('template.html').read().replace('/*DATA*/null', json.dumps(d, separators=(',', ':'))))
print(len(links), 'links')
