# PatentRef query recipes

The helper builds queries in the PatentSearch v1 grammar that PatentRef serves. Full guide: https://patentref.io/llms-full.txt. Field list: https://patentref.io/openapi.json.

## Grammar in brief

- A query is one JSON object with exactly one top-level key. The helper joins your options with _and.
- _text_phrase: the words in this order. _text_all: all of the words. _text_any: any of the words. These work on text fields such as patent_title, patent_abstract and claim_text.
- Words are matched as tokens: case and punctuation such as hyphens are ignored ("solid state" matches "solid-state"), accents count, and there is no stemming ("battery" does not match "batteries").
- _begins: case-insensitive prefix on a whole value, for example a CPC group prefix or the start of an assignee name.
- Dates take YYYY, YYYY-MM or YYYY-MM-DD; a partial date spans its year or month.
- A list value means any of: {"patent_id": ["10000000", "9999999"]}.
- Pages hold up to 1,000 records. The helper follows the cursor with --pages; each page is one request.

## Recipes (helper commands)

Exact phrase in title or abstract, granted since 2010:

```
python3 scripts/patentref.py search --phrase "heat exchanger" --since 2010 --size 100
```

All words in the abstract only:

```
python3 scripts/patentref.py search --all-words "induction cooktop coil" --within abstract
```

Any of several words, inside a CPC group prefix:

```
python3 scripts/patentref.py search --any-words "gutter guard screen" --cpc-begins E04D13
```

Exact CPC group:

```
python3 scripts/patentref.py search --cpc H01M10/0525 --since 2020 --size 50
```

Assignee name prefix (PatentsView name clusters):

```
python3 scripts/patentref.py search --assignee-begins "Acme" --since 2015 --size 100
```

Most cited patents in a set:

```
python3 scripts/patentref.py search --phrase "wind turbine blade" --sort patent_num_times_cited_by_us_patents:desc --size 25 --fields patent_id,patent_title,patent_date,patent_num_times_cited_by_us_patents
```

Add expiry and fee status to each record (the lapse group comes with f only; it cannot be searched or sorted on the server):

```
python3 scripts/patentref.py search --phrase "wind turbine blade" --with-status --size 50
```

Claim text phrase (grants up to the newest week the long-text file in service holds; its version is in the X-Text-Data-Version header):

```
python3 scripts/patentref.py claim-search --phrase "rotor blade" --size 50
```

US patents a patent cites, and the US patents that cite it:

```
python3 scripts/patentref.py citations 7861317
python3 scripts/patentref.py citations 7861317 --forward
```

Anything else, with the generic commands (q, f, s and o take JSON):

```
python3 scripts/patentref.py post /api/v1/patent/ --body-file query.json
```

## Field names worth knowing

- patent_id, patent_title, patent_abstract, patent_date, patent_type, patent_earliest_application_date
- assignees.assignee_organization, assignees.raw_assignee_organization (the name as printed on the grant)
- inventors (the whole group), cpc_current.cpc_group_id
- patent_num_times_cited_by_us_patents, patent_num_us_patents_cited
- lapse (expiry and fee status group; f only)

## Limits

- 45 requests a minute and 1,000 a month on a Free key, and 1,000 keyed requests a UTC day from one network address across all its Free keys. A 429 answer carries Retry-After; the helper waits once and retries when it is 65 seconds or less, and otherwise stops.
- A POST body may be 64,000 bytes, and q may be 16 KB (16,384 bytes). A GET request line may be 8,190 bytes; the helper keeps a `similar` request line within 4,094 bytes and cuts a long text until it fits.
- Pre-grant publications, and the /cpc_class/, /cpc_subclass/, /uspc_mainclass/ and /wipo/ lookups, answer 501 in the current build; each patent still carries its CPC, USPC and WIPO groups.
