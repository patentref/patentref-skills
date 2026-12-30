#!/usr/bin/env python3
"""Tally a saved PatentRef patent set into landscape tables.

Input: one or more JSON files written by "patentref.py search --save" (or raw
/api/v1/patent/ answers). Output: Markdown tables of grants per year, the most
active assignees, inventors and CPC groups, and the most cited patents in the
set. Counts describe the set only; they are not a legal or market opinion.

Usage:
  python3 tally.py set.json [more.json ...] [--top 15] [--json]

Ask for these fields when you build the set:
  patent_id, patent_title, patent_date, assignees, cpc_current.cpc_group_id,
  patent_num_times_cited_by_us_patents, and optionally inventors
"""

import argparse
import collections
import json
import sys

RECORD_URL = "https://patentref.io/p/"


def load_sets(paths):
    """Return (patents, queries, data_versions) with patents unique by number."""
    seen = collections.OrderedDict()
    queries, versions = [], []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        rows = data.get("patents") if isinstance(data, dict) else data
        if isinstance(data, dict):
            if data.get("query"):
                queries.append(data["query"])
            if data.get("data_version"):
                versions.append(data["data_version"])
        for rec in rows or []:
            pid = str(rec.get("patent_id") or "")
            if pid and pid not in seen:
                seen[pid] = rec
    return list(seen.values()), queries, versions


def name_from(entry, prefix):
    """Join the name parts of a group row (given name before family name)."""
    parts = [str(v) for k, v in sorted(entry.items()) if k.startswith(prefix) and v]
    return " ".join(parts)


def assignee_label(entry):
    org = entry.get("assignee_organization")
    if org:
        return str(org)
    return name_from(entry, "assignee_individual_name_") or None


def inventor_label(entry):
    return name_from(entry, "inventor_name_") or None


def year_of(rec):
    text = str(rec.get("patent_date") or "")
    return text[:4] if len(text) >= 4 else "unknown"


def ordered_unique(items):
    return list(collections.OrderedDict((x, None) for x in items if x).keys())


def tally(patents, top=15):
    total = len(patents)
    years = collections.Counter(year_of(r) for r in patents)
    assignees = collections.Counter()
    assignee_years = collections.defaultdict(set)
    assignee_examples = collections.defaultdict(list)
    assignee_cpc = collections.defaultdict(collections.Counter)
    inventors = collections.Counter()
    cpc = collections.Counter()
    unassigned = 0
    for rec in patents:
        groups = ordered_unique(g.get("cpc_group_id") for g in (rec.get("cpc_current") or []) if isinstance(g, dict))
        for group in groups:
            cpc[group] += 1
        labels = ordered_unique(assignee_label(a) for a in (rec.get("assignees") or []) if isinstance(a, dict))
        if not labels:
            unassigned += 1
        for label in labels:
            assignees[label] += 1
            assignee_years[label].add(year_of(rec))
            if len(assignee_examples[label]) < 2:
                assignee_examples[label].append(str(rec.get("patent_id")))
            for group in groups:
                assignee_cpc[label][group] += 1
        for label in ordered_unique(inventor_label(i) for i in (rec.get("inventors") or []) if isinstance(i, dict)):
            inventors[label] += 1
    cited = [r for r in patents if isinstance(r.get("patent_num_times_cited_by_us_patents"), (int, float))]
    cited.sort(key=lambda r: (-r["patent_num_times_cited_by_us_patents"], str(r.get("patent_id"))))

    def share(n):
        return round(100.0 * n / total, 1) if total else 0.0

    top_assignees = []
    for label, count in assignees.most_common(top):
        yrs = sorted(y for y in assignee_years[label] if y != "unknown")
        top_assignees.append({
            "assignee": label,
            "grants": count,
            "share_pct": share(count),
            "years": ("%s-%s" % (yrs[0], yrs[-1])) if yrs else "",
            "years_with_grants": len(yrs),
            "top_cpc": [g for g, _ in assignee_cpc[label].most_common(3)],
            "examples": assignee_examples[label],
        })
    singles = sorted(g for g, n in cpc.items() if n == 1)
    return {
        "patents": total,
        "no_assignee_listed": unassigned,
        "grants_per_year": sorted(years.items()),
        "assignees": top_assignees,
        "inventors": [{"inventor": k, "grants": v} for k, v in inventors.most_common(top)],
        "cpc_groups": [{"cpc_group": k, "patents": v, "share_pct": share(v)} for k, v in cpc.most_common(top)],
        "most_cited": [{
            "patent_id": str(r.get("patent_id")),
            "title": r.get("patent_title"),
            "granted": r.get("patent_date"),
            "cited_by_us_patents": r.get("patent_num_times_cited_by_us_patents"),
        } for r in cited[:top]],
        "cpc_groups_with_one_patent": singles[:top],
        "cpc_groups_with_one_patent_total": len(singles),
    }


