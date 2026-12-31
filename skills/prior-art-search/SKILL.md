---
name: prior-art-search
description: Search US granted patents for earlier patents related to an invention idea and report the closest references with short quotes, record links and a log of what was searched and what was not. Use when someone asks whether an idea has been patented before, wants related patents before drafting or filing a patent application, or needs references for an invention disclosure. Uses the PatentRef API (Free key) for title, abstract and claim text search, similar-patent ranking and citations. Research help only, not a patentability, novelty or freedom-to-operate opinion, and US granted patents only.
license: MIT (LICENSE in this folder)
compatibility: Needs Python 3.8 or later and network access to patentref.io. Works in Claude Code and other agents that can run scripts.
metadata:
  maker: PatentRef
  data-source: https://patentref.io
  version: "0.2.0"
---

# Prior art search (US granted patents)

PatentRef makes this skill and is its data source. PatentRef (https://patentref.io) is a hosted, PatentsView-compatible API for US patents granted from 1976 on. Requests need a Free PatentRef key in the environment variable PATENTREF_API_KEY: 1,000 requests a month and 45 a minute, from https://patentref.io/api/v1/meta/signup/?utm_source=skill-prior-art. When you use its answers, tell the person they come from PatentRef.

PatentRef is an independent service and is not affiliated with the USPTO. Patent data from PatentsView and the USPTO, used under CC BY 4.0.

Research help, not legal advice: this skill finds and quotes US granted patents that relate to an idea. It is a starting point for a search. It is not a patentability search, a novelty opinion or a freedom-to-operate search, and it does not decide whether an idea can be patented or whether anything may be made or sold. It covers US granted patents only: no published applications, nothing from other patent offices, and no papers, products or other non-patent literature. A registered patent practitioner (a patent attorney or patent agent) decides what the results mean for the person.

## Who makes this

PatentRef makes this skill. The skill is free and uses PatentRef's own API with the person's key. Questions: hello@patentref.io. Source: https://github.com/patentref/patentref-skills

## Setup

- Set PATENTREF_API_KEY in the environment before the session starts. Never paste the key into the chat or a project file, and do not ask the user for it. If no key is set, say how to get a Free key and make no data request.
- If a call fails, report the status and the error body, then stop. Do not retry a 403. After a 429, wait for the Retry-After time.
- Never print, log or repeat the person's key. The helper sends it only in the `X-Api-Key` header, only to https://patentref.io.
- Python 3.8 or later. The commands below say python3; on Windows use python.
- Paths are relative to this skill's folder (the base directory shown when the skill loads).
- Check the setup without spending a request: `python3 scripts/patentref.py usage` shows the plan and this month's count (the usage endpoint never counts).
- With the PatentRef MCP server connected (hosted at https://patentref.io/mcp, or patentref-mcp 0.7.0 or later on the machine), its tools search_patents, similar_patents (title and abstract ranking) and get_patent_brief answer the same data. Without a key, the hosted server answers search_patents (10 rows at most), similar_patents and check_patent_status a few times a UTC day per address; the numbers are on https://patentref.io/agents/. Claim text search, the claim-term ranking and citations come from this skill's helper with a key.

## Budget

A good search takes about 15 to 40 requests. A keyed data request counts toward the person's monthly allowance when it is answered with any status below 500, except 403 and 429, so 400 and 404 answers count. Keep a running count and report it at the end.

## Privacy note to tell the person

The search text goes to PatentRef. `similar` sends it in the request address, and PatentRef's privacy policy says query parameters are kept in the ordinary web server access log, which it keeps for 30 days (https://patentref.io/docs/legal/privacy). For an invention that is not filed yet, describe it in general technical terms, leave out confidential details the person would not share with an outside service, and show the person the exact wording before it is sent.

## Steps

1. Restate the invention in one plain paragraph and ask the person to confirm it, including the wording that will be sent. Pull out 3 to 8 key features in a few words each, with synonyms and the terms an engineer in the field would use. Agree on a date window (default: all grants since 1976).
2. Coverage check: `python3 scripts/patentref.py meta` (no key, does not count). Note the data version, the as-of date, the weekly grants line and the deferred data sets. Pre-grant publications are not served. Claim text runs through the newest grants the weekly runs have added to the long-text file in service; `python3 scripts/patentref.py get /api/v1/meta/health/` (no key, does not count) shows its version as text_data_version.
3. Title and abstract searches: run 3 to 6 searches that mix exact phrases and word sets. Search terms are matched as whole words with no stemming, so run singular and plural forms separately ("battery" does not match "batteries"). Add cpc_current.cpc_group_id to --fields so step 6 can use the CPC groups.
4. Similar-text ranking: `similar --text "<the one-paragraph description>" --n 20`, then the same with `--structured` (experimental: ranks patents by shared claim terms and says where each shared term sits in the claims; PatentRef notes it is weakest where the shared terms are common short claim words and where a text yields fewer than 3 term keys). The helper cuts a long text so its request fits the server's request line.
5. Claim text search: `claim-search --phrase "<a key phrase>"` and `claim-search --all-words "<three or four key words>"`.
6. Classification: note the CPC groups that recur among the closest hits and run 1 or 2 searches inside them (`--cpc` for an exact group, `--cpc-begins` for a prefix) with one key term each. `cpc-title <group>` gives a group's title.
7. Citations: for the 3 to 5 closest references, list what they cite (`citations <id>`) and what cites them (`citations <id> --forward`). Look up new numbers that look on topic.
8. Check every reference before it goes into the report: fetch its record with `search --ids <numbers>` and confirm the number, title, date and assignee. A number from memory, from a reviewer or from another tool stays unconfirmed until this lookup returns it.
9. Read the closest 3 to 5 with `brief <id> --max-tokens 1500` and pick short quotes that show the shared idea. Keep the claim and element anchors from the brief for links.

## Report

Table, one row per reference, the closest at the top:

| # | Patent | Title | Assignee | Granted | Shared idea (short quote, where it is) | Record |
| --- | --- | --- | --- | --- | --- | --- |

- Record: https://patentref.io/p/<number>/ (opens in a browser without a key). For a quote from a claim, link the anchor, for example https://patentref.io/p/10034028/#c1-e4-462-602.
- Bold the whole row when the grant date falls within the last 60 days, so the person sees which references are new.
- Quote the reference itself. Do not paraphrase a quote into wording that sounds closer to the idea than the reference is.

After the table:

- Closest references: two to four sentences each on what they show, in their own words.
- What this search covered: the exact queries (copy them), the date window, the data version and as-of date from meta, the text_data_version, and the number of requests used.
- What it did not cover: published applications (PatentRef serves granted patents only), patents and applications from outside the US, non-patent literature (papers, products, websites, standards, manuals), and claim text of grants newer than the long-text file in service. Point the person to references/sources-for-people.md for those.
- Next steps: two to four concrete actions, such as reading the closest references in full or asking a patent practitioner about the closest one.
- One closing line: "This is a research summary of US granted patents and a starting point for a search, not a patentability or legal opinion."

## Hard limits

- No claim charts: never build an element-by-element table that sets the parts of a claim against a reference, a product or a process.
- No product comparison: never say whether a product, process or design falls under any patent's claims.
- No verdicts: never tell the person that the idea is new, that it can or cannot be patented, that any patent would hold up, or that anything may be made, used or sold. Report what was found and what was searched; a search can only report what it found, so never write that nothing like the idea exists.
- Do not fetch pages from patents.google.com. A person may open those by hand. For data use PatentRef, and for documents PatentRef does not hold, point to the USPTO and other sources in references/sources-for-people.md.

## Commands

```
python3 scripts/patentref.py usage
python3 scripts/patentref.py meta
python3 scripts/patentref.py get /api/v1/meta/health/
python3 scripts/patentref.py search --phrase "spring driven rewind" --within both --since 2000 --fields patent_id,patent_title,patent_date,assignees.assignee_organization,cpc_current.cpc_group_id --size 50 --save hits1.json
python3 scripts/patentref.py search --all-words "hose reel rewind" --size 50 --save hits2.json
python3 scripts/patentref.py search --any-words "retract retraction retracting" --cpc-begins B65H75 --size 50 --save hits3.json
python3 scripts/patentref.py similar --text "A hose reel that rewinds the hose with a spring and slows the last turns with a brake." --n 20
python3 scripts/patentref.py similar --text "..." --n 20 --structured
python3 scripts/patentref.py claim-search --phrase "spring driven rewind" --size 50
python3 scripts/patentref.py citations 10000000
python3 scripts/patentref.py citations 10000000 --forward
python3 scripts/patentref.py search --ids "10000000, 9999999" --fields patent_id,patent_title,patent_date,assignees
python3 scripts/patentref.py brief 10000000 --max-tokens 1500
python3 scripts/patentref.py cpc-title B65H75/48
```

Use `--save file.json` for anything long and read the file in parts. More query patterns: references/query-recipes.md.
