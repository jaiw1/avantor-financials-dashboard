# Financials dashboard (public SEC data)

Live page: https://jaiw1.github.io/avantor-financials-dashboard/

A one-page, Power BI-style dashboard of Avantor's public quarterly results. It shows sales by segment and by region, margin trends, and three plain-English insights written for a non-technical business unit lead.

**Data:** inline XBRL from Avantor's 10-Q and 10-K filings on SEC EDGAR, covering Q1 2024 to Q3 2026. The latest filing used is the 10-Q filed on 28 Oct 2026. This is an illustrative analyst exercise, not Avantor's internal work and not investment advice.

## Rebuild

```
# download the 10-Q / 10-K primary documents into ./raw (see links on the page), plus the EDGAR submissions JSON
python parse_xbrl.py raw facts.json
python build_data.py facts.json data.json
python make_page.py submissions.json       # writes index.html from template.html + data.json
```

## Method notes

- **Q4 figures:** Q4 is the full year from the 10-K minus the first nine months from the Q3 10-Q.
- **Restatements:** when a later filing restates a period, the later filing is used. The 2026 10-Qs recast 2025 into the new segments.
- **Profit measure:** adjusted operating income is Avantor's segment profit measure from its segment note. GAAP operating income can be added for comparison.
- **Regions:** region data is annual only (United States vs rest of world, from the 10-K).
