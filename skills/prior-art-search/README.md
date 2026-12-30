# prior-art-search

An agent skill for searching US granted patents from PatentRef. It searches titles, abstracts and claim text, ranks similar patents and follows citations for an invention idea, then reports the closest references with short quotes, record links and a log of what was searched and what was not. It covers US granted patents only and is not a patentability, novelty or freedom-to-operate opinion.

## Who makes this

PatentRef (https://patentref.io) makes this skill. The skill is free. It uses PatentRef's own API at https://patentref.io, which needs a Free key: 1,000 requests a month and 45 a minute, from https://patentref.io/api/v1/meta/signup/. Questions: hello@patentref.io.

PatentRef is an independent service and is not affiliated with the USPTO. Nothing the skill or the API returns is legal advice.

## What is in this folder

- `SKILL.md`: the skill, in the Agent Skills format (YAML front matter, then the instructions an agent reads).
- `README.md`: this file.
- `LICENSE`: the MIT License.
- `scripts/patentref.py`: the PatentRef API helper (Python standard library only; the key comes from PATENTREF_API_KEY and is never printed).
- `references/query-recipes.md`: search patterns in the PatentSearch grammar.
- `references/sources-for-people.md`: the sources a person checks by hand (published applications, other offices, non-patent literature).

## Install

- Claude Code: copy this folder to `~/.claude/skills/prior-art-search/`, or to `.claude/skills/prior-art-search/` in a project. Or add the repository as a plugin marketplace with `/plugin marketplace add patentref/patentref-skills`, then `/plugin install patentref@patentref-skills`.
- Other agents that read the Agent Skills format: copy the folder to where that agent loads skills.

Set the key in the environment as `PATENTREF_API_KEY` before you start the agent. The helper needs Python 3.8 or later. It sends the key only to https://patentref.io, in the X-Api-Key header, and sends a User-Agent that names the skill. Optional environment variables: PATENTREF_TIMEOUT (seconds per request, default 60) and PATENTREF_QUIET=1 (no status line on stderr).

## Source

- This skill: https://github.com/patentref/patentref-skills (the folder `skills/prior-art-search`).
- The data: PatentRef's own snapshot of the USPTO PatentsView bulk data, refreshed from USPTO releases. Patent data from PatentsView and the USPTO, used under CC BY 4.0.
- The MCP server for the same API: https://github.com/patentref/patentref-mcp, on PyPI as https://pypi.org/project/patentref-mcp/, and hosted at https://patentref.io/mcp.

## License

The files of this skill are licensed under the MIT License; the full text is in `LICENSE`. Patent data the skill fetches is CC BY 4.0, with this attribution line: "Patent data from PatentsView and the USPTO, used under CC BY 4.0."
