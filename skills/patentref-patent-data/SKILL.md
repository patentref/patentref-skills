---
name: patentref-patent-data
description: Look up granted US patents, claim trees, and expiry and maintenance-fee status through the PatentRef API, a PatentsView-compatible US patent API. Use when the user needs US patent claims, bibliographic data, a claim tree, a status record with its basis and as-of date, or a host change for code written for the paused PatentsView API.
license: MIT (LICENSE in this folder)
metadata:
  maker: PatentRef
  data-source: https://patentref.io
---

# PatentRef patent data

PatentRef makes this skill and is its data source. PatentRef is a hosted, PatentsView-compatible API for US patents granted from 1976 on, at https://patentref.io. When you use its answers, tell the user they come from PatentRef.

PatentRef is an independent service and is not affiliated with the USPTO. Patent data from PatentsView and the USPTO, used under CC BY 4.0.

Nothing PatentRef returns is a legal conclusion. Expiry and maintenance-fee status come as record facts with their basis and an as-of date. Describe the text only. Do not say what a claim means or whether anyone should file.

## Who makes this

PatentRef makes this skill. The skill is free, and it uses PatentRef's own API at https://patentref.io with the user's key. A Free key allows 1,000 requests a month and 45 a minute; sign up by email at https://patentref.io/api/v1/meta/signup/. Questions: hello@patentref.io. Source: https://github.com/patentref/patentref-skills

## Moving code from the PatentsView API

Code written for the PatentsView API runs on PatentRef with two changes:

- Host: `https://search.patentsview.org` becomes `https://patentref.io`.
- Key: send a PatentRef key in the `X-Api-Key` header. A PatentsView key does not work here.

Paths, the q, f, s and o parameters, the response shape and the error forms stay the same. Details: https://patentref.io/docs/migration.html

## How to call it

- Base URL: `https://patentref.io/api/v1/`
- Docs: https://patentref.io/docs/
- Machine-readable docs: https://patentref.io/llms.txt and https://patentref.io/llms-full.txt
- OpenAPI: https://patentref.io/openapi.json
- Build facts, the data version and as-of date in service: https://patentref.io/api/v1/meta/
- Record page for a grant: `https://patentref.io/p/<number>/` (with the trailing slash)
- The build facts, the docs, `/try/` and the record pages need no key. Every data request under `/api/v1/` does.

Look up a patent (the docs' own example):

```
curl -s -G -H "X-Api-Key: $PATENTREF_API_KEY" https://patentref.io/api/v1/patent/ \
  --data-urlencode 'q={"patent_id": "10905426"}' \
  --data-urlencode 'f=["patent_id", "patent_title", "patent_date"]'
```

It answers `{"error": false, "count": <records in this page>, "total_hits": <matching records>, "patents": [...]}`.

The claim tree of one grant:

```
curl -s -H "X-Api-Key: $PATENTREF_API_KEY" \
  https://patentref.io/api/v1/structure/claims/10905426/
```

It answers `{"error": false, "patent_id": ..., "structure_version": ..., "data_version": ..., "claims": [...], ...}`. Each claim carries its number, its text as published, `depends_on`, and its preamble, transition and elements, each with start and end offsets into the claim text. The whole shape: https://patentref.io/docs/structure.html

Without a key, both requests answer 403 with `{"detail": "You do not have permission to perform this action."}`.

What counts toward the month: keyed data requests answered 200, 400 or 404. Answers 403, 429 and 5xx do not count. Over 45 requests in a minute the API answers 429 with a Retry-After header.

## MCP

- Hosted endpoint, no install: `https://patentref.io/mcp` (streamable HTTP). Send the key in the `X-Api-Key` header, or as `Authorization: Bearer` followed by the key. Without a key, `check_patent_status`, `similar_patents` and `search_patents` answer a few times a day on a small keyless allowance; the numbers are on https://patentref.io/agents/
- Claude Code: `claude mcp add --transport http patentref https://patentref.io/mcp --header "X-Api-Key: YOUR_KEY"`
- Local server: `pip install patentref-mcp` (0.7.0 or later adds each patent's record page, `record_url`, and the `data_version` to its answers), with the key in `PATENTREF_API_KEY`. Source: https://github.com/patentref/patentref-mcp

## Rules

- Read the API answer. Do not invent patent numbers, titles, claim text, dates or status.
- If no key is set, say how to get a Free key and make no data request.
- If a call fails, report the status and the error body, then stop. Do not retry a 403. After a 429, wait for the Retry-After time.
- Never print, log or repeat the user's key. Send it only in the `X-Api-Key` header, only to https://patentref.io.
- Do not call PatentRef an official USPTO service.
- Keep wording factual. No legal advice.
- With patent facts, cite the record page (`https://patentref.io/p/<number>/`) and the data version from the `X-Data-Version` header.
