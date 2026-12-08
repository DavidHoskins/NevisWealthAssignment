---
date: "2026-12-08"
type: validation
ticket: "0061"
---

# 0061: Quick start guide (validation)

Every command run for ticket 0061, with its full output and exit code, in
order. They ran in WSL Ubuntu, in the lane A worktree
(`/mnt/f/Nevis-lanes/lane-a`) on branch `ticket/0061-quick-start-guide`
from `f3c7989`. No stack was used: Docker ran only one-off `tools`
containers and `make check`. `$C` is the epic's check folder in the
session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks`),
mounted read-only at `/checks`.

## 1. Baseline: the draft `ste_check.py` on the current README

The draft finds 21 blocking findings in `README.md` (12 `LENGTH`, 9
`CONTRACTION`). Each is a real long sentence or contraction; none is a
false positive. 0063 deals with them.

```text
$ git log -1 --oneline && git branch --show-current && git status --short
f3c7989 Merge epic 0060 tickets and plans
ticket/0061-quick-start-guide
(exit 0)

$ docker compose run --rm -v "$C:/checks:ro" tools python /checks/ste_check.py README.md
README.md: ING [matching] Documents are summarised on upload by a local LLM (Ollama), and search combines keyword and semantic matching.
README.md: PASSIVE [are summarised] Documents are summarised on upload by a local LLM (Ollama), and search combines keyword and semantic matching.
README.md: PASSIVE [is summarised] Add a document to a client; it is summarised on upload
README.md: LENGTH [descriptive 41>25] Upload: validate → check the client exists → Ollama writes a 2–3 sentence summary, then a "uses" line ("proof of payment, proof of address, …") → save through t
README.md: ING [meaning] Documents: keywords (BM25) plus meaning (a chunk's cosine similarity, above a threshold).
README.md: ING [Reasoning] Reasoning: the design, the ADRs.
README.md: ING [meaning] Names and emails need exact and fuzzy words; documents need meaning
README.md: CONTRACTION [doesn't] MiniLM is small and general: it doesn't know what documents are used for. bge-m3 lost the evaluation (ADR-0010, withdrawn)
README.md: PASSIVE [are used] MiniLM is small and general: it doesn't know what documents are used for. bge-m3 lost the evaluation (ADR-0010, withdrawn)
README.md: LENGTH [descriptive 30>25] Log redaction; a startup check that creates what's missing and stops on a mismatch; body and content limits; problem+json errors; request IDs; CODE; the uses li
README.md: CONTRACTION [what's] Log redaction; a startup check that creates what's missing and stops on a mismatch; body and content limits; problem+json errors; request IDs; CODE; the uses li
README.md: CONTRACTION [can't] Not there: no CODE, update or delete endpoints, so a document's CODE can't be read back after the upload; no pagination.
README.md: LENGTH [descriptive 39>25] You need Docker with Compose 2.24.4 or later and GNU make, on Linux (tested on WSL Ubuntu); about 4.5 GB of images (about 7 GB on disk), about 6 GB of Docker me
README.md: ING [including] The first start takes a few minutes, including a ~1 GB model download.
README.md: PASSIVE [is redeployed] CODE stops the stack and keeps the data; a later CODE also waits until the embedding model is redeployed (how).
README.md: CONTRACTION [don't] Business endpoints need CODE; CODE, CODE and CODE don't.
README.md: LENGTH [descriptive 27>25] The email is stored as sent but unique in any case: after CODE, this request, or one with CODE, gets CODE CODE, with no email or ID.
README.md: PASSIVE [is stored] The email is stored as sent but unique in any case: after CODE, this request, or one with CODE, gets CODE CODE, with no email or ID.
README.md: LENGTH [descriptive 40>25] The summary is made during the request, so an upload takes seconds: about 5–8 s for a one-page bill, up to about 50 s at the full context, plus any wait behind 
README.md: PASSIVE [are embedded] The uses line's phrases (up to 5) are embedded but never returned.
README.md: CONTRACTION [isn't] A client ID that isn't a known client, or isn't a lowercase UUID with hyphens, gets CODE CODE.
README.md: CONTRACTION [isn't] A client ID that isn't a known client, or isn't a lowercase UUID with hyphens, gets CODE CODE.
README.md: PASSIVE [is stored] If a model call fails, nothing is stored (statuses, limits).
README.md: ING [meaning] Documents found by keywords or by meaning are returned.
README.md: PASSIVE [are returned] Documents found by keywords or by meaning are returned.
README.md: LENGTH [descriptive 39>25] Keywords: the title or the content holds the query's words, not counting stopwords such as "in": all of them for a query of one or two words, three quarters (ro
README.md: ING [counting] Keywords: the title or the content holds the query's words, not counting stopwords such as "in": all of them for a query of one or two words, three quarters (ro
README.md: LENGTH [descriptive 49>25] Meaning: one of its chunks (its title and content in pieces, plus one per uses phrase) reaches a cosine similarity of CODE (0.56) with CODE; the threshold appli
README.md: ING [Meaning] Meaning: one of its chunks (its title and content in pieces, plus one per uses phrase) reaches a cosine similarity of CODE (0.56) with CODE; the threshold appli
README.md: PASSIVE [was tuned] Meaning: one of its chunks (its title and content in pieces, plus one per uses phrase) reaches a cosine similarity of CODE (0.56) with CODE; the threshold appli
README.md: ING [meaning] To rank the documents, the two scores are normalised and combined, 0.3 keywords and 0.7 meaning.
README.md: PASSIVE [are normalised] To rank the documents, the two scores are normalised and combined, 0.3 keywords and 0.7 meaning.
README.md: LENGTH [descriptive 31>25] Up to CODE (10) clients and CODE (10) documents are merged by reciprocal rank fusion (CODE, 60): the two lists alternate, a client first on a tie, cut to CODE (
README.md: PASSIVE [are merged] Up to CODE (10) clients and CODE (10) documents are merged by reciprocal rank fusion (CODE, 60): the two lists alternate, a client first on a tie, cut to CODE (
README.md: LENGTH [descriptive 30>25] Mary matches on her description's words, the bill by meaning (it never says "utility"); CODE finds John Doe by his email's domain (all four searches, on the dat
README.md: ING [meaning] Mary matches on her description's words, the bill by meaning (it never says "utility"); CODE finds John Doe by his email's domain (all four searches, on the dat
README.md: ING [echoing] Every error is CODE (RFC 9457): CODE (CODE), CODE (the RFC 9110 phrase), CODE and CODE, never echoing submitted values (details).
README.md: CONTRACTION [isn't] The body isn't valid JSON
README.md: CONTRACTION [isn't] The body's CODE is missing or isn't CODE (or CODE)
README.md: CONTRACTION [isn't] The brief's "address proof" example isn't met reliably.
README.md: LENGTH [descriptive 36>25] The uses line finds the bill only when CODE names the use (about 0.95; otherwise usually under 0.35): 4 times in 10 in a first probe, 6 of 6 and 2 of 3 in two e
README.md: LENGTH [descriptive 43>25] Dense content (digits, CJK, emoji) can exceed the summary's 8192-token context (CODE, nothing stored), and near the content cap about 40% of it is folded into t
README.md: ING [meaning] Dense content (digits, CJK, emoji) can exceed the summary's 8192-token context (CODE, nothing stored), and near the content cap about 40% of it is folded into t
README.md: PASSIVE [is folded] Dense content (digits, CJK, emoji) can exceed the summary's 8192-token context (CODE, nothing stored), and near the content cap about 40% of it is folded into t
README.md: PASSIVE [be stored] A save that timed out may still be stored; a retry can store it twice.
README.md: LENGTH [descriptive 30>25] Better semantic matching: a stronger embedding model (bge-m3 lost on our evaluation); query-time expansion with the LLM; a cross-encoder re-rank on a larger mod
README.md: ING [matching] Better semantic matching: a stronger embedding model (bge-m3 lost on our evaluation); query-time expansion with the LLM; a cross-encoder re-rank on a larger mod
README.md: CONTRACTION 9, ING 13, LENGTH 12, PASSIVE 13
blocking findings (LENGTH, CONTRACTION): 21

(exit 1)
```

## 2. Tuning the check scripts

The drafts stay next to the tuned scripts as `ste_check.draft.py` and
`link_check.draft.py`. Changes:

- `ste_check.py`: contractions with a curly apostrophe (`’`) are found;
  `PASSIVE` skips words that only end like a participle (`open`, `then`,
  `between`, …); `ING` allows the nouns `meaning`, `reasoning` and
  `warning` (the terms grep still catches "by meaning"); seven more
  imperative verbs (`call`, `click`, `enter`, `follow`, `reset`, `seed`,
  `skip`) get the procedural limit of 20 words.
- `link_check.py`: links inside inline code are not checked; a link that
  resolves outside the repository is reported as broken instead of a
  crash; `pending.txt` takes `#` comment lines; a pending link is labelled
  `pending (link contract)`, because a lane's own later file (here
  `docs/api.md`, from 0063) is pending too.
- `pending.txt` (new): every target of the epic's link contract, both
  lanes, plus the two new files without an anchor.

The fixture shows each change: the draft reports three false passives and
misses `doesn’t`; the draft link check crashes on the link out of `/app`.
On `README.md`, the tuned STE check gives the same 21 blocking findings
(`ING` 13 → 5, the `meaning` and `Reasoning` hits gone), and the tuned
link check finds 0 broken links. The `tail` in the README run hides the
script's exit code; the blocking count (21) is in its output.

```text
$ diff $C/ste_check.draft.py $C/ste_check.py
13a14
>     "call", "click", "enter", "follow", "reset", "seed", "skip",
17c18
<     r"\b[A-Za-z]+n't\b|\b(?:it|that|there|here|what|who|let)'s\b|\b[A-Za-z]+'(?:re|ve|ll|d|m)\b",
---
>     r"\b[A-Za-z]+n['’]t\b|\b(?:it|that|there|here|what|who|let)['’]s\b|\b[A-Za-z]+['’](?:re|ve|ll|d|m)\b",
25c26
<     "pending", "missing",
---
>     "pending", "missing", "meaning", "reasoning", "warning",
33c34,35
< PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", re.IGNORECASE)
---
> PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?(\w+(?:ed|en))\b", re.IGNORECASE)
> NOT_PARTICIPLE = {"open", "often", "even", "then", "when", "between", "seven", "ten", "need", "red", "speed"}
108a111,112
>                 if match.group(1).lower() in NOT_PARTICIPLE:
>                     continue
(exit 1)

$ cat $L/fx/tuning.md
# Tuning fixture

The port is open and the key is then read. It doesn’t start. Swagger is between the two.

Run `[not a link](nowhere.md)` here and see [the README](../README.md).

Enter the key in the box and click the button to send it to the API.
(exit 0)

$ docker compose run --rm -v "$C:/checks:ro" -v "$L/fx:/fx:ro" tools python /checks/ste_check.draft.py /fx/tuning.md
/fx/tuning.md: PASSIVE [is open] The port is open and the key is then read.
/fx/tuning.md: PASSIVE [is then] The port is open and the key is then read.
/fx/tuning.md: PASSIVE [is between] Swagger is between the two.
/fx/tuning.md: PASSIVE 3
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -v "$C:/checks:ro" -v "$L/fx:/fx:ro" tools python /checks/ste_check.py /fx/tuning.md
/fx/tuning.md: CONTRACTION [doesn’t] It doesn’t start.
/fx/tuning.md: CONTRACTION 1
blocking findings (LENGTH, CONTRACTION): 1

(exit 1)

$ docker compose run --rm -v "$C:/checks:ro" -v "$L/fx:/fx:ro" tools python /checks/link_check.draft.py /fx/tuning.md
Traceback (most recent call last):
  File "/checks/link_check.draft.py", line 73, in <module>
    sys.exit(main())
             ^^^^^^
  File "/checks/link_check.draft.py", line 58, in main
    key = f"{resolved.relative_to(Path.cwd().resolve())}#{anchor}" if anchor else str(resolved.relative_to(Path.cwd().resolve()))
                                                                                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/pathlib.py", line 682, in relative_to
    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")
ValueError: '/fx/nowhere.md' is not in the subpath of '/app'

(exit 1)

$ docker compose run --rm -v "$C:/checks:ro" -v "$L/fx:/fx:ro" tools python /checks/link_check.py /fx/tuning.md
BROKEN: /fx/tuning.md:5 -> ../README.md
links checked: 1, broken: 1, pending: 0

(exit 1)

$ docker compose run --rm -v "$C:/checks:ro" tools python /checks/ste_check.py README.md | tail -n 2

README.md: CONTRACTION 9, ING 5, LENGTH 12, PASSIVE 13
blocking findings (LENGTH, CONTRACTION): 21
(exit 0)

$ docker compose run --rm -v "$C:/checks:ro" tools python /checks/link_check.py --pending=/checks/pending.txt README.md
ok: README.md:9 -> #clients
ok: README.md:10 -> #documents
ok: README.md:11 -> #search
ok: README.md:48 -> meta/research/2026-12-01-search-api-architecture.md
ok: README.md:48 -> meta/decisions/
ok: README.md:52 -> meta/decisions/ADR-0001-python-fastapi-stack.md
ok: README.md:53 -> meta/decisions/ADR-0007-opensearch-single-store.md
ok: README.md:53 -> meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: README.md:54 -> meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: README.md:55 -> meta/decisions/ADR-0004-local-embedding-model.md
ok: README.md:55 -> meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: README.md:56 -> meta/decisions/ADR-0005-unified-search-response.md
ok: README.md:57 -> meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: README.md:58 -> meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: README.md:59 -> meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: README.md:90 -> docs/examples.md
ok: README.md:93 -> docs/operations.md#health
ok: README.md:104 -> docs/configuration.md#authentication
ok: README.md:124 -> docs/operations.md#logs
ok: README.md:147 -> #errors
ok: README.md:148 -> docs/configuration.md#document-limits
ok: README.md:169 -> docs/evaluation.md#the-similarity-threshold
ok: README.md:192 -> docs/examples.md
ok: README.md:198 -> docs/operations.md#errors-in-detail
ok: README.md:203 -> #authentication
ok: README.md:216 -> docs/operations.md#health
ok: README.md:229 -> docs/evaluation.md#the-similarity-threshold
ok: README.md:248 -> docs/configuration.md
ok: README.md:249 -> docs/operations.md
ok: README.md:250 -> docs/evaluation.md
ok: README.md:250 -> docs/development.md
ok: README.md:250 -> docs/examples.md
links checked: 32, broken: 0, pending: 0
(exit 0)
```

`$L` is the lane's scratch folder
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l61`).
The last change to `link_check.py` (the `pending` label) came after this
run; its final diff is in section 4.

### Final source: `ste_check.py`

```python
import re
import sys
from pathlib import Path

DESCRIPTIVE_MAX = 25
PROCEDURAL_MAX = 20

IMPERATIVES = {
    "add", "check", "copy", "create", "delete", "do", "find", "get", "give", "keep",
    "list", "make", "move", "open", "paste", "press", "print", "put", "read", "remove",
    "run", "see", "send", "set", "show", "start", "stop", "type", "upload", "use",
    "wait", "write", "change", "clone", "export", "install", "raise", "restore",
    "search", "try", "go", "look", "load", "replace", "edit", "select",
    "call", "click", "enter", "follow", "reset", "seed", "skip",
}

CONTRACTION = re.compile(
    r"\b[A-Za-z]+n['’]t\b|\b(?:it|that|there|here|what|who|let)['’]s\b|\b[A-Za-z]+['’](?:re|ve|ll|d|m)\b",
    re.IGNORECASE,
)
ING = re.compile(r"\b[A-Za-z]{3,}ing\b")
ING_ALLOW = {
    "string", "during", "thing", "nothing", "something", "anything", "everything",
    "bring", "spring", "ring", "king", "sing", "wing", "ping",
    "embedding", "chunking", "logging", "ranking", "mapping", "setting", "settings",
    "pending", "missing", "meaning", "reasoning", "warning",
}
PHRASAL = re.compile(
    r"\b(?:set|turn|find|carry|look|point|pick|bring|come|end|figure|give|go|"
    r"make|put|shut|sort|take|fill|break|back|clean|spin|start|wind|log)\s+"
    r"(?:up|down|out|off|on|over|in|into|back|away|through|at)\b",
    re.IGNORECASE,
)
PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?(\w+(?:ed|en))\b", re.IGNORECASE)
NOT_PARTICIPLE = {"open", "often", "even", "then", "when", "between", "seven", "ten", "need", "red", "speed"}

FENCE = re.compile(r"^\s*```")
LIST_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z`\"(*\[])")


def blocks(text: str):
    in_code = False
    para: list[str] = []
    kind = "text"
    for raw in text.splitlines():
        if FENCE.match(raw):
            in_code = not in_code
            continue
        if in_code or raw.startswith("    ") and not para:
            continue
        if raw.startswith("#") or raw.startswith("|---") or raw.strip() == "---":
            continue
        if raw.startswith("|"):
            if para:
                yield kind, " ".join(para)
                para = []
            for cell in raw.strip("|").split("|"):
                if cell.strip():
                    yield "cell", cell.strip()
            continue
        if not raw.strip() or LIST_ITEM.match(raw):
            if para:
                yield kind, " ".join(para)
                para = []
            kind = "list" if LIST_ITEM.match(raw) else "text"
            raw = LIST_ITEM.sub("", raw)
            if not raw.strip():
                continue
        para.append(raw.strip())
    if para:
        yield kind, " ".join(para)


def clean(sentence: str) -> str:
    sentence = re.sub(r"`[^`]*`", "CODE", sentence)
    sentence = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", sentence)
    sentence = re.sub(r"https?://\S+", "URL", sentence)
    return sentence.replace("**", "")


def words(sentence: str) -> int:
    return len([w for w in re.split(r"\s+", sentence) if re.search(r"\w", w)])


def check(path: Path):
    findings = []
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        text = text.split("\n---\n", 1)[-1]
    for kind, block in blocks(text):
        for sentence in SENTENCE_END.split(clean(block)):
            sentence = sentence.strip()
            if not sentence:
                continue
            first = re.sub(r"^\W+", "", sentence).split(" ", 1)[0].lower()
            procedural = first in IMPERATIVES
            limit = PROCEDURAL_MAX if procedural else DESCRIPTIVE_MAX
            n = words(sentence)
            if n > limit:
                label = "procedural" if procedural else "descriptive"
                findings.append(("LENGTH", f"{label} {n}>{limit}", sentence))
            for match in CONTRACTION.finditer(sentence):
                findings.append(("CONTRACTION", match.group(0), sentence))
            for match in ING.finditer(sentence):
                if match.group(0).lower() not in ING_ALLOW and match.group(0) != "CODE":
                    findings.append(("ING", match.group(0), sentence))
            for match in PHRASAL.finditer(sentence):
                findings.append(("PHRASAL", match.group(0), sentence))
            for match in PASSIVE.finditer(sentence):
                if match.group(1).lower() in NOT_PARTICIPLE:
                    continue
                findings.append(("PASSIVE", match.group(0), sentence))
    return findings


def main() -> int:
    blocking = 0
    for name in sys.argv[1:]:
        findings = check(Path(name))
        counts: dict[str, int] = {}
        for rule, detail, sentence in findings:
            counts[rule] = counts.get(rule, 0) + 1
            print(f"{name}: {rule} [{detail}] {sentence[:160]}")
        print(f"{name}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) if counts else f"{name}: clean")
        blocking += counts.get("LENGTH", 0) + counts.get("CONTRACTION", 0)
    print(f"blocking findings (LENGTH, CONTRACTION): {blocking}")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
```

### Final source: `link_check.py`

```python
import re
import sys
from pathlib import Path

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*```")


def slug(heading: str) -> str:
    text = re.sub(r"`", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    found: set[str] = set()
    seen: dict[str, int] = {}
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            in_code = not in_code
            continue
        if not in_code and line.startswith("#"):
            base = slug(line.lstrip("#"))
            count = seen.get(base, 0)
            found.add(base if count == 0 else f"{base}-{count}")
            seen[base] = count + 1
    return found


def links(path: Path):
    in_code = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        for match in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
            yield number, match.group(1)


def main() -> int:
    args = sys.argv[1:]
    pending: set[str] = set()
    if args and args[0].startswith("--pending="):
        lines = Path(args[0].split("=", 1)[1]).read_text(encoding="utf-8").splitlines()
        pending = {p.strip() for p in lines if p.strip() and not p.startswith("#")}
        args = args[1:]
    checked = broken = waiting = 0
    for name in args:
        source = Path(name)
        for number, target in links(source):
            if re.match(r"^[a-z]+:", target):
                continue
            checked += 1
            file_part, _, anchor = target.partition("#")
            resolved = (source.parent / file_part).resolve() if file_part else source.resolve()
            root = Path.cwd().resolve()
            relative = str(resolved.relative_to(root)) if resolved.is_relative_to(root) else str(resolved)
            key = f"{relative}#{anchor}" if anchor else relative
            ok = resolved.exists() and (not anchor or resolved.is_dir() or anchor in anchors(resolved))
            if ok:
                print(f"ok: {name}:{number} -> {target}")
            elif key in pending:
                waiting += 1
                print(f"pending (link contract): {name}:{number} -> {target}")
            else:
                broken += 1
                print(f"BROKEN: {name}:{number} -> {target}")
    print(f"links checked: {checked}, broken: {broken}, pending: {waiting}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
```

### `pending.txt`

```text
# Epic 0060 link contract. Paths from the repository root.
# Lane A
QUICKSTART.md
QUICKSTART.md#where-to-look-in-the-code
README.md#how-it-works
docs/api.md
docs/api.md#authentication
docs/api.md#clients
docs/api.md#documents
docs/api.md#search
docs/api.md#errors
docs/api.md#health
# Lane B
docs/operations.md#developer-workflow
docs/operations.md#running-the-stack
docs/operations.md#health
docs/operations.md#startup-check
docs/operations.md#logs
docs/operations.md#errors-in-detail
docs/configuration.md#authentication
docs/configuration.md#document-limits
docs/configuration.md#the-uses-line
docs/evaluation.md#the-similarity-threshold
docs/examples.md
docs/trade-offs-and-next-steps.md
docs/trade-offs-and-next-steps.md#trade-offs
docs/trade-offs-and-next-steps.md#evaluation-evidence
docs/trade-offs-and-next-steps.md#known-limitations
docs/trade-offs-and-next-steps.md#next-steps
docs/trade-offs-and-next-steps.md#deployment
```

## 3. Fact check

Each command and figure in `QUICKSTART.md`, with its source. "Run" means
a command below shows it without a stack; "0066" means only a run on the
stack can show it.

| `QUICKSTART.md` | Source | How it was checked |
|---|---|---|
| Requirements: Compose 2.24.4, GNU make, Linux, WSL Ubuntu | `README.md:81-83`, `docs/operations.md:5-7` | Read |
| 4.5 GB of images, 7 GB on disk, 6 GB of Docker memory | `docs/operations.md:64-65` | Run (grep) |
| `vm.max_map_count` 262144, `cat /proc/sys/vm/max_map_count` | `docs/operations.md:67-69` | Run (grep) |
| First start a few minutes; about 1 GB of models | `README.md:83-84`; `docs/operations.md:137` (90 MB), `:183` (986 MB) | Run (grep) |
| 1: `make up` creates `.env` if missing, builds the API image, starts, returns when healthy | `Makefile:44-51` (`up: .env`, `build api`, `up -d --wait`) | Run (grep); 0057 §1 output |
| 2: `make seed`, three clients and four documents | `Makefile:5,59-60`; `data/seed.json` | Run (count in `tools`); 0057 §2 output |
| 2: a second run stops with `409` | `scripts/seed.py:16-18`; 0057 §6 (`Client John Doe: 409. …`, exit 1) | Run (grep); recorded |
| 3: `KEY=$(grep '^API_KEYS=' .env \| cut -d= -f2 \| cut -d, -f1)` | `Makefile:46` writes `API_KEYS=<key>`; plan decision | Run: gives `abc123`, and `first` of two keys |
| 4: the `NevisWealth` curl and its response | 0057 §3 and §8 (same response) | Recorded output, verbatim |
| 5: Swagger at `/docs`, **Authorize**, the key | `docker-compose.yml:22`; `app/api/dependencies.py:15` (`APIKeyHeader`, scheme `ApiKey`) | Run (grep); the **Value**, **Close**, **Try it out** and **Execute** labels are Swagger UI's: 0066 |
| 6: client body (`first_name`, `last_name`, `email`) | `app/schemas/clients.py:87-94` | Run: `ClientCreate` accepts it |
| 6: ID from the response with `grep -o` and `cut` | API JSON is compact (0057 §4 upload response) | Run on the recorded 0057 upload response: gives its `id` |
| 6: document body (`title`, `content`) | `app/schemas/documents.py:43-56` | Run: the `DocumentCreate` model accepts it |
| 6: `201`, the fields of each response, "some seconds" | `app/schemas/clients.py:97-105`, `documents.py:63-71`; `README.md:142-143` (5–8 s for a one-page bill) | Read; the real responses: 0066 |
| 6: `pension transfer` finds the new document | `README.md:161-164` (keywords: both words of a two-word query in the title) | Read; 0066 |
| 7: `make check` (lint, type check, unit and component tests) | `Makefile:93-94` | Run (`make check` in section 4) |
| 7: `make test-integration`, `nevis-test`, removed after, the dev stack unchanged, summary model kept | `Makefile:87-91`; `docs/operations.md:26` | Run (grep) |
| 7: `NevisWealth` and `address proof` in `test_search.py` | `tests/integration/test_search.py:115,125,133` | Run (grep) |
| 8: `make down` keeps data; next `make up` waits for the embedding model | `Makefile:53-54`; `docs/operations.md:82-86`; 0059 §4.1 | Run (grep); recorded |
| 8: `make clean` deletes data and both models | `Makefile:56-57` (`down -v`); `docker-compose.yml:75-77` | Run (grep) |
| Without make: `[ -f .env ] \|\| cp .env.example .env` | plan decision (0057 minor) | Run: keeps an existing `.env`, copies when missing |
| Without make: `docker compose up -d --wait`, the seed command | 0057 §6 (both run); `Makefile:5,60` | Run (grep); recorded |
| Without make: key `replace-with-a-random-key` | `.env.example:1` | Run (grep) |
| Where to look in the code | `README.md:61-69` | Run (`ls -d`) |
| If something fails: `503` just after an OpenSearch restart, then `/health` `200` | 0059 §4.2 | Recorded |

```text
$ grep -nE '^(SEED_COMPOSE|\.env|up|down|clean|seed|check|test-integration):|^SEED_COMPOSE|sed "s/\^API_KEYS|docker compose (build api|up|down)|scripts.seed|pytest -m|TEST_COMPOSE\) (up|down)|docker volume create' Makefile
5:SEED_COMPOSE := docker compose -f docker-compose.yml -f docker-compose.seed.yml
44:.env:
46:		sed "s/^API_KEYS=.*/API_KEYS=$$key/" .env.example > .env
48:up: .env
49:	docker compose build api
50:	docker compose up -d --wait --force-recreate api
51:	docker compose up -d --wait
53:down:
54:	docker compose down
56:clean:
57:	docker compose down -v
59:seed: .env
60:	$(SEED_COMPOSE) run --rm tools python -m scripts.seed data/seed.json
82:	$(TOOLS) pytest -m unit
85:	$(TOOLS) pytest -m component
87:test-integration:
88:	docker volume create $(TEST_OLLAMA_VOLUME) >/dev/null
89:	$(TEST_COMPOSE) up -d --wait opensearch ollama && \
90:		$(TEST_COMPOSE) run --rm tools pytest -m integration; \
91:		status=$$?; $(TEST_COMPOSE) down -v; exit $$status
93:check: lint typecheck
94:	$(TOOLS) pytest -m "unit or component" --cov
100:	docker volume create $(TEST_OLLAMA_VOLUME) >/dev/null
(exit 0)

$ grep -nE 'required: false|SEED_API_URL' docker-compose.seed.yml; grep -nE '127.0.0.1:8000|^volumes:|opensearch-data:$|ollama-models:$' docker-compose.yml; grep -n '^API_KEYS=' .env.example
6:        required: false
8:      SEED_API_URL: http://api:8000
22:      - 127.0.0.1:8000:8000
32:      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]
75:volumes:
76:  opensearch-data:
77:  ollama-models:
1:API_KEYS=replace-with-a-random-key
(exit 0)

$ grep -nE 'APIKeyHeader\(' app/api/dependencies.py; grep -nE '409. The stack already holds' scripts/seed.py
15:API_KEY_HEADER = APIKeyHeader(name="X-API-Key", scheme_name="ApiKey", auto_error=False)
18:            f"{name}: 409. The stack already holds the seed data; "
(exit 0)

$ grep -nE '"NevisWealth"|address proof' tests/integration/test_search.py
115:    ["NevisWealth", "wealth", "nevisw", "neviswelth", "John Doe", "JOHN.Doe@NevisWealth.COM"],
125:    items = await search(http, "NevisWealth")
133:    items = await search(http, "address proof")
(exit 0)

$ ls -d app/search/queries.py app/search/rrf.py app/services/ app/repositories/ app/summarizer/ollama.py app/bootstrap/resources/ tests/integration/test_search.py tests/integration/test_client_mapping.py data/seed.json
app/bootstrap/resources/
app/repositories/
app/search/queries.py
app/search/rrf.py
app/services/
app/summarizer/ollama.py
data/seed.json
tests/integration/test_client_mapping.py
tests/integration/test_search.py
(exit 0)

$ grep -nE '4.5 GB|6 GB|262144|max_map_count|986 MB|90 MB|test-ollama-models|redeploy' docs/operations.md
26:| `make test-integration` | Integration tests against a separate stack (`nevis-test`), removed afterwards; the dev stack and its data aren't touched. Ollama's models are kept in the volume `nevis-test-ollama-models`, so the summary model (about 1 GB) is downloaded on the first run only |
35:The volume `nevis-test-ollama-models` isn't removed by the test teardown
38:nevis-test-ollama-models`; the next run creates it and downloads the
64:The first `make up` downloads about 4.5 GB of images (about 7 GB on disk).
65:The stack needs about 6 GB of Docker memory.
67:OpenSearch needs the host's `vm.max_map_count` to be at least 262144.
69:`cat /proc/sys/vm/max_map_count`.
84:`DEPLOYED` while ML Commons redeploys the model, and searches and uploads,
86:the redeploy instead, so once `make up` returns, they work.
137:   and deploys it if needed (about 40 s and a 90 MB download on first
148:   After an OpenSearch restart, ML Commons redeploys the model by itself;
150:   the redeploy steps if it doesn't happen in time.
183:   matches `:latest`. If the model is missing, it pulls it (986 MB, about
(exit 0)
```

The shell and schema checks ran in a one-off `tools` container, in `/tmp`
for the files they write:

```text
$ docker compose run --rm -T -v "$L:/l61:ro" tools bash /l61/p3-inner.sh
$ cd /app && python -c 'import json; d = json.load(open("data/seed.json")); print(len(d["clients"]), "clients,", sum(len(c.get("documents", [])) for c in d["clients"]), "documents")'
3 clients, 4 documents
(exit 0)

$ cd /tmp/k1 && sed 's/^API_KEYS=.*/API_KEYS=abc123/' /app/.env.example > .env && KEY=$(grep '^API_KEYS=' .env | cut -d= -f2 | cut -d, -f1) && echo "$KEY"
abc123
(exit 0)

$ cd /tmp/k2 && sed 's/^API_KEYS=.*/API_KEYS=first,second/' /app/.env.example > .env && KEY=$(grep '^API_KEYS=' .env | cut -d= -f2 | cut -d, -f1) && echo "$KEY"
first
(exit 0)

$ RESPONSE='{"id":"e2fe8b3a-c2f1-4437-9e79-9dee6d71aaf0","client_id":"d162f74c-06ca-4275-96f8-5eca47487bd0","title":"Electricity bill, March 2026"}'; CLIENT=$(echo "$RESPONSE" | grep -o '"id":"[^"]*"' | cut -d'"' -f4); echo "$CLIENT"
e2fe8b3a-c2f1-4437-9e79-9dee6d71aaf0
(exit 0)

$ cd /tmp/g1 && echo API_KEYS=mine > .env && cp /app/.env.example .env.example && [ -f .env ] || cp .env.example .env; cat /tmp/g1/.env
API_KEYS=mine
(exit 0)

$ cd /tmp/g2 && cp /app/.env.example .env.example && { [ -f .env ] || cp .env.example .env; } && head -n 1 .env
API_KEYS=replace-with-a-random-key
(exit 0)

$ cd /app && python -c 'from app.schemas.clients import ClientCreate; print(ClientCreate.model_validate_json("{\"first_name\": \"Tomasz\", \"last_name\": \"Nowak\", \"email\": \"tomasz.nowak@example.com\"}"))'
first_name='Tomasz' last_name='Nowak' email='tomasz.nowak@example.com' description=None social_links=[]
(exit 0)

$ cd /app && python -c 'from app.schemas.documents import document_create_model; M = document_create_model(20000); print(M.model_validate_json("{\"title\": \"Pension transfer note\", \"content\": \"Tomasz Nowak asks to move his workplace pension from Harbour Life to a self-invested personal pension. Transfer value 48,200 GBP. No exit fee.\"}"))'
title='Pension transfer note' content='Tomasz Nowak asks to move his workplace pension from Harbour Life to a self-invested personal pension. Transfer value 48,200 GBP. No exit fee.'
(exit 0)

(exit 0)
```

The recorded response used for the ID check is the start of the 0057 §4
upload response. 0057 records no `201` from `POST /clients`, but its `409`
and search bodies show the same compact JSON.

## 4. Checks on `QUICKSTART.md`

- `wc -l`: 97 (at most 100).
- STE: no finding of any kind, so no listed finding to read and no
  exception.
- Links: 0 broken; 3 pending, all in the link contract (`docs/api.md`
  from 0063, `docs/trade-offs-and-next-steps.md` and its `#deployment`
  from 0062).
- Ticket numbers and `meta/` paths: none (`grep` exit 1: no match).
- Terms: the one hit is the path `app/bootstrap/resources/`, code, which
  the terms table leaves as it is.

```text
$ wc -l QUICKSTART.md
97 QUICKSTART.md
(exit 0)

$ docker compose run --rm -v "$C:/checks:ro" tools python /checks/ste_check.py QUICKSTART.md
QUICKSTART.md: clean
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -v "$C:/checks:ro" tools python /checks/link_check.py --pending=/checks/pending.txt QUICKSTART.md
ok: QUICKSTART.md:3 -> README.md
pending (link contract): QUICKSTART.md:3 -> docs/api.md
pending (link contract): QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md
pending (link contract): QUICKSTART.md:3 -> docs/trade-offs-and-next-steps.md#deployment
ok: QUICKSTART.md:35 -> docs/examples.md
ok: QUICKSTART.md:45 -> docs/examples.md
ok: QUICKSTART.md:95 -> docs/operations.md#health
ok: QUICKSTART.md:95 -> docs/operations.md#startup-check
ok: QUICKSTART.md:95 -> docs/operations.md#logs
ok: QUICKSTART.md:97 -> #requirements
links checked: 10, broken: 0, pending: 3
(exit 0)

$ grep -nP '\b00[0-9]{2}\b' QUICKSTART.md | grep -v 'ADR-'; grep -nE 'meta/(tickets|plans|validations)' QUICKSTART.md
(exit 1)

$ grep -niE "\b(the app|the service|add|adds|added|register|ingest|lexical|full-text|by meaning|vector search|closeness|cut-off|cutoff|minimum score|the LLM|the model|uses expansion|environment|launch|bring up|spin up|shut down|wipe|bootstrap|token)\b" QUICKSTART.md
90:| `app/bootstrap/resources/` | The index mappings and the two pipelines |
(exit 0)

$ diff $C/link_check.draft.py $C/link_check.py
39c39
<         for match in LINK.finditer(line):
---
>         for match in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
47c47,48
<         pending = {p.strip() for p in Path(args[0].split("=", 1)[1]).read_text().splitlines() if p.strip()}
---
>         lines = Path(args[0].split("=", 1)[1]).read_text(encoding="utf-8").splitlines()
>         pending = {p.strip() for p in lines if p.strip() and not p.startswith("#")}
58c59,61
<             key = f"{resolved.relative_to(Path.cwd().resolve())}#{anchor}" if anchor else str(resolved.relative_to(Path.cwd().resolve()))
---
>             root = Path.cwd().resolve()
>             relative = str(resolved.relative_to(root)) if resolved.is_relative_to(root) else str(resolved)
>             key = f"{relative}#{anchor}" if anchor else relative
64c67
<                 print(f"pending (other lane): {name}:{number} -> {target}")
---
>                 print(f"pending (link contract): {name}:{number} -> {target}")
(exit 1)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1358 items / 82 deselected / 1276 selected

tests/component/test_app.py ........                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ............                              [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ...........................     [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 22%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 47%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 51%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ........................                       [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 86%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py .........                                        [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1570      0    276      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1276 passed, 82 deselected in 48.86s =====================
(exit 0)

$ git status --short
?? QUICKSTART.md
(exit 0)
```

## 5. Left for 0066 (fresh stack)

- Step 6: the real `201` responses for the new client and document, the
  `pension transfer` search, and the upload time.
- Step 5: the Swagger labels (**Value**, **Close**, **Try it out**,
  **Execute**).
- Steps 1-4, 7, 8 and "Without make" as written, after `make clean`.
