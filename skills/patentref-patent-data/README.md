# patentref-patent-data

An agent skill for US patent data from PatentRef. It tells an agent how to look up granted US patents, claim trees, and expiry and maintenance-fee status through the PatentRef API, and how to move code written for the PatentsView API to PatentRef by changing the host and the key.

## Who makes this

PatentRef (https://patentref.io) makes this skill. The skill is free. It uses PatentRef's own API at https://patentref.io, which needs a Free key: 1,000 requests a month and 45 a minute, from https://patentref.io/api/v1/meta/signup/. Questions: hello@patentref.io.

PatentRef is an independent service and is not affiliated with the USPTO. Nothing the skill or the API returns is legal advice.

## What is in this folder

- `SKILL.md`: the skill, in the Agent Skills format (YAML front matter, then the instructions an agent reads).
- `README.md`: this file.
- `LICENSE`: the MIT License.

## Install

- Claude Code: copy this folder to `~/.claude/skills/patentref-patent-data/`, or to `.claude/skills/patentref-patent-data/` in a project. Or add the repository as a plugin marketplace with `/plugin marketplace add patentref/patentref-skills`, then `/plugin install patentref@patentref-skills`.
- Other agents that read the Agent Skills format: copy the folder to where that agent loads skills.

Set the key in the environment as `PATENTREF_API_KEY` before you start the agent.

## Optional: the local MCP server

The REST calls in the skill need no install. If you want the MCP server on your own machine, run this once yourself (Python 3.10 or later):

```
pip install patentref-mcp==0.7.0
```

Set `PATENTREF_API_KEY` in the environment before the session starts.

## Source

- This skill: https://github.com/patentref/patentref-skills (the folder `skills/patentref-patent-data`).
- The data: PatentRef's own snapshot of the USPTO PatentsView bulk data, refreshed from USPTO releases. Patent data from PatentsView and the USPTO, used under CC BY 4.0.
- The MCP server the skill names: https://github.com/patentref/patentref-mcp, on PyPI as https://pypi.org/project/patentref-mcp/.

## License

The files of this skill are licensed under the MIT License; the full text is in `LICENSE`. Patent data the skill fetches is CC BY 4.0, with this attribution line: "Patent data from PatentsView and the USPTO, used under CC BY 4.0."
