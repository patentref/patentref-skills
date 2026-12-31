---
name: patent-landscape
description: Map who holds US patents in a technical field from a defined search (grants per year, the most active assignees and inventors, the CPC groups they use and the most cited patents), with the exact query and data version behind every count. Use when someone asks who is patenting in an area, which companies hold the most patents in a field, how grant activity changed over time, or wants a patent landscape table for a technology. Uses the PatentRef API (Free key) and a local tally script. Counts and records only, not legal advice.
license: MIT (LICENSE in this folder)
compatibility: Needs Python 3.8 or later and network access to patentref.io. Works in Claude Code and other agents that can run scripts.
metadata:
  maker: PatentRef
  data-source: https://patentref.io
  version: "0.2.0"
---

# Patent landscape (US granted patents)

PatentRef makes this skill and is its data source. PatentRef (https://patentref.io) is a hosted, PatentsView-compatible API for US patents granted from 1976 on. Requests need a Free PatentRef key in the environment variable PATENTREF_API_KEY: 1,000 requests a month and 45 a minute, from https://patentref.io/api/v1/meta/signup/?utm_source=skill-landscape. When you use its answers, tell the person they come from PatentRef.

PatentRef is an independent service and is not affiliated with the USPTO. Patent data from PatentsView and the USPTO, used under CC BY 4.0.

Research help, not legal advice: this skill counts public patent records that match a search. Its output is a starting point for a search, not an opinion. The counts say nothing about what any patent covers or about anyone's legal position. A registered patent practitioner (a patent attorney or patent agent) advises on those questions.

## Who makes this

PatentRef makes this skill. The skill is free and uses PatentRef's own API with the person's key. Questions: hello@patentref.io. Source: https://github.com/patentref/patentref-skills

## Setup

- PATENTREF_API_KEY set in the environment (never in the chat or a project file). Check it with `python3 scripts/patentref.py usage`, which does not count toward the allowance. If no key is set, say how to get a Free key and make no data request.
- If a call fails, report the status and the error body, then stop. Do not retry a 403. After a 429, wait for the Retry-After time.
- Never print, log or repeat the person's key. The helper sends it only in the `X-Api-Key` header, only to https://patentref.io.
- Python 3.8 or later. The commands below say python3; on Windows use python.
- Paths are relative to this skill's folder (the base directory shown when the skill loads).
- With the PatentRef MCP server connected (hosted at https://patentref.io/mcp, or patentref-mcp 0.7.0 or later on the machine), its search_patents tool answers the same search grammar. A landscape pulls pages of up to 1,000 records and tallies them locally, so use this skill's helper for the pull.

## Budget

A landscape usually takes 5 to 15 requests: one to size the set, one per page of up to 1,000 patents, and a few for assignee and CPC lookups. Report the count used.

## Steps

1. Define the field with the person: 2 to 5 phrases or word sets, optional CPC groups, and a date window. Write the query down exactly; counts mean nothing without it.
2. Check coverage: `python3 scripts/patentref.py meta` (no key, does not count) for the data version and as-of date.
3. Size the set: run the search with `--size 1` and read total_hits. If it is over about 5,000, tighten the definition (a CPC group, a shorter date window, an extra required word) and agree the change with the person.
4. Pull the set (each page of 1,000 is one request):

```
python3 scripts/patentref.py search --phrase "heat pump" --cpc-begins F25B --since 2010 --fields patent_id,patent_title,patent_date,assignees,cpc_current.cpc_group_id,patent_num_times_cited_by_us_patents --size 1000 --pages 5 --save set.json
```

Add `inventors` to `--fields` when the person wants inventor counts.

5. Tally it locally (no requests): `python3 scripts/tally.py set.json --top 15`. Several saved files can be combined; numbers are counted once.
6. Assignee detail for 3 to 5 names: `python3 scripts/patentref.py assignee --begins "<name start>"` returns the PatentsView assignee records with total patents and patents per year. PatentsView groups spellings of a name into one cluster label, which can differ from the name printed on a grant; the field raw_assignee_organization holds the printed name.
7. CPC titles for the top groups: `python3 scripts/patentref.py cpc-title <group>` (one request each).
8. Most cited patents: they are in the tally, or run the search again with `--sort patent_num_times_cited_by_us_patents:desc --size 25`.

## Report

- The definition: the exact query, the date window, the data version and as-of date, total_hits against the number of patents pulled, and the requests used.
- Grants per year (table).
- Most active assignees in the set: assignee label, grants in the set, share of the set, years with grants, top CPC groups, two example patents with record links (https://patentref.io/p/<number>/).
- Most frequent inventors (when pulled), most frequent CPC groups with titles, most cited patents in the set.
- Sparse areas, counts only: CPC groups or term combinations with few grants in the set. Describe them as counts, never as openings or opportunities.
- Limits: US granted patents only (no published applications, nothing from other offices), counted by grant date, assignee names as PatentsView clusters, and grants after the PatentsView release (the weekly grants line of `meta`) carry names as printed, without cluster ids.
- Questions the person may want to take to a patent practitioner.
- One closing line: "These are counts of US granted patents that match one search. They are a starting point for a search, not a legal or market opinion."

## Hard limits

- Counts and records only. No rankings of legal exposure, no freedom-to-operate statements, no advice on where to file or what to avoid.
- No claim charts and no comparison of any claim with a product or process.
- Do not fetch pages from patents.google.com. A person may open those by hand; for data use PatentRef.

## Commands

```
python3 scripts/patentref.py usage
python3 scripts/patentref.py meta
python3 scripts/patentref.py search --phrase "heat pump" --cpc-begins F25B --since 2010 --size 1
python3 scripts/patentref.py search --phrase "heat pump" --cpc-begins F25B --since 2010 --fields patent_id,patent_title,patent_date,assignees,cpc_current.cpc_group_id,patent_num_times_cited_by_us_patents --size 1000 --pages 5 --save set.json
python3 scripts/tally.py set.json --top 15
python3 scripts/tally.py set.json --json
python3 scripts/patentref.py assignee --begins "Acme"
python3 scripts/patentref.py cpc-title F25B30/02
python3 scripts/patentref.py search --phrase "heat pump" --since 2010 --sort patent_num_times_cited_by_us_patents:desc --size 25 --fields patent_id,patent_title,patent_date,patent_num_times_cited_by_us_patents
```
