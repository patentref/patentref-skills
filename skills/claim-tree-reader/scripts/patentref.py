#!/usr/bin/env python3
"""PatentRef helper for agent skills.

Calls the PatentRef API (https://patentref.io), a PatentsView-compatible US
patent data API, with the Python standard library only.

Key: read from the environment variable PATENTREF_API_KEY and never printed.
A free key comes from https://patentref.io/api/v1/meta/signup/ (1,000 requests
a month, 45 a minute). The build facts at /api/v1/meta/ need no key.

Every request sends a User-Agent such as
"patentref-skill/prior-art-search/0.1.0 (+https://github.com/patentref/patentref-skills)"
so the operator can count requests that come from skills and can reach the
maintainers of a client that misbehaves. The skill name is the name of the
folder that holds this scripts/ folder.

Run "python3 patentref.py --help" for the commands. The API itself is
documented at https://patentref.io/llms.txt and https://patentref.io/openapi.json
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.0"
DEFAULT_BASE = "https://patentref.io"
SIGNUP_URL = "https://patentref.io/api/v1/meta/signup/"
REPO_URL = "https://github.com/patentref/patentref-skills"
RECORD_URL = "https://patentref.io/p/"
# The web server in front of the API accepts a GET request line of up to 8,190 bytes; the helper keeps its own within 4,094. similar sends its text in the address.
MAX_REQUEST_LINE = 4094

# Campaign codes for the sign-up link. PatentRef counts new keys per code and per week and stores
# nothing about the code with the account (see "source" in https://patentref.io/llms-full.txt).
SOURCE_CODES = {
    "prior-art-search": "skill-prior-art",
    "patent-landscape": "skill-landscape",
    "claim-tree-reader": "skill-claim-tree",
}

# Paths that answer without a key (and never count toward the allowance).
KEYLESS_PATHS = ("/api/v1/meta/", "/api/v1/meta/health/", "/api/v1/meta/status.json")

# The helper only calls documented paths under these prefixes.
ALLOWED_PREFIXES = (
    "/api/v1/patent/",
    "/api/v1/assignee/",
    "/api/v1/inventor/",
    "/api/v1/location/",
    "/api/v1/cpc_group/",
    "/api/v1/uspc_subclass/",
    "/api/v1/ipc/",
    "/api/v1/g_claim/",
    "/api/v1/g_brf_sum_text/",
    "/api/v1/g_detail_desc_text/",
    "/api/v1/g_draw_desc_text/",
    "/api/v1/lapse/",
    "/api/v1/status/",
    "/api/v1/structure/",
    "/api/v1/rules/",
    "/api/v1/meta/",
)

# Sortable fields of /api/v1/patent/ (the PatentSort schema of openapi.json).
SORTABLE_PATENT_FIELDS = (
    "patent_id",
    "patent_type",
    "patent_date",
    "patent_year",
    "patent_cpc_current_group_average_patent_processing_days",
    "withdrawn",
    "patent_detail_desc_length",
    "patent_earliest_application_date",
    "patent_num_foreign_documents_cited",
    "patent_num_times_cited_by_us_patents",
    "patent_num_total_documents_cited",
    "patent_num_us_applications_cited",
    "patent_num_us_patents_cited",
    "patent_processing_days",
    "patent_term_extension",
    "patent_uspc_current_mainclass_average_patent_processing_days",
    "wipo_kind",
)

DEFAULT_PATENT_FIELDS = ["patent_id", "patent_title", "patent_date", "assignees.assignee_organization"]
PATENT_TYPES = ("utility", "design", "plant", "reissue")
RULE_TOOLS = (
    "index",
    "rep_required",
    "fee_schedule",
    "route_windows",
    "pph_routes",
    "ai_use_statement_required",
    "grace_period",
    "changelog",
)
OFFICES = ("US", "EP", "CN", "JP", "KR", "AU", "PCT")
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


class HelperError(Exception):
    """A problem the person can fix, such as a missing key or a bad input. Exit code 2."""


class NetworkError(Exception):
    """The request did not reach the API. Exit code 3."""


class ApiError(Exception):
    """The API answered with an error status. Exit code 4."""

    def __init__(self, status, reason=None, code=None, body=None, retry_after=None):
        Exception.__init__(self, "HTTP %s" % status)
        self.status = status
        self.reason = reason or ""
        self.code = code or ""
        self.body = body or ""
        self.retry_after = retry_after

    def explain(self):
        detail = self.reason or self.body.strip()[:300]
        if self.status == 403:
            return ("403: the request carried no key, or a key the API does not accept. "
                    "Set PATENTREF_API_KEY to your PatentRef key. A free key: " + signup_url())
        if self.status == 404:
            return "404: not found. " + detail
        if self.status == 400:
            return "400 %s: %s" % (self.code or "ERR_Q", detail)
        if self.status == 413:
            return "413: the request body is over 64,000 bytes. Send fewer numbers per request."
        if self.status == 429:
            wait = (" Retry-After: %s s." % self.retry_after) if self.retry_after else ""
            return ("429: over a limit (45 requests a minute, the monthly allowance, or 1,000 keyed requests "
                    "a UTC day from one network address; the monthly count resets at the start of the next month, UTC)." + wait)
        if self.status in (301, 302, 303, 307, 308):
            return ("%s: the API answered with a redirect to another host. The helper does not follow it, "
                    "so the key never leaves the API host." % self.status)
        if self.status == 501:
            return "501: this data set is not served by the build in service. " + detail
        return "%s %s: %s" % (self.status, self.code, detail)


def skill_name(override=None):
    """Name of the skill folder that holds this script (used in the User-Agent)."""
    if override:
        name = override
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        name = os.path.basename(os.path.dirname(here)) if os.path.basename(here) == "scripts" else ""
    if not re.match(r"^[a-z0-9][a-z0-9-]{0,63}$", name or ""):
        name = "unknown-skill"
    return name


def user_agent(override=None):
    return "patentref-skill/%s/%s (+%s)" % (skill_name(override), VERSION, REPO_URL)


def signup_url(override=None):
    return SIGNUP_URL + "?utm_source=" + SOURCE_CODES.get(skill_name(override), "skill-other")


def api_base():
    base = os.environ.get("PATENTREF_BASE", "").strip() or DEFAULT_BASE
    return base.rstrip("/")


def api_key(base):
    key = os.environ.get("PATENTREF_API_KEY", "").strip()
    if not key:
        raise HelperError("No key. Set the environment variable PATENTREF_API_KEY to your PatentRef key. "
                          "A free key: " + signup_url())
    host = urllib.parse.urlsplit(base).hostname or ""
    if base != DEFAULT_BASE and (os.environ.get("PATENTREF_ALLOW_BASE_OVERRIDE") != "1"
                                 or host not in ("127.0.0.1", "localhost", "::1")):
        raise HelperError("PATENTREF_BASE is set to %s. The key is only sent to %s. Set "
                          "PATENTREF_ALLOW_BASE_OVERRIDE=1 to send it to a test server on this machine "
                          "(127.0.0.1 or localhost)." % (base, DEFAULT_BASE))
    return key


def normalize_patent_id(raw):
    """Return a patent number the way PatentsView prints it (10000000, D872010, RE31177, PP36776)."""
    text = re.sub(r"[\s,./-]", "", str(raw).upper())
    if text.startswith("US"):
        text = text[2:]
    if re.match(r"^(19|20)\d{9}([AB]\d)?$", text):
        raise HelperError("%s looks like a published application number. PatentRef serves granted "
                          "patents; pre-grant publications are not served yet." % raw)
    match = re.match(r"^(D|RE|PP|H|T)?0*(\d{1,8})(?:[ABCEHPS]\d?)?$", text)
    if not match:
        raise HelperError("Not a US patent number: %r" % raw)
    return (match.group(1) or "") + str(int(match.group(2)))


def split_ids(values):
    """Split pasted text into patent numbers; keeps "US 10,905,426 B2" together."""
    out = []
    for value in values or []:
        text = re.sub(r"(?i)\bUS\s+(?=[A-Z]{0,2}\d)", "US", value)
        text = re.sub(r"(\d)\s+([ABCEHPS]\d?)\b", r"\1\2", text)
        for piece in re.split(r"[\s;]+|,(?!\d{3}(?:\D|$))", text):
            if piece.strip():
                out.append(piece.strip())
    return out


def read_ids_file(path):
    with open(path, encoding="utf-8") as handle:
        return split_ids([handle.read()])


def unique(items):
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def log_line(method, path, meta):
    if os.environ.get("PATENTREF_QUIET") == "1":
        return
    parts = ["patentref:", method, path, str(meta.get("status"))]
    if meta.get("data_version"):
        parts.append("data_version=" + str(meta["data_version"]))
    if meta.get("text_data_version"):
        parts.append("text_data_version=" + str(meta["text_data_version"]))
    sys.stderr.write(" ".join(parts) + "\n")


def scrub(obj):
    """Drop key material an account endpoint may return (key_prefix, api_key, prefix)."""
    if isinstance(obj, dict):
        return dict((k, scrub(v)) for k, v in obj.items() if k not in ("key_prefix", "api_key", "prefix"))
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    return obj


class SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse a redirect to another scheme or host, so the key header never leaves the API host."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (old.scheme, old.netloc) != (new.scheme, new.netloc):
            return None
        return urllib.request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SameOriginRedirect)


def call(method, path, params=None, body=None, skill=None, dry_run=False):
    """Send one request to PatentRef and return (data, meta)."""
    if ".." in path or not path.startswith(ALLOWED_PREFIXES):
        raise HelperError("Path not allowed: %s (use a documented /api/v1/ path)" % path)
    base = api_base()
    url = base + path
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": user_agent(skill), "Accept": "application/json"}
    if path not in KEYLESS_PATHS:
        try:
            headers["X-Api-Key"] = api_key(base)
        except HelperError as err:
            if not dry_run:
                raise
            headers["X-Api-Key"] = "<missing: %s>" % err
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if dry_run:
        shown = dict(headers)
        if "X-Api-Key" in shown and not shown["X-Api-Key"].startswith("<missing"):
            shown["X-Api-Key"] = "<set, not shown>"
        return {"dry_run": True, "method": method, "url": url, "headers": shown, "body": body}, {}
    timeout = float(os.environ.get("PATENTREF_TIMEOUT", "60"))
    attempt = 0
    while True:
        attempt += 1
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with OPENER.open(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8", "replace")
                meta = {
                    "status": response.status,
                    "data_version": response.headers.get("X-Data-Version"),
                    "text_data_version": response.headers.get("X-Text-Data-Version"),
                }
                log_line(method, path, meta)
                if "json" in (response.headers.get("Content-Type") or ""):
                    return scrub(json.loads(raw)), meta
                return raw, meta
        except urllib.error.HTTPError as err:
            hdrs = err.headers if err.headers is not None else {}
            retry = hdrs.get("Retry-After")
            text = ""
            try:
                text = err.read().decode("utf-8", "replace")[:2000]
            except Exception:
                pass
            log_line(method, path, {"status": err.code, "data_version": hdrs.get("X-Data-Version")})
            if err.code == 429 and attempt < 2 and retry and retry.isdigit() and int(retry) <= 65:
                sys.stderr.write("patentref: 429, waiting %s s as Retry-After asks\n" % retry)
                time.sleep(int(retry) + 1)
                continue
            raise ApiError(err.code, hdrs.get("X-Status-Reason"), hdrs.get("X-Status-Reason-Code"), text, retry)
        except urllib.error.URLError as err:
            raise NetworkError("Could not reach %s: %s" % (base, err.reason))


def emit(obj, save=None, summary=None):
    text = json.dumps(obj, indent=2, ensure_ascii=False)
    if save:
        with open(save, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        sys.stdout.write("saved %s%s\n" % (save, (" (" + summary + ")") if summary else ""))
    else:
        sys.stdout.write(text + "\n")


def check_date(value, flag):
    if value and not DATE_RE.match(value):
        raise HelperError("%s takes YYYY, YYYY-MM or YYYY-MM-DD, not %r" % (flag, value))
    return value


def text_part(op, text, within):
    fields = {"title": ("patent_title",), "abstract": ("patent_abstract",),
              "both": ("patent_title", "patent_abstract")}[within]
    parts = [{op: {field: text}} for field in fields]
    return parts[0] if len(parts) == 1 else {"_or": parts}


def any_of(parts):
    return parts[0] if len(parts) == 1 else {"_or": parts}


def build_patent_query(args):
    parts = []
    for text in args.phrase or []:
        parts.append(text_part("_text_phrase", text, args.within))
    for text in args.all_words or []:
        parts.append(text_part("_text_all", text, args.within))
    for text in args.any_words or []:
        parts.append(text_part("_text_any", text, args.within))
    if args.cpc:
        parts.append({"cpc_current.cpc_group_id": args.cpc if len(args.cpc) > 1 else args.cpc[0]})
    if args.cpc_begins:
        parts.append(any_of([{"_begins": {"cpc_current.cpc_group_id": c}} for c in args.cpc_begins]))
    if args.assignee_begins:
        parts.append(any_of([{"_begins": {"assignees.assignee_organization": n}} for n in args.assignee_begins]))
    if args.ids:
        parts.append({"patent_id": unique([normalize_patent_id(x) for x in split_ids(args.ids)])})
    if args.since:
        parts.append({"_gte": {"patent_date": check_date(args.since, "--since")}})
    if args.until:
        parts.append({"_lte": {"patent_date": check_date(args.until, "--until")}})
    if args.type:
        parts.append({"patent_type": args.type})
    if not parts:
        raise HelperError("Give at least one search term or filter, for example --phrase or --cpc.")
    return parts[0] if len(parts) == 1 else {"_and": parts}


def build_sort(specs):
    sort, keys = [], []
    for spec in specs or []:
        field, _, order = spec.partition(":")
        order = order or "asc"
        if field not in SORTABLE_PATENT_FIELDS:
            raise HelperError("Cannot sort on %r. Sortable fields: %s" % (field, ", ".join(SORTABLE_PATENT_FIELDS)))
        if order not in ("asc", "desc"):
            raise HelperError("Sort order must be asc or desc, not %r" % order)
        sort.append({field: order})
        keys.append(field)
    if "patent_id" not in keys:
        sort.append({"patent_id": "asc"})
        keys.append("patent_id")
    return sort, keys


def build_fields(fields_csv, with_status, sort_keys):
    fields = [x.strip() for x in fields_csv.split(",") if x.strip()] if fields_csv else list(DEFAULT_PATENT_FIELDS)
    if with_status and "lapse" not in fields:
        fields.append("lapse")
    for key in sort_keys:
        if key not in fields:
            fields.append(key)
    return fields


def page_through(path, result_key, body, sort_keys, pages, max_records, skill, dry_run):
    """Follow the o.after cursor for up to `pages` pages."""
    records, total, meta, count = [], None, {}, 0
    size = body["o"].get("size", 100)
    while True:
        data, meta = call("POST", path, body=body, skill=skill, dry_run=dry_run)
        if dry_run:
            return data, None, meta, 0
        count += 1
        batch = data.get(result_key) or []
        total = data.get("total_hits")
        records.extend(batch)
        if not batch or count >= pages or len(batch) < size or (max_records and len(records) >= max_records):
            break
        last = batch[-1]
        body = dict(body)
        body["o"] = dict(body["o"])
        body["o"]["after"] = [last.get(k) for k in sort_keys]
    if max_records:
        records = records[:max_records]
    return records, total, meta, count


def record_url(pid):
    """The record page of a patent, in the form the docs give (with the trailing slash)."""
    return RECORD_URL + str(pid) + "/"


def add_record_links(records):
    for rec in records:
        if isinstance(rec, dict) and rec.get("patent_id"):
            rec["_record_page"] = record_url(rec["patent_id"])
    return records


def cmd_meta(args):
    data, _ = call("GET", "/api/v1/meta/", skill=args.skill, dry_run=args.dry_run)
    if args.raw or args.dry_run or not isinstance(data, dict):
        return emit(data, args.save)
    keep = ("service", "data_version", "as_of", "refreshed_at", "weekly_grants", "deferred",
            "rules_version", "attribution", "guide")
    return emit({k: data.get(k) for k in keep if k in data}, args.save)


def cmd_usage(args):
    data, _ = call("GET", "/api/v1/meta/usage/", skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def parse_params(pairs):
    out = []
    for pair in pairs or []:
        if "=" not in pair:
            raise HelperError("--param needs key=value, got %r" % pair)
        key, value = pair.split("=", 1)
        out.append((key, value))
    return out


def load_body(args):
    if args.body_file:
        try:
            with open(args.body_file, encoding="utf-8") as handle:
                return json.load(handle)
        except OSError as err:
            raise HelperError("Cannot read the body file %s: %s" % (args.body_file, err.strerror or err))
        except ValueError as err:
            raise HelperError("The body file %s does not hold JSON: %s" % (args.body_file, err))
    if args.body:
        try:
            return json.loads(args.body)
        except ValueError as err:
            raise HelperError("--body does not hold JSON: %s" % err)
    raise HelperError("post needs --body or --body-file")


def cmd_get(args):
    data, _ = call("GET", args.path, params=parse_params(args.param), skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_post(args):
    data, _ = call("POST", args.path, body=load_body(args), skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_search(args):
    sort, sort_keys = build_sort(args.sort)
    fields = build_fields(args.fields, args.with_status, sort_keys)
    size = max(1, min(int(args.size), 1000))
    body = {"q": build_patent_query(args), "f": fields, "s": sort, "o": {"size": size}}
    if args.include_withdrawn:
        body["o"]["exclude_withdrawn"] = False
    records, total, meta, pages = page_through("/api/v1/patent/", "patents", body, sort_keys,
                                               max(1, int(args.pages)), args.max_records, args.skill, args.dry_run)
    if args.dry_run:
        return emit(records)
    out = {
        "query": {"q": body["q"], "f": fields, "s": sort},
        "total_hits": total,
        "count": len(records),
        "pages": pages,
        "data_version": meta.get("data_version"),
        "patents": add_record_links(records),
    }
    emit(out, args.save, "total_hits %s, returned %s, requests %s" % (total, len(records), pages))


def cmd_claims_text(args):
    pid = normalize_patent_id(args.patent)
    body = {"q": {"patent_id": pid},
            "f": ["claim_sequence", "claim_number", "claim_dependent", "claim_text"],
            "s": [{"claim_sequence": "asc"}], "o": {"size": 1000}}
    data, meta = call("POST", "/api/v1/g_claim/", body=body, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_claim_search(args):
    parts = []
    for text in args.phrase or []:
        parts.append({"_text_phrase": {"claim_text": text}})
    for text in args.all_words or []:
        parts.append({"_text_all": {"claim_text": text}})
    for text in args.any_words or []:
        parts.append({"_text_any": {"claim_text": text}})
    if not parts:
        raise HelperError("claim-search needs --phrase, --all-words or --any-words")
    query = parts[0] if len(parts) == 1 else {"_and": parts}
    body = {"q": query, "f": ["patent_id", "claim_number", "claim_text"],
            "o": {"size": max(1, min(int(args.size), 1000))}}
    data, meta = call("POST", "/api/v1/g_claim/", body=body, skill=args.skill, dry_run=args.dry_run)
    if args.dry_run or not isinstance(data, dict):
        return emit(data, args.save)
    rows = data.get("g_claims") or []
    limit = int(args.text_chars)
    for row in rows:
        text = row.get("claim_text") or ""
        if limit and len(text) > limit:
            row["claim_text"] = text[:limit] + " [cut]"
        row["_record_page"] = record_url(row.get("patent_id"))
    out = {"query": query, "total_hits": data.get("total_hits"), "count": len(rows),
           "patents": unique([str(r.get("patent_id")) for r in rows]),
           "text_data_version": meta.get("text_data_version"), "g_claims": rows}
    emit(out, args.save, "total_hits %s, returned %s" % (data.get("total_hits"), len(rows)))


def cmd_similar(args):
    text = args.text
    if len(text) > 4000:
        sys.stderr.write("patentref: --text cut to 4000 characters\n")
        text = text[:4000]
    params = [("text", text), ("n", str(max(1, min(int(args.n), 20))))]
    if args.structured:
        params.append(("mode", "structured"))
    # Punctuation and non-ASCII text grow when percent-encoded; a request line over the server's limit
    # answers 400 "Request Line is too large" before the API reads it. Cut the text until the line fits.
    def line_bytes(t):
        q = [("text", t)] + params[1:]
        return len("GET /api/v1/lapse/similar?" + urllib.parse.urlencode(q) + " HTTP/1.1")
    cut = len(text)
    while line_bytes(text) > MAX_REQUEST_LINE - 32 and len(text) > 200:
        text = text[:int(len(text) * 0.95)]
    if len(text) < cut:
        sys.stderr.write("patentref: --text cut to %s characters so the request fits the helper's %s byte "
                         "request line\n" % (len(text), MAX_REQUEST_LINE))
        params[0] = ("text", text)
    data, _ = call("GET", "/api/v1/lapse/similar", params=params, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_status(args):
    pid = normalize_patent_id(args.patent)
    data, _ = call("GET", "/api/v1/lapse/status/%s/" % pid, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_status_many(args):
    raw = list(args.ids or [])
    ids = []
    if args.ids_file:
        ids.extend(read_ids_file(args.ids_file))
    ids.extend(split_ids(raw))
    ids = unique([normalize_patent_id(x) for x in ids])
    if not ids:
        raise HelperError("status-many needs --ids or --ids-file")
    if len(ids) > 1000:
        raise HelperError("status-many takes up to 1,000 numbers per run; got %s" % len(ids))
    body = {"q": {"patent_id": ids}, "f": ["patent_id", "patent_title", "patent_date", "lapse"],
            "o": {"size": 1000, "exclude_withdrawn": False}}
    data, meta = call("POST", "/api/v1/patent/", body=body, skill=args.skill, dry_run=args.dry_run)
    if args.dry_run or not isinstance(data, dict):
        return emit(data, args.save)
    found = data.get("patents") or []
    seen = set(str(r.get("patent_id")) for r in found)
    out = {"asked": len(ids), "found": len(found), "not_in_data": [i for i in ids if i not in seen],
           "data_version": meta.get("data_version"), "patents": add_record_links(found)}
    emit(out, args.save, "asked %s, found %s" % (len(ids), len(found)))


def cmd_brief(args):
    pid = normalize_patent_id(args.patent)
    tokens = max(300, min(int(args.max_tokens), 32000))
    data, _ = call("GET", "/api/v1/structure/brief/%s/" % pid, params=[("max_tokens", str(tokens))],
                   skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_tree(args):
    pid = normalize_patent_id(args.patent)
    data, _ = call("GET", "/api/v1/structure/claims/%s/" % pid, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_counts(args):
    pid = normalize_patent_id(args.patent)
    data, _ = call("GET", "/api/v1/structure/counts/%s/" % pid, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_citations(args):
    pid = normalize_patent_id(args.patent)
    query = {"citation_patent_id": pid} if args.forward else {"patent_id": pid}
    sort = [{"patent_id": "asc"}] if args.forward else [{"citation_sequence": "asc"}]
    body = {"q": query, "f": ["patent_id", "citation_patent_id", "citation_date", "citation_category"],
            "s": sort, "o": {"size": 1000}}
    data, _ = call("POST", "/api/v1/patent/us_patent_citation/", body=body, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_triage(args):
    body = {}
    ids = []
    if args.ids_file:
        ids.extend(read_ids_file(args.ids_file))
    ids.extend(split_ids(args.ids or []))
    if ids:
        body["patents"] = unique([normalize_patent_id(x) for x in ids])[:500]
    elif args.search:
        body["search"] = args.search
        body["limit"] = max(1, min(int(args.limit), 500))
    else:
        raise HelperError("triage needs --ids, --ids-file or --search")
    data, _ = call("POST", "/api/v1/structure/triage/", body=body, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_assignee(args):
    body = {"q": {"_begins": {"assignee_organization": args.begins}},
            "f": ["assignee_id", "assignee_organization", "raw_assignee_organization", "assignee_num_patents",
                  "assignee_last_seen_date", "assignee_years"],
            "s": [{"assignee_num_patents": "desc"}], "o": {"size": max(1, min(int(args.size), 100))}}
    data, _ = call("POST", "/api/v1/assignee/", body=body, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_cpc_title(args):
    group = args.group.strip().upper().replace("/", ":")
    if not re.match(r"^[A-Z0-9:]+$", group):
        raise HelperError("Not a CPC group id: %r (example: H01M10/0525)" % args.group)
    data, _ = call("GET", "/api/v1/cpc_group/%s/" % group,
                   params=[("f", json.dumps(["cpc_group_id", "cpc_group_title"]))],
                   skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_rules(args):
    if args.tool == "index":
        path, params = "/api/v1/rules/", []
    else:
        path, params = "/api/v1/rules/%s/" % args.tool, []
        if args.tool == "pph_routes":
            if not (args.from_office and args.to_office):
                raise HelperError("pph_routes needs --from-office and --to-office")
            params += [("from_office", args.from_office), ("to_office", args.to_office)]
        elif args.tool == "changelog":
            if args.since:
                params.append(("since", args.since))
        else:
            if not args.office:
                raise HelperError("%s needs --office (one of %s)" % (args.tool, ", ".join(OFFICES)))
            params.append(("office", args.office))
            if args.tool == "fee_schedule" and args.as_of:
                params.append(("as_of", check_date(args.as_of, "--as-of")))
            if args.tool == "rep_required" and args.act:
                params.append(("act", args.act))
    data, _ = call("GET", path, params=params, skill=args.skill, dry_run=args.dry_run)
    emit(data, args.save)


def cmd_record_url(args):
    sys.stdout.write(record_url(normalize_patent_id(args.patent)) + "\n")


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--save", help="write the JSON answer to this file and print a short line")
    common.add_argument("--raw", action="store_true", help="print the whole answer (meta prints a summary by default)")
    common.add_argument("--dry-run", action="store_true", help="print the request without sending it (the key is hidden)")
    common.add_argument("--skill", help=argparse.SUPPRESS)

    parser = argparse.ArgumentParser(
        prog="patentref.py",
        description="PatentRef API helper for agent skills. Key: PATENTREF_API_KEY. Free key: " + signup_url())
    parser.add_argument("--version", action="version", version="patentref.py " + VERSION)
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("meta", parents=[common], help="build facts: data version, as-of date, deferred data sets (no key)")
    p.set_defaults(func=cmd_meta)
    p = sub.add_parser("usage", parents=[common], help="this month's request count for the key (does not count)")
    p.set_defaults(func=cmd_usage)

    p = sub.add_parser("get", parents=[common], help="GET a documented /api/v1/ path")
    p.add_argument("path")
    p.add_argument("--param", action="append", help="key=value, repeatable; q, f, s and o take JSON")
    p.set_defaults(func=cmd_get)
    p = sub.add_parser("post", parents=[common], help="POST a JSON body to a documented /api/v1/ path")
    p.add_argument("path")
    p.add_argument("--body", help="JSON body")
    p.add_argument("--body-file", help="file holding the JSON body")
    p.set_defaults(func=cmd_post)

    p = sub.add_parser("search", parents=[common], help="search granted patents (/api/v1/patent/)")
    p.add_argument("--phrase", action="append", help="words in this order (repeatable)")
    p.add_argument("--all-words", action="append", help="all of these words (repeatable)")
    p.add_argument("--any-words", action="append", help="any of these words (repeatable)")
    p.add_argument("--within", choices=("title", "abstract", "both"), default="both",
                   help="where the text terms must match (default both: title or abstract)")
    p.add_argument("--cpc", action="append", help="exact CPC group id such as H01M10/0525 (repeatable, any of)")
    p.add_argument("--cpc-begins", action="append", help="CPC group prefix such as H01M10 (repeatable, any of)")
    p.add_argument("--assignee-begins", action="append", help="assignee organization prefix (repeatable, any of)")
    p.add_argument("--ids", action="append", help="patent numbers, comma or space separated")
    p.add_argument("--since", help="granted on or after YYYY, YYYY-MM or YYYY-MM-DD")
    p.add_argument("--until", help="granted on or before YYYY, YYYY-MM or YYYY-MM-DD")
    p.add_argument("--type", choices=PATENT_TYPES, help="patent type")
    p.add_argument("--fields", help="comma-separated field names (default: " + ",".join(DEFAULT_PATENT_FIELDS) + ")")
    p.add_argument("--with-status", action="store_true", help="add the lapse group (expiry and fee status)")
    p.add_argument("--sort", action="append", help="field:asc or field:desc (repeatable)")
    p.add_argument("--size", default=100, help="records per page, up to 1000 (default 100)")
    p.add_argument("--pages", default=1, help="pages to fetch with the cursor; each page is one request (default 1)")
    p.add_argument("--max-records", type=int, help="stop after this many records")
    p.add_argument("--include-withdrawn", action="store_true", help="include withdrawn patents")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("claims-text", parents=[common], help="the printed claims of one patent (/api/v1/g_claim/)")
    p.add_argument("patent")
    p.set_defaults(func=cmd_claims_text)
    p = sub.add_parser("claim-search", parents=[common], help="search claim text of granted patents")
    p.add_argument("--phrase", action="append")
    p.add_argument("--all-words", action="append")
    p.add_argument("--any-words", action="append")
    p.add_argument("--size", default=50, help="rows, up to 1000 (default 50)")
    p.add_argument("--text-chars", default=400, help="cut each claim text to this many characters (0 keeps all)")
    p.set_defaults(func=cmd_claim_search)

    p = sub.add_parser("similar", parents=[common], help="nearest patents to a text (/api/v1/lapse/similar)")
    p.add_argument("--text", required=True)
    p.add_argument("--n", default=20, help="1 to 20 (default 20)")
    p.add_argument("--structured", action="store_true", help="rank by shared claim terms (experimental)")
    p.set_defaults(func=cmd_similar)

    p = sub.add_parser("status", parents=[common], help="expiry and maintenance-fee status of one patent")
    p.add_argument("patent")
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("status-many", parents=[common], help="status of up to 1,000 patents in one request")
    p.add_argument("--ids", action="append", help="patent numbers, comma or space separated")
    p.add_argument("--ids-file", help="file with patent numbers")
    p.set_defaults(func=cmd_status_many)

    p = sub.add_parser("brief", parents=[common], help="a patent brief cut to a size budget")
    p.add_argument("patent")
    p.add_argument("--max-tokens", default=2000, help="300 to 32000 (default 2000)")
    p.set_defaults(func=cmd_brief)
    p = sub.add_parser("tree", parents=[common], help="the full claim tree of one patent")
    p.add_argument("patent")
    p.set_defaults(func=cmd_tree)
    p = sub.add_parser("counts", parents=[common], help="claim counts of one patent")
    p.add_argument("patent")
    p.set_defaults(func=cmd_counts)

    p = sub.add_parser("citations", parents=[common], help="US patents a patent cites, or with --forward the ones citing it")
    p.add_argument("patent")
    p.add_argument("--forward", action="store_true")
    p.set_defaults(func=cmd_citations)

    p = sub.add_parser("triage", parents=[common], help="claim parts and status for up to 500 patents in one request")
    p.add_argument("--ids", action="append")
    p.add_argument("--ids-file")
    p.add_argument("--search", help="words that must all be in one claim")
    p.add_argument("--limit", default=100, help="with --search: patents to take, up to 500")
    p.set_defaults(func=cmd_triage)

    p = sub.add_parser("assignee", parents=[common], help="assignee records whose organization name begins with a text")
    p.add_argument("--begins", required=True)
    p.add_argument("--size", default=10)
    p.set_defaults(func=cmd_assignee)
    p = sub.add_parser("cpc-title", parents=[common], help="title of a CPC group such as H01M10/0525")
    p.add_argument("group")
    p.set_defaults(func=cmd_cpc_title)

    p = sub.add_parser("rules", parents=[common], help="patent office rule rows with sources (/api/v1/rules/)")
    p.add_argument("tool", choices=RULE_TOOLS)
    p.add_argument("--office", choices=OFFICES)
    p.add_argument("--as-of", help="fee_schedule only: YYYY-MM-DD")
    p.add_argument("--act", help="rep_required only")
    p.add_argument("--from-office", choices=OFFICES)
    p.add_argument("--to-office", choices=OFFICES)
    p.add_argument("--since", help="changelog only: x.y.z or YYYY-MM-DD")
    p.set_defaults(func=cmd_rules)

    p = sub.add_parser("record-url", help="print the record page URL of a patent, with the trailing slash (no request)")
    p.add_argument("patent")
    p.set_defaults(func=cmd_record_url)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        args.func(args)
    except HelperError as err:
        sys.stderr.write("patentref: %s\n" % err)
        return 2
    except NetworkError as err:
        sys.stderr.write("patentref: %s\n" % err)
        return 3
    except ApiError as err:
        sys.stderr.write("patentref: %s\n" % err.explain())
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
