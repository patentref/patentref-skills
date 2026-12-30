# claim-tree-reader

An agent skill for US patent claims from PatentRef. It reads the claims of a granted US patent as a tree: each independent claim split into preamble, transition and elements, the dependent claims nested under it, the terms each claim introduces and refers back to, parser notes and claim counts, with a link to every claim and element.

## Who makes this

PatentRef (https://patentref.io) makes this skill. The skill is free. It uses PatentRef's own API at https://patentref.io, which needs a Free key: 1,000 requests a month and 45 a minute, from https://patentref.io/api/v1/meta/signup/. Questions: hello@patentref.io.

PatentRef is an independent service and is not affiliated with the USPTO. Nothing the skill or the API returns is legal advice.

## What is in this folder

- `SKILL.md`: the skill, in the Agent Skills format (YAML front matter, then the instructions an agent reads).
- `README.md`: this file.
- `LICENSE`: the MIT License.
- `scripts/patentref.py`: the PatentRef API helper (Python standard library only; the key comes from PATENTREF_API_KEY and is never printed).
- `references/reading-claims.md`: the fields and parser flags of a PatentRef claim tree.

## Install

- Claude Code: copy this folder to `~/.claude/skills/claim-tree-reader/`, or to `.claude/skills/claim-tree-reader/` in a project. Or add the repository as a plugin marketplace with `/plugin marketplace add patentref/patentref-skills`, then `/plugin install patentref@patentref-skills`.
- Other agents that read the Agent Skills format: copy the folder to where that agent loads skills.

Set the key in the environment as `PATENTREF_API_KEY` before you start the agent. The helper needs Python 3.8 or later. It sends the key only to https://patentref.io, in the X-Api-Key header, and sends a User-Agent that names the skill. Optional environment variables: PATENTREF_TIMEOUT (seconds per request, default 60) and PATENTREF_QUIET=1 (no status line on stderr).

## Source

- This skill: https://github.com/patentref/patentref-skills (the folder `skills/claim-tree-reader`).
- The data: PatentRef's own snapshot of the USPTO PatentsView bulk data, refreshed from USPTO releases. Patent data from PatentsView and the USPTO, used under CC BY 4.0.
- The MCP server for the same API: https://github.com/patentref/patentref-mcp, on PyPI as https://pypi.org/project/patentref-mcp/, and hosted at https://patentref.io/mcp.

## License

The files of this skill are licensed under the MIT License; the full text is in `LICENSE`. Patent data the skill fetches is CC BY 4.0, with this attribution line: "Patent data from PatentsView and the USPTO, used under CC BY 4.0."