def link(pid):
    return "[%s](%s%s/)" % (pid, RECORD_URL, pid)


def to_markdown(result, queries, versions):
    out = ["# Patent set tally", ""]
    out.append("Patents in the set: %s (unique patent numbers). Patents with no assignee listed: %s."
               % (result["patents"], result["no_assignee_listed"]))
    if versions:
        out.append("PatentRef data version: %s." % ", ".join(sorted(set(versions))))
    for query in queries[:3]:
        out.append("Query: `%s`" % json.dumps(query.get("q", query), ensure_ascii=False))
    out += ["", "## Grants per year", "", "| Year | Grants |", "| --- | --- |"]
    for year, count in result["grants_per_year"]:
        out.append("| %s | %s |" % (year, count))
    out += ["", "## Most active assignees in the set", "",
            "| Assignee name as recorded | Grants in set | Share of set | Years | Top CPC groups | Examples |",
            "| --- | --- | --- | --- | --- | --- |"]
    for row in result["assignees"]:
        out.append("| %s | %s | %s%% | %s | %s | %s |" % (
            row["assignee"].replace("|", "/"), row["grants"], row["share_pct"], row["years"],
            ", ".join(row["top_cpc"]), ", ".join(link(p) for p in row["examples"])))
    if result["inventors"]:
        out += ["", "## Most frequent inventors in the set", "", "| Inventor | Grants in set |", "| --- | --- |"]
        for row in result["inventors"]:
            out.append("| %s | %s |" % (row["inventor"].replace("|", "/"), row["grants"]))
    out += ["", "## Most frequent CPC groups in the set", "", "| CPC group | Patents in set | Share of set |",
            "| --- | --- | --- |"]
    for row in result["cpc_groups"]:
        out.append("| %s | %s | %s%% |" % (row["cpc_group"], row["patents"], row["share_pct"]))
    if result["most_cited"]:
        out += ["", "## Most cited patents in the set (cited by US patents)", "",
                "| Patent | Title | Granted | Cited by US patents |", "| --- | --- | --- | --- |"]
        for row in result["most_cited"]:
            title = (row["title"] or "").replace("|", "/")
            out.append("| %s | %s | %s | %s |" % (link(row["patent_id"]), title[:90], row["granted"],
                                                  row["cited_by_us_patents"]))
    out += ["", "## CPC groups with one patent in the set (counts only)", ""]
    if result["cpc_groups_with_one_patent"]:
        out.append("%s groups in all; showing up to %s: %s" % (
            result["cpc_groups_with_one_patent_total"], len(result["cpc_groups_with_one_patent"]),
            ", ".join(result["cpc_groups_with_one_patent"])))
    else:
        out.append("None.")
    out += ["", "Counts describe this set only: US granted patents matched by the query, by grant date. "
                "Assignee names are as recorded: PatentsView name clusters for grants in the PatentsView release, "
                "which can differ from the names printed on a grant. Grants after 2025-12-30 carry names as printed, "
                "so one company can appear under several spellings and its count is split between them."]
    return "\n".join(out) + "\n"


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Tally saved PatentRef search results into landscape tables.")
    parser.add_argument("files", nargs="+", help="JSON files written by patentref.py search --save")
    parser.add_argument("--top", type=int, default=15, help="rows per table (default 15)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    args = parser.parse_args(argv)
    try:
        patents, queries, versions = load_sets(args.files)
    except (OSError, ValueError) as err:
        sys.stderr.write("tally: cannot read input: %s\n" % err)
        return 2
    if not patents:
        sys.stderr.write("tally: no patents in the input\n")
        return 1
    result = tally(patents, args.top)
    if args.json:
        sys.stdout.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    else:
        sys.stdout.write(to_markdown(result, queries, versions))
    return 0


if __name__ == "__main__":
    sys.exit(main())
