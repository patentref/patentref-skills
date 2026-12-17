# PatentRef skills

Agent skills from PatentRef for US patent data. Each skill is free, names PatentRef as its maker and its data source, and calls PatentRef's own API at https://patentref.io with the user's key.

## Skills

| Skill | What it does |
| --- | --- |
| [patentref-patent-data](skills/patentref-patent-data/) | Looks up granted US patents, claim trees, and expiry and maintenance-fee status through the PatentRef API, and moves code written for the PatentsView API to PatentRef by changing the host and the key. |

## Install

Claude Code, with this repository as a plugin marketplace:

```
/plugin marketplace add patentref/patentref-skills
/plugin install patentref@patentref-skills
```

Or copy a skill folder, such as `skills/patentref-patent-data/`, to `~/.claude/skills/`. Agents that read the Agent Skills format (https://agentskills.io) load the same folder.

The API needs a Free key, sent in the `X-Api-Key` header: 1,000 requests a month and 45 a minute, from https://patentref.io/api/v1/meta/signup/. Set it in the environment as `PATENTREF_API_KEY` before you start the agent.

## Who makes this

PatentRef (https://patentref.io) makes these skills. They are free and use PatentRef's own API. PatentRef is an independent service and is not affiliated with the USPTO. Nothing the skills or the API return is legal advice. Questions: hello@patentref.io.

## Source and data

- The skills: this repository.
- The data: PatentRef's own snapshot of the USPTO PatentsView bulk data, refreshed from USPTO releases. Patent data from PatentsView and the USPTO, used under CC BY 4.0.
- The MCP server the skills name: https://github.com/patentref/patentref-mcp

## License

The files in this repository are licensed under the MIT License; the full text is in `LICENSE`, and each skill folder carries a copy. Patent data the skills fetch is CC BY 4.0, with this attribution line: "Patent data from PatentsView and the USPTO, used under CC BY 4.0."
