# Changes

Newest at the top. Dates are UTC.

## 0.3.0 (2027-01-01), PatentRef

- patentref-patent-data 0.2.0: adds the status call `/api/v1/lapse/status/<number>/` and the token-capped brief `/api/v1/structure/brief/<number>/`, each with an example; states which answers count toward the month and which limits answer 429; the MCP lines no longer put a key in a command; the local server install is a one-time step in the folder's README, pinned to patentref-mcp 0.7.0.
- prior-art-search 0.2.0: same wording on which answers count; new wording on where the key comes from.
- prior-art-search, claim-tree-reader and patent-landscape 0.2.0: the helper now uses the server's request line limit of 8,190 bytes (it cut at 4,094), so long `similar` texts are cut less.
- README: names the homepage, https://patentref.io/skills/.
