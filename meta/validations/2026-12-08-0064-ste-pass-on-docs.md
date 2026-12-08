---
date: "2026-12-08"
type: validation
ticket: "0064"
plan: meta/plans/2026-12-08-0064-ste-pass-on-docs.md
---

# 0064: STE Pass and Open Review Comments on `docs/`: validation

Documentation, plus one `Makefile` default and one `.gitignore` line.
No stack. All commands ran in WSL Ubuntu through script files, from
`/mnt/f/Nevis - Backend Home Assignment`, on `ticket/0064-ste-pass-on-docs`
at `74581e5` with the changes uncommitted. The checkers are lane A's
tuned `ste_check.py` and `link_check.py`, with `pending.txt` (epic 0060's
link contract), mounted read-only from the session scratchpad as
`/checks`. `CHECKS` below is
`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks`.

## Summary

| Check | Before | After |
|---|---|---|
| `ste_check.py`, five files: blocking (LENGTH, CONTRACTION) | 77 (LENGTH 46, CONTRACTION 31) | 0 |
| `ste_check.py`, five files: listed (ING, PASSIVE, PHRASAL) | ING 39, PASSIVE 49, PHRASAL 2 | ING 1, PASSIVE 2, PHRASAL 2 (all kept, reasons in section 4) |
| `ste_check.py`, `docs/trade-offs-and-next-steps.md` | not in scope before the fix | 0 blocking, ING 1 (kept) |
| `link_check.py`, five files and the trade-offs file | 19 links, 0 broken (five files) | 77 links, 0 broken, 5 pending (lane A contract) |
| Contract anchors (`grep -n '^#'`) | see section 1 | all kept; one new heading, `## Recorded runs` |
| Terms grep | n/a | 0 hits in prose (section 5.4) |
| `make -n eval` | writes to `meta/evaluation/0047/...` | writes to `meta/evaluation/local/...` |
| `make -n eval-report` | reports on `meta/evaluation/0047` | guard, then reports on `meta/evaluation/local` |
| `make eval-report` (no runs) | n/a (printed the 0047 runs) | message and exit 2 |
| `make eval-report EVAL_RESULTS=meta/evaluation/0050` | n/a | tables for the three 0050 runs, exit 0 |
| `make check` | n/a | exit 0, 1276 passed, 100% coverage |

## 1. Baseline (phase 1)

Script `baseline.sh`, run before any edit. The first line of its output
lost its `$` to a quoting slip in the script's `echo`; the command is
`git rev-parse --short HEAD`.

```

 git rev-parse --short HEAD
74581e5
(exit 0)

$ wc -l docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
  268 docs/operations.md
  156 docs/configuration.md
   36 docs/evaluation.md
   71 docs/examples.md
   26 docs/development.md
  557 total
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md: LENGTH [procedural 45>20] Create CODE if it is missing (as CODE), build the CODE image and start the stack, waiting until OpenSearch, Ollama and the api are healthy; the api is healthy o
docs/operations.md: ING [waiting] Create CODE if it is missing (as CODE), build the CODE image and start the stack, waiting until OpenSearch, Ollama and the api are healthy; the api is healthy o
docs/operations.md: ING [keeping] Stop the stack, keeping data
docs/operations.md: ING [running] Add the example clients and documents in CODE to the running stack; a second run stops with CODE until CODE
docs/operations.md: CONTRACTION [aren't] Integration tests against a separate stack (CODE), removed afterwards; the dev stack and its data aren't touched.
docs/operations.md: PASSIVE [is downloaded] Ollama's models are kept in the volume CODE, so the summary model (about 1 GB) is downloaded on the first run only
docs/operations.md: ING [changing] Regenerate CODE after changing CODE
docs/operations.md: CONTRACTION [isn't] The volume CODE isn't removed by the test teardown or by CODE.
docs/operations.md: ING [changing] Run CODE after changing dependencies: the other targets use the existing CODE image.
docs/operations.md: ING [existing] Run CODE after changing dependencies: the other targets use the existing CODE image.
docs/operations.md: ING [starting] CODE creates CODE without starting the stack; neither it nor CODE overwrites an existing CODE.
docs/operations.md: ING [existing] CODE creates CODE without starting the stack; neither it nor CODE overwrites an existing CODE.
docs/operations.md: ING [including] Ubuntu (including WSL Ubuntu) sets 1048576; check it with CODE.
docs/operations.md: CONTRACTION [can't] All ports are bound to CODE, so they can't be > reached from other machines.
docs/operations.md: CONTRACTION [Don't] Don't expose this setup.
docs/operations.md: LENGTH [descriptive 30>25] OpenSearch is up when the cluster is CODE or CODE and a node reports the embedding model CODE in the ML Commons profile API (CODE); Ollama when it lists CODE.
docs/operations.md: LENGTH [descriptive 35>25] The model's stored record isn't used: after a restart on existing data (CODE, then CODE) it still reads CODE while ML Commons redeploys the model, and searches
docs/operations.md: CONTRACTION [isn't] The model's stored record isn't used: after a restart on existing data (CODE, then CODE) it still reads CODE while ML Commons redeploys the model, and searches
docs/operations.md: ING [existing] The model's stored record isn't used: after a restart on existing data (CODE, then CODE) it still reads CODE while ML Commons redeploys the model, and searches
docs/operations.md: CONTRACTION [isn't] An error from OpenSearch is down at once; it isn't retried.
docs/operations.md: LENGTH [descriptive 27>25] The api's compose health check calls CODE every 5 s, so CODE shows the api CODE once its startup check has passed and both dependencies are up.
docs/operations.md: ING [failing] A CODE from CODE logs its CODE line at CODE, so CODE shows only the failing checks.
docs/operations.md: LENGTH [descriptive 43>25] The check allows the api 45 minutes to start (CODE): the worst case of the default timeouts, 37 minutes (CODE, four waits of CODE and CODE), plus margin for the
docs/operations.md: ING [passing] A normal first start takes a few minutes, and the api is healthy at the first passing check.
docs/operations.md: CONTRACTION [doesn't] It waits up to CODE for OpenSearch to report CODE or CODE, logging each attempt, and stops if it doesn't.
docs/operations.md: PASSIVE [are retried] Only connection errors and HTTP 5xx are retried; any other HTTP error stops it at once.
docs/operations.md: LENGTH [descriptive 28>25] The second setting means a write to one of the api's alias or index names that doesn't exist fails, instead of quietly creating an index in its place.
docs/operations.md: CONTRACTION [doesn't] The second setting means a write to one of the api's alias or index names that doesn't exist fails, instead of quietly creating an index in its place.
docs/operations.md: ING [creating] The second setting means a write to one of the api's alias or index names that doesn't exist fails, instead of quietly creating an index in its place.
docs/operations.md: PASSIVE [be created] Every other name, such as plugin indices, can still be created on first write.
docs/operations.md: LENGTH [descriptive 45>25] If the cluster holds an older list in the same form (only CODE entries, then CODE) in which every name it denies still has a mapping, for example after a mappin
docs/operations.md: CONTRACTION [it's] If the cluster holds an older list in the same form (only CODE entries, then CODE) in which every name it denies still has a mapping, for example after a mappin
docs/operations.md: PASSIVE [was added] If the cluster holds an older list in the same form (only CODE entries, then CODE) in which every name it denies still has a mapping, for example after a mappin
docs/operations.md: LENGTH [descriptive 29>25] If it denies a name this build has no mapping for, for example after switching to an older build, the api stops, and the error says what to do.
docs/operations.md: ING [switching] If it denies a name this build has no mapping for, for example after switching to an older build, the api stops, and the error says what to do.
docs/operations.md: LENGTH [descriptive 29>25] It finds the embedding model by CODE, and registers and deploys it if needed (about 40 s and a 90 MB download on first start; CODE shows each task).
docs/operations.md: LENGTH [descriptive 63>25] It stops on a failed task, a timeout (CODE for each register or deploy task, for each wait for the model to settle, including after its own deploy task, and for
docs/operations.md: ING [including] It stops on a failed task, a timeout (CODE for each register or deploy task, for each wait for the model to settle, including after its own deploy task, and for
docs/operations.md: LENGTH [descriptive 33>25] After an OpenSearch restart, ML Commons redeploys the model by itself; the api waits for that rather than deploying it again, and stops with the redeploy steps
docs/operations.md: CONTRACTION [doesn't] After an OpenSearch restart, ML Commons redeploys the model by itself; the api waits for that rather than deploying it again, and stops with the redeploy steps
docs/operations.md: ING [deploying] After an OpenSearch restart, ML Commons redeploys the model by itself; the api waits for that rather than deploying it again, and stops with the redeploy steps
docs/operations.md: CONTRACTION [it's] It creates the ingest pipeline CODE (chunks of 150 words with 20% overlap, each embedded) if it's missing, with the embedding model's ID filled in.
docs/operations.md: PASSIVE [are versioned] Both are versioned files in CODE.
docs/operations.md: PASSIVE [is checked] A pipeline that exists is checked, not rewritten.
docs/operations.md: LENGTH [descriptive 27>25] That happens, for example, after the embedding model was removed and registered again: the new model has a new ID, so both pipelines hold the old one.
docs/operations.md: PASSIVE [was removed] That happens, for example, after the embedding model was removed and registered again: the new model has a new ID, so both pipelines hold the old one.
docs/operations.md: ING [restarting] Delete both before restarting, so one restart recreates them.
docs/operations.md: LENGTH [descriptive 30>25] It creates the indices CODE, CODE and CODE from the versioned mappings in CODE, one file per alias: two files for one alias stop the api at start-up, naming bot
docs/operations.md: ING [naming] It creates the indices CODE, CODE and CODE from the versioned mappings in CODE, one file per alias: two files for one alias stop the api at start-up, naming bot
docs/operations.md: PASSIVE [is created] Each index is created together with its alias, CODE, CODE or CODE, which is the only name the api uses.
docs/operations.md: PASSIVE [is checked] An index that exists is checked, not rewritten.
docs/operations.md: LENGTH [descriptive 28>25] If the model is missing, it pulls it (986 MB, about 90 s here), logging each stage and the progress every 10 s, and checks the list again.
docs/operations.md: LENGTH [descriptive 31>25] It stops at once if Ollama can't be reached or answers with an error, if the pull fails or ends without success, if the model still isn't listed, or after CODE.
docs/operations.md: CONTRACTION [can't] It stops at once if Ollama can't be reached or answers with an error, if the pull fails or ends without success, if the model still isn't listed, or after CODE.
docs/operations.md: CONTRACTION [isn't] It stops at once if Ollama can't be reached or answers with an error, if the pull fails or ends without success, if the model still isn't listed, or after CODE.
docs/operations.md: PASSIVE [be reached] It stops at once if Ollama can't be reached or answers with an error, if the pull fails or ends without success, if the model still isn't listed, or after CODE.
docs/operations.md: LENGTH [descriptive 27>25] The OpenSearch calls between the waits (steps 2 to 6) aren't retried: a single transient error, such as a CODE or a dropped connection, stops the start.
docs/operations.md: CONTRACTION [aren't] The OpenSearch calls between the waits (steps 2 to 6) aren't retried: a single transient error, such as a CODE or a dropped connection, stops the start.
docs/operations.md: LENGTH [descriptive 46>25] The one exception is model registration: a start that searches for the embedding model in the ~2 s after the register call, before its document exists, register
docs/operations.md: ING [naming] The one exception is model registration: a start that searches for the embedding model in the ~2 s after the register call, before its document exists, register
docs/operations.md: LENGTH [descriptive 27>25] To change the embedding model, change CODE, CODE and CODE together (the hash is in the model's CODE in the OpenSearch pretrained model list), then run CODE.
docs/operations.md: LENGTH [descriptive 41>25] If CODE is interrupted during a first start, the api keeps starting: wait for CODE to show it healthy, or for CODE in CODE, before running CODE again, since a r
docs/operations.md: ING [starting] If CODE is interrupted during a first start, the api keeps starting: wait for CODE to show it healthy, or for CODE in CODE, before running CODE again, since a r
docs/operations.md: ING [running] If CODE is interrupted during a first start, the api keeps starting: wait for CODE to show it healthy, or for CODE in CODE, before running CODE again, since a r
docs/operations.md: ING [registering] If CODE is interrupted during a first start, the api keeps starting: wait for CODE to show it healthy, or for CODE in CODE, before running CODE again, since a r
docs/operations.md: PASSIVE [is interrupted] If CODE is interrupted during a first start, the api keeps starting: wait for CODE to show it healthy, or for CODE in CODE, before running CODE again, since a r
docs/operations.md: ING [knowing] The lines worth knowing:
docs/operations.md: LENGTH [descriptive 55>25] Clients: if a failed save's email reservation can't be removed, or the reservation or the save may have been applied (it timed out or lost its connection), the
docs/operations.md: CONTRACTION [can't] Clients: if a failed save's email reservation can't be removed, or the reservation or the save may have been applied (it timed out or lost its connection), the
docs/operations.md: PASSIVE [be removed] Clients: if a failed save's email reservation can't be removed, or the reservation or the save may have been applied (it timed out or lost its connection), the
docs/operations.md: PASSIVE [been applied] Clients: if a failed save's email reservation can't be removed, or the reservation or the save may have been applied (it timed out or lost its connection), the
docs/operations.md: LENGTH [descriptive 26>25] Documents: logs hold the client and document IDs and the summary, uses and save times (CODE, CODE, CODE), never the title, content, summary or uses line.
docs/operations.md: PASSIVE [is redacted] Search: at CODE, CODE and CODE lines give the hit IDs, scores and the clients' matched clauses (CODE is redacted by default).
docs/operations.md: PASSIVE [is logged] Health: the reason a dependency is down is logged at CODE as CODE, with CODE and CODE.
docs/operations.md: LENGTH [descriptive 38>25] Dependency failures during a request on a business endpoint: logged once, at CODE as CODE, with the dependency, the status, the cause, the request's CODE, any C
docs/operations.md: ING [scrubbing] A CODE key named in CODE, or a credential name, is redacted by its name; any other key's value only gets the pattern scrubbing.
docs/operations.md: PASSIVE [is redacted] A CODE key named in CODE, or a credential name, is redacted by its name; any other key's value only gets the pattern scrubbing.
docs/operations.md: LENGTH [descriptive 32>25] CODE is free text that only gets the pattern scrubbing, so it never holds a document, summary or client value; such a value goes in CODE under a name that is re
docs/operations.md: ING [scrubbing] CODE is free text that only gets the pattern scrubbing, so it never holds a document, summary or client value; such a value goes in CODE under a name that is re
docs/operations.md: PASSIVE [is redacted] CODE is free text that only gets the pattern scrubbing, so it never holds a document, summary or client value; such a value goes in CODE under a name that is re
docs/operations.md: CONTRACTION [isn't] CODE comes first: a body over the limit isn't read to the end or parsed.
docs/operations.md: PASSIVE [is refused] A declared CODE over the limit is refused for any path; a streamed body (chunked) only when a route reads it.
docs/operations.md: PASSIVE [is accepted] The CODE detail names only CODE, though CODE is accepted too.
docs/operations.md: LENGTH [descriptive 51>25] CODE shows the CODE of each route that takes input, the CODE, the CODE and the CODE of each route with a JSON body, the CODE of each business endpoint, the CODE
docs/operations.md: CONTRACTION 16, ING 25, LENGTH 24, PASSIVE 19
docs/configuration.md: PASSIVE [is configured] The api is configured with environment variables, validated at startup (CODE).
docs/configuration.md: LENGTH [descriptive 27>25] A record logged with an exception carries its traceback in CODE; a failed startup or shutdown is logged by uvicorn with its traceback as text in CODE.
docs/configuration.md: PASSIVE [is logged] A record logged with an exception carries its traceback in CODE; a failed startup or shutdown is logged by uvicorn with its traceback as text in CODE.
docs/configuration.md: PHRASAL [set up] An invalid setting stops the api before logging is set up, so that error is plain text.
docs/configuration.md: PASSIVE [are listed] The log lines the api writes for requests, documents, clients and errors are listed in Operations.
docs/configuration.md: LENGTH [descriptive 26>25] A request's own CODE is kept if it is 1 to 64 letters, digits, CODE or CODE (a UUID qualifies); otherwise a new UUID is generated.
docs/configuration.md: PASSIVE [is generated] A request's own CODE is kept if it is 1 to 64 letters, digits, CODE or CODE (a UUID qualifies); otherwise a new UUID is generated.
docs/configuration.md: PASSIVE [is handled] Every log line written while the request is handled has that ID as CODE; other lines have CODE.
docs/configuration.md: LENGTH [descriptive 50>25] A valid ID that matches a redaction pattern (one that looks like a phone, card or IBAN number) comes back unchanged in the header but is logged as CODE. uvicorn
docs/configuration.md: PASSIVE [is logged] A valid ID that matches a redaction pattern (one that looks like a phone, card or IBAN number) comes back unchanged in the header but is logged as CODE. uvicorn
docs/configuration.md: LENGTH [descriptive 27>25] Every log line, uvicorn's and the libraries' included, passes through a redaction filter that replaces personal data and secrets it recognises by field name or
docs/configuration.md: LENGTH [descriptive 29>25] It can't recognise a name in free text, such as a name formatted into a message or in a request path: the logged CODE is text the client chose.
docs/configuration.md: CONTRACTION [can't] It can't recognise a name in free text, such as a name formatted into a message or in a request path: the logged CODE is text the client chose.
docs/configuration.md: PASSIVE [is redacted] CODE: an email keeps its first character and domain (CODE); any other value is redacted.
docs/configuration.md: PASSIVE [be linked] CODE: CODE, the same for the same value, so lines can be linked.
docs/configuration.md: CONTRACTION [won't] It needs CODE, or the api won't start.
docs/configuration.md: LENGTH [descriptive 30>25] Names match in any case, with CODE read as CODE and a dotted name by its first part (CODE as CODE), in nested objects, lists, dataclasses and pydantic models to
docs/configuration.md: ING [dropping] Setting the variable replaces the whole list; dropping CODE, CODE and CODE logs search queries, for relevance tuning only.
docs/configuration.md: ING [tuning] Setting the variable replaces the whole list; dropping CODE, CODE and CODE logs search queries, for relevance tuning only.
docs/configuration.md: LENGTH [descriptive 35>25] Credentials are always redacted, whatever the list says: CODE (the API key header), CODE, CODE, CODE, CODE, CODE, CODE, CODE, CODE, any name containing CODE, an
docs/configuration.md: ING [containing] Credentials are always redacted, whatever the list says: CODE (the API key header), CODE, CODE, CODE, CODE, CODE, CODE, CODE, CODE, any name containing CODE, an
docs/configuration.md: ING [ending] Credentials are always redacted, whatever the list says: CODE (the API key header), CODE, CODE, CODE, CODE, CODE, CODE, CODE, CODE, any name containing CODE, an
docs/configuration.md: LENGTH [descriptive 35>25] A two-item list or tuple whose first item is one of these names, such as a header pair CODE, has its second item redacted; any other pair, such as CODE, is walk
docs/configuration.md: PASSIVE [is walked] A two-item list or tuple whose first item is one of these names, such as a header pair CODE, has its second item redacted; any other pair, such as CODE, is walk
docs/configuration.md: LENGTH [descriptive 30>25] A message argument that is a dict, list, tuple, set, dataclass or pydantic model is walked the same way before the message is rendered, so CODE doesn't show the
docs/configuration.md: CONTRACTION [doesn't] A message argument that is a dict, list, tuple, set, dataclass or pydantic model is walked the same way before the message is rendered, so CODE doesn't show the
docs/configuration.md: PASSIVE [is walked] A message argument that is a dict, list, tuple, set, dataclass or pydantic model is walked the same way before the message is rendered, so CODE doesn't show the
docs/configuration.md: PASSIVE [is rendered] A message argument that is a dict, list, tuple, set, dataclass or pydantic model is walked the same way before the message is rendered, so CODE doesn't show the
docs/configuration.md: PASSIVE [are turned] Patterns are also applied to the message, tracebacks, stack text and every string in the context; other objects are turned into their text first:
docs/configuration.md: PASSIVE [is masked] An email, with CODE or CODE, is masked.
docs/configuration.md: PASSIVE [are matched] Only ASCII letters, digits and CODE are matched, in any case, and the domain needs a dot.
docs/configuration.md: LENGTH [descriptive 29>25] A card number becomes CODE: 13 to 19 digits starting with 2 to 6, contiguous or in groups of four (single spaces or CODE), that pass the Luhn check.
docs/configuration.md: ING [starting] A card number becomes CODE: 13 to 19 digits starting with 2 to 6, contiguous or in groups of four (single spaces or CODE), that pass the Luhn check.
docs/configuration.md: LENGTH [descriptive 42>25] A phone number becomes CODE: 9 to 15 digits (E.164) that start with CODE, CODE or a CODE followed by a digit, with single spaces, CODE or a bracketed group such
docs/configuration.md: CONTRACTION [isn't] Any other digit run without such a prefix, plain or space-separated, isn't a phone number: CODE is redacted, CODE, CODE and CODE are kept.
docs/configuration.md: PASSIVE [is redacted] Any other digit run without such a prefix, plain or space-separated, isn't a phone number: CODE is redacted, CODE, CODE and CODE are kept.
docs/configuration.md: LENGTH [descriptive 36>25] A card or phone number isn't matched inside a word, after CODE, CODE or CODE, or before a letter, CODE, or CODE or CODE and a digit, which keeps IP addresses, p
docs/configuration.md: CONTRACTION [isn't] A card or phone number isn't matched inside a word, after CODE, CODE or CODE, or before a letter, CODE, or CODE or CODE and a digit, which keeps IP addresses, p
docs/configuration.md: CONTRACTION [can't] A line that can't be redacted is replaced by CODE.
docs/configuration.md: PASSIVE [be redacted] A line that can't be redacted is replaced by CODE.
docs/configuration.md: PASSIVE [is replaced] A line that can't be redacted is replaced by CODE.
docs/configuration.md: PASSIVE [is refused] Input too long for the context is refused, never cut (CODE).
docs/configuration.md: LENGTH [descriptive 32>25] A sentence counts as full only if whitespace follows it, so a complete last sentence with nothing after it is dropped, and a reply that is one such sentence is
docs/configuration.md: PASSIVE [is dropped] A sentence counts as full only if whitespace follows it, so a complete last sentence with nothing after it is dropped, and a reply that is one such sentence is
docs/configuration.md: CONTRACTION [can't] Ollama refusing the connection, or a host name that can't be resolved, is a CODE; a connect that hangs is a CODE after CODE.
docs/configuration.md: ING [refusing] Ollama refusing the connection, or a host name that can't be resolved, is a CODE; a connect that hangs is a CODE after CODE.
docs/configuration.md: PASSIVE [be resolved] Ollama refusing the connection, or a host name that can't be resolved, is a CODE; a connect that hangs is a CODE after CODE.
docs/configuration.md: LENGTH [descriptive 26>25] A document's CODE is at most 200 characters and its CODE at most CODE (20000), counted on the text as sent and again after NFC normalisation.
docs/configuration.md: PASSIVE [is refused] Longer content is refused with CODE, never cut.
docs/configuration.md: LENGTH [descriptive 35>25] The api refuses to start if CODE can't hold the largest body at the cap (CODE bytes), or if the cap with a full title can exceed the CODE index's analyser token
docs/configuration.md: CONTRACTION [can't] The api refuses to start if CODE can't hold the largest body at the cap (CODE bytes), or if the cap with a full title can exceed the CODE index's analyser token
docs/configuration.md: PASSIVE [is embedded] With CODE, an upload makes no uses call and stores no CODE field, so no uses chunk is embedded; everything else is unchanged.
docs/configuration.md: PASSIVE [is unchanged] With CODE, an upload makes no uses call and stores no CODE field, so no uses chunk is embedded; everything else is unchanged.
docs/configuration.md: PASSIVE [be rotated] CODE is a comma-separated list of keys, so a key can be rotated with an overlap.
docs/configuration.md: PASSIVE [is trimmed] Each key is trimmed and must be visible ASCII characters (no spaces).
docs/configuration.md: ING [naming] An unset, empty or malformed value, such as a blank entry, stops the api with an error naming CODE, never the value.
docs/configuration.md: PASSIVE [is compared] The header is compared with every key in constant time.
docs/configuration.md: LENGTH [descriptive 39>25] FastAPI reads the body before it checks the key, so a body it can't read or parse (malformed JSON, invalid UTF-8) gets CODE even without a key, and an unknown p
docs/configuration.md: CONTRACTION [can't] FastAPI reads the body before it checks the key, so a body it can't read or parse (malformed JSON, invalid UTF-8) gets CODE even without a key, and an unknown p
docs/configuration.md: PASSIVE [is validated] Any other request to a business endpoint without a valid key gets CODE before it is validated.
docs/configuration.md: CONTRACTION [aren't] Routes left out of OpenAPI aren't checked: CODE, CODE, CODE and websockets.
docs/configuration.md: PASSIVE [is accepted] The CODE placeholder, CODE, is accepted as a real key.
docs/configuration.md: ING [Copying] Copying CODE to CODE, as the README's Quick start does without make, is for local use only: the stack listens on 127.0.0.1.
docs/configuration.md: CONTRACTION 10, ING 8, LENGTH 16, PASSIVE 28, PHRASAL 1
docs/evaluation.md: LENGTH [descriptive 30>25] CODE starts a fresh, separate stack (CODE, no ports, sharing CODE), uploads the labelled documents in CODE through the API, and measures each query–document cos
docs/evaluation.md: ING [sharing] CODE starts a fresh, separate stack (CODE, no ports, sharing CODE), uploads the labelled documents in CODE through the API, and measures each query–document cos
docs/evaluation.md: CONTRACTION [isn't] The dev stack isn't touched; don't run it alongside CODE.
docs/evaluation.md: CONTRACTION [don't] The dev stack isn't touched; don't run it alongside CODE.
docs/evaluation.md: LENGTH [descriptive 60>25] A document is found by meaning when one of its chunks reaches a cosine similarity of CODE (0.56) with the query. 0.56 comes from the evaluation of one chunk per
docs/evaluation.md: LENGTH [descriptive 39>25] The threshold is higher than the earlier evaluation's 0.45 because short "proof of …" phrases match each other at 0.45–0.65 (for example "proof of employment" s
docs/evaluation.md: CONTRACTION [doesn't] It doesn't say "utility", so the keywords miss it, and its best chunk scores 0.477.
docs/evaluation.md: CONTRACTION 3, ING 1, LENGTH 3
docs/examples.md: PASSIVE [is returned] The bill can only match by meaning, through a phrase of the LLM's uses line, so whether it is returned varies from upload to upload.
docs/examples.md: LENGTH [descriptive 33>25] When the line names no "proof of address", the bill isn't returned: in an earlier run the line was "Record of electricity usage, billing details, payment method
docs/examples.md: CONTRACTION [isn't] When the line names no "proof of address", the bill isn't returned: in an earlier run the line was "Record of electricity usage, billing details, payment method
docs/examples.md: ING [billing] When the line names no "proof of address", the bill isn't returned: in an earlier run the line was "Record of electricity usage, billing details, payment method
docs/examples.md: CONTRACTION [don't] The bill matches by meaning: it never says "utility", so the keywords don't match, but its best chunk scores 0.572, just over the 0.56 threshold.
docs/examples.md: CONTRACTION 2, ING 1, LENGTH 1, PASSIVE 1
docs/development.md: LENGTH [descriptive 29>25] The rules every change follows are in CODE: no code comments, tests written first, everything run in Docker through the CODE, one branch per ticket, and documen
docs/development.md: LENGTH [descriptive 45>25] In a Claude Code session, CODE runs the next ticket end to end through agents: ticket drafting, plan, test-first implementation, simplify, review (both skipped
docs/development.md: ING [drafting] In a Claude Code session, CODE runs the next ticket end to end through agents: ticket drafting, plan, test-first implementation, simplify, review (both skipped
docs/development.md: ING [stopping] In a Claude Code session, CODE runs the next ticket end to end through agents: ticket drafting, plan, test-first implementation, simplify, review (both skipped
docs/development.md: ING [changing] In a Claude Code session, CODE runs the next ticket end to end through agents: ticket drafting, plan, test-first implementation, simplify, review (both skipped
docs/development.md: PHRASAL [end through] In a Claude Code session, CODE runs the next ticket end to end through agents: ticket drafting, plan, test-first implementation, simplify, review (both skipped
docs/development.md: ING [resending] aiohttp's resending on a dropped connection is turned off through the private CODE; a test fails if an upgrade undoes it.
docs/development.md: PASSIVE [is turned] aiohttp's resending on a dropped connection is turned off through the private CODE; a test fails if an upgrade undoes it.
docs/development.md: ING 4, LENGTH 2, PASSIVE 1, PHRASAL 1
blocking findings (LENGTH, CONTRACTION): 77
(exit 1)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/link_check.py --pending=/checks/pending.txt docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
ok: docs/operations.md:14 -> #health
ok: docs/operations.md:14 -> #startup-check
ok: docs/operations.md:29 -> evaluation.md
ok: docs/operations.md:96 -> #logs
ok: docs/operations.md:147 -> #health
ok: docs/operations.md:174 -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md:215 -> configuration.md#logging
ok: docs/configuration.md:23 -> operations.md#logs
ok: docs/configuration.md:125 -> ../README.md#documents
ok: docs/configuration.md:140 -> operations.md#errors-in-detail
ok: docs/configuration.md:156 -> #redaction
ok: docs/evaluation.md:17 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md:36 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/examples.md:10 -> ../README.md#search
ok: docs/examples.md:45 -> ../README.md#known-limitations
ok: docs/development.md:5 -> ../CLAUDE.md
ok: docs/development.md:9 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md:10 -> ../meta/decisions/
ok: docs/development.md:20 -> ../.claude/skills/orchestrate/SKILL.md
links checked: 19, broken: 0, pending: 0
(exit 0)

$ grep -n ^# docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md:1:# Operations
docs/operations.md:3:## Developer workflow
docs/operations.md:44:## Running the stack
docs/operations.md:76:## Health
docs/operations.md:111:## Startup check
docs/operations.md:212:## Logs
docs/operations.md:249:## Errors in detail
docs/configuration.md:1:# Configuration
docs/configuration.md:9:## Logging
docs/configuration.md:25:## Request IDs
docs/configuration.md:37:## Redaction
docs/configuration.md:97:## Summaries
docs/configuration.md:112:## Document limits
docs/configuration.md:122:## The uses line
docs/configuration.md:130:## Authentication
docs/evaluation.md:1:# Evaluation
docs/evaluation.md:3:## Running an evaluation
docs/evaluation.md:19:## The similarity threshold
docs/examples.md:1:# Example queries
docs/development.md:1:# Development
docs/development.md:3:## Project rules
docs/development.md:12:## Agent workflow
docs/development.md:22:## Dependency upgrades
(exit 0)

$ make -n eval
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/0047/minilm-uses-true-run1
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/0047/minilm-uses-true-run1/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/0047/minilm-uses-true-run1 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/0047/minilm-uses-true-run1/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status
(exit 0)

$ make -n eval-report
docker compose run --rm tools python -m scripts.evaluation.report meta/evaluation/0047
(exit 0)

```

## 2. Fact map (phase 3)

Each row is one paragraph, list or table of the old file, with its facts
and where they are now. "Kept" means the same facts in STE sentences.
Facts added or removed are named in the row.

### `docs/operations.md`

| Old paragraph | Facts | After |
|---|---|---|
| Developer workflow intro | Docker through `make`; Linux, WSL Ubuntu on Windows; Compose 2.24.4+, GNU make | Kept, three sentences |
| Targets table | 19 rows, one per target | Kept. `make up`: same facts, plus "so searches and uploads work" (the 0057 minor; true since 0059, see section 3). `make seed`: "Add" becomes "Create … and upload" (terms). `make clean`: "Reset:" added (terms). `make test-integration`: "dev stack" becomes "stack" and "test stack" (terms); the 1 GB download fact kept |
| Ctrl-C paragraph | Removed even on failure; Ctrl-C leaves containers; next run reuses then removes | Kept |
| Test volume paragraph | Not removed by teardown or `make clean`; holds `all-minilm:22m` (46 MB) and `nevis-test-pull-cache`; `docker volume rm`; next run recreates | Kept |
| `make build` paragraph | Run after dependency changes; other targets use the existing image | Kept |
| Services table | Three services, addresses, roles | Kept. `ollama` role "Local LLM for document summaries" becomes "Runs the summary model for document summaries" (terms) |
| Code block | The five commands | Kept; comments reworded ("data is kept" to "the data stays", "reset:" added) |
| `.env` and size paragraph | `make env` without start; no overwrite; `make up` recreates the container; 4.5 GB, 7 GB, 6 GB | Kept |
| `vm.max_map_count` | 262144 minimum; Ubuntu and WSL 1048576; how to check | Kept |
| Local-use warning | Security plugin off; no TLS, no users; full admin on 9200; ports on 127.0.0.1; do not expose | Kept; "are bound" becomes "Compose binds" |
| Health paragraph 1 | When OpenSearch and Ollama are up; `503` detail; stored record not used; after a restart it reads `DEPLOYED` while redeploying; startup check and `/health` wait | Kept, as a lead sentence, a two-item list and a paragraph. Changed per the 0059 review: the stored record reads `DEPLOYED` "for the first seconds of the redeploy, about 8 s in a test" (was: for the whole redeploy); "they work" becomes "searches and uploads work" |
| (new) Health restart paragraph | A restart of OpenSearch alone under a running API: `503` for searches, uploads and `/health` until the redeploy ends, about 40 s in a test | Added (0059 suggestion; source in section 3) |
| Health paragraph 2 | Parallel checks; `HEALTH_CHECK_TIMEOUT_SECONDS` default 5, under the 30 s compose timeout; anything but up is down; per-request `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`; health timeout the shorter; no retry; body shows only up or down; reason in logs | Kept |
| Health paragraph 3 | Compose check every 5 s; `make ps` healthy; `200` logged at `DEBUG`; `start_period` 45 min; worst case 37 min and its parts; margin for requests and start; raise `start_period` with the timeouts; first start a few minutes | Kept. The parts of 37 min are a list. "plus margin" becomes "The other 8 minutes are a margin" (45 − 37, no new figure) |
| Startup step 1 | Wait for `yellow`/`green`; logs attempts; retries only connection errors and 5xx; one request per attempt, 15 s default; client never retries | Kept |
| Startup step 2 | Two settings and values; meaning of the second; other names still created; list from the mapping files; older-list rewrite rule and both lists logged; stop on a denied name with no mapping; stop on any other value | Kept, as a list and two paragraphs |
| Startup step 3 | Find by name; register and deploy (40 s, 90 MB, logs); hash check; stop conditions; what the timeout covers; error texts; wait for the profile; ML Commons redeploys; API waits, stops with the redeploy steps | Kept; the stop conditions are a list |
| Startup steps 4 and 5 | Ingest pipeline, 150 words, 20% overlap, model ID; search pipeline, `neural` model, 0.3 / 0.7 | Kept. "lexical and semantic scores" becomes "keyword search scores and the semantic search scores" (terms) |
| Pipelines paragraph | Versioned files; checked, not rewritten; stop on version or model ID; error gives `DELETE`; example after re-registration; delete both | Kept |
| Startup step 6 | Three indices; mappings folder; one file per alias, two files stop the start; pipelines on `documents-v2`; `clients-v1` analysers; aliases; checked, not rewritten; stop conditions; no migrations, `make clean` | Kept; stop conditions are a list. "analyzers" spelled "analysers", as in the other documents |
| Startup step 7 | `SUMMARY_MODEL` check; `:latest`; pull 986 MB, about 90 s "here"; logs; stop conditions; how to change the model | Kept; "here" becomes "on the development machine"; stop conditions are a list |
| Retry paragraph | Steps 2 to 6 not retried; transient error stops the start; rerun `make up`; registration exception, about 2 s window, double registration, next start names both models and the fix | Kept, as two paragraphs. "~2 s" becomes "2 s" |
| Embedding model change | Change three variables together; hash in `config.json`; `make clean` | Kept |
| Interrupted first start | `make up` returns when healthy; first start includes deploy and download; interrupted start continues; wait for `make ps` or the log line; a restart while registering can register twice | Kept |
| Logs list | Seven bullets | Kept. Clients: the two cases are a nested list. Dependency failures: split into a bullet and a paragraph. "pattern scrubbing" becomes "pattern redaction" (one term for the same filter, as in `configuration.md`) |
| Errors in detail | `413` status line and title; order; `Content-Length` and chunked bodies; `400`/`415` replace `422`, `415` wins; `application/*+json`; no echo; `loc`; the `/docs` error list | Kept; the `/docs` list is a bullet list |

### `docs/configuration.md`

| Old paragraph | Facts | After |
|---|---|---|
| Intro | Environment variables; validated at startup; `.env.example`; set in `.env`, `make up`; invalid value stops; name in lower case | Kept |
| Logging | JSON lines to stdout, uvicorn included; the fields; tracebacks; failed startup as text; `LOG_LEVEL` values and default; OpenSearch and httpx loggers at `WARNING`+; invalid setting is plain text; names, never values; link to Operations | Kept, as two paragraphs and the link |
| Request IDs | Header on every response; 1-64 chars rule, UUID qualifies; else new UUID; `request_id` in lines; others `null`; redaction-pattern IDs; access log off; `Request handled` fields; no query string | Kept, as three paragraphs |
| Redaction intro | Filter on every line; by name or pattern; cannot see names in free text; `path` is client text; `LOG_REDACT_FIELDS` format | Kept |
| Strategies list | `mask`, `redact`, `hash` and its key | Kept |
| Name matching | Case, `-`/`_`, dotted names, nested types; stop conditions; the default list; replacing the list; dropping `q` | Kept. "for relevance tuning only" becomes "Use this only to tune relevance" |
| Credentials | The always-redacted names; pairs; message arguments | Kept; the names are a list. Plan decision: kept as precise lists |
| Patterns | URL, email, IBAN, card, phone, digit runs, positions; `int`/`float`; unredactable line | Kept; card and phone rules split into sentences; the positions are a nested list |
| Summaries | Model and four settings with values; refuse, never cut (`502`); cut to the last full sentence; whitespace rule; `502` cases; `503` and `504` | Kept; the settings are a list. "comes from Ollama's `SUMMARY_MODEL`" becomes "The summary model (`SUMMARY_MODEL` in Ollama)" (terms) |
| Document limits | 200 chars title; 20000 content; counted twice; `422`, never cut; the two start conditions with formulas | Kept; the conditions are a list |
| The uses line | Default `true`; link; `false` effects; applies at upload; compare on documents uploaded in each mode | Kept. Link moved from `../README.md#documents` to `api.md#documents` (0056 review, link contract) |
| Authentication 1 | List of keys; rotation; trimmed; visible ASCII; bad values stop, error names `api_keys`; `.env` holds one random key | Kept |
| Authentication 2 | Constant time; `413` first; link for streamed bodies; body read before the key; `400` without a key; `404`/`405`; `401` before validation; the OpenAPI test and its blind spots | Kept, as three paragraphs |
| Authentication 3 | Placeholder accepted; the copy without make is local only; else `make env` | Kept. "the README's Quick start" becomes a link to `../QUICKSTART.md` (0056 review); "Anywhere else" becomes "On other computers" |
| Authentication 4 | Keys never logged; link | Kept |

### `docs/evaluation.md`

| Old paragraph | Facts | After |
|---|---|---|
| Running an evaluation | Command; fresh `nevis-eval` stack, no ports, shared volume; uploads `data/evaluation/`; measures similarity, results, latency, memory; writes three files; folder `meta/evaluation/0047/...`; `EVAL_RESULTS` to write elsewhere, defaults overwrite recorded runs; removes the stack; `make eval-report`; dev stack untouched; not with `make test-integration` | Kept, as a five-step list. Changed: the default folder is now `meta/evaluation/local`, ignored by git (scope addition 1); the overwrite warning moves to the recorded folders; `make eval-report` stops with a message when there are no runs |
| (new) Recorded runs | Which folder holds which runs; the command for the 0050 runs; it needs no stack; do not point `make eval` at the recorded folders | Added (ticket comment and scope addition 1; sources in section 3) |
| Results link | The 0047 note | Kept |
| Threshold paragraph 1 | Found when a chunk reaches 0.56; from per-phrase evaluation; 0.564-0.569, three runs, 33-36 of 526, margin ≤ 0.005, 25 documents and 22 queries; no threshold separates every pair | Kept; "found by meaning" becomes "Semantic search finds" (terms); the figures are a list |
| Threshold paragraph 2 | Higher than 0.45; "proof of" phrases at 0.45-0.65; employment 0.55 against residence; 0.56 removes the weaker ones; "utility bill" no longer finds the gas bill; no keyword match; best chunk 0.477 | Kept, as two paragraphs. "scores 0.55" becomes "has a similarity of 0.55" (terms) |
| Evidence link | The 0050 note | Kept |

### `docs/examples.md`

| Old paragraph | Facts | After |
|---|---|---|
| Intro | Fresh stack after clean, up, seed; `data/seed.json`, three clients, four documents; the clients; the documents; default 0.56; link to search rules | Kept; clients are a list. "dev stack" becomes "stack"; link moved from `../README.md#search` to `api.md#search` (link contract) |
| Four `curl` commands and responses | Commands and JSON | Unchanged |
| NevisWealth note | Email split into words | Kept, active voice |
| address proof note | Mary by description words; the bill only by semantic search, through a uses phrase; varies per upload; this run's line and 0.948; an earlier run's line and 0.277; link | Kept. "the LLM's" becomes "its uses line … The summary model writes" (terms); "cosine" becomes "similarity". The rule "When the line names no 'proof of address', the bill isn't returned" becomes two observed runs and "These are observations from two recorded runs, not a rule for all uploads" (0057 review). Link moved from `../README.md#known-limitations` to `trade-offs-and-next-steps.md#known-limitations` |
| utility bill note | Mary by words; bill by semantic search; no "utility"; 0.572 over 0.56 | Kept; "scores" becomes "has a similarity of" |
| Portugal note | No word, no chunk at 0.56; closest 0.236 in the passport scan | Kept |

### `docs/development.md`

| Old paragraph | Facts | After |
|---|---|---|
| Project rules | Rules in `CLAUDE.md` (no comments, tests first, Docker through the `Makefile`, one branch per ticket, documentation correct); design link; decisions link | Kept; the rules are a list |
| Agent workflow | Claude Code; `/orchestrate` runs the next ticket through agents; the stages; spikes skip simplify and review; four approval points; outputs under `meta/`; skill link | Kept and corrected to match `.claude/skills/orchestrate/SKILL.md` (ticket comment): the stages are a list (fix loop of up to three rounds added); lean mode, lanes and unattended mode added |
| Dependency upgrades | aiohttp resend off through the private `ClientSession._retry_connection`; a test fails if an upgrade undoes it | Kept |

### Facts removed

None. The only figures that changed are corrections with a source
(section 3): the `DEPLOYED` window after a restart, and the folder that
`make eval` writes to by default.

## 3. Sources for each fixed comment (phase 4)

| Comment | Fix | Source |
|---|---|---|
| 0059 review: Health overstates how long the stored record reads `DEPLOYED` | "For the first seconds of the redeploy … about 8 s in a test" | 0059 validation 1.3: `stored` reads `DEPLOYED` at 21:45:05, :08 and :10, and `DEPLOYING` at 21:45:13 |
| 0059 review: "they work" is ambiguous | "So when `make up` returns, searches and uploads work" | 0059 validation 4.1: the first `/health` `200` at 21:59:53 comes with `search=200`; "ticks with /health 200 while search failed: 0" |
| 0059 suggestion: OpenSearch restart under a running API | New paragraph: `503` for searches, uploads and `/health` until the redeploy ends, about 40 s | 0059 validation 4.2: `health=503 search=503` from 22:00:02 to 22:00:41, `200` from 22:00:42 |
| 0057 minor: the `make up` row implies healthy means ready to search | The row now says healthy means the startup check passed and both dependencies are up, so searches and uploads work | Since 0059, `/health` uses the live state (0059 validation 4.1, above); `docker-compose.yml` health check calls `/health` |
| 0056 review: the uses-line link goes to `../README.md#documents` | `api.md#documents` | Epic 0060 link contract ("Links that move") |
| 0056 review: "the README's Quick start" | Link to `../QUICKSTART.md` | Lane A's `QUICKSTART.md`, "Without make": `[ -f .env ] \|\| cp .env.example .env` |
| Ticket: evaluation folders and default | Default `meta/evaluation/local`; "Recorded runs" table; the 0050 command | `Makefile:9-10` (before: `EVAL_RESULTS ?= meta/evaluation/0047`); `ls meta/evaluation/*` (0047: `bge-m3-uses-false-run1`, `bge-m3-uses-true-run1..3`, `minilm-uses-false-run1`, `minilm-uses-true-run1..3`; 0050: `minilm-uses-true-run1..3`); section 6 below; the 0050 note for "one chunk per uses phrase" |
| 0057 review: the uses-line rule in `examples.md` generalised from two runs | Stated as two observed runs | The two uses lines are the 0057 dev-stack run and run 2 of `meta/evaluation/0050` (the report in section 6 lists `['Record of electricity usage', 'billing details', 'payment method']` for 0001 in run 2) |
| Ticket: development workflow does not match the skill | Stages, spikes, gates, lean mode, lanes, unattended mode | `.claude/skills/orchestrate/SKILL.md`: the gates list, "Unattended mode", "Lean mode", "Lanes", stages 1-8 and "Spike check" |
| 0062 review: "five larger models" | "We probed four larger models in Ollama, with MiniLM as the baseline" | `meta/notes/2026-12-08-0045-embedding-model-probe.md`, Summary table: `all-minilm` is "calibration: the current MiniLM"; the other four are `nomic-embed-text`, `mxbai-embed-large`, `bge-m3`, `snowflake-arctic-embed2` |

## 4. Listed STE findings kept, with reasons

| File | Finding | Reason |
|---|---|---|
| `operations.md` | PASSIVE "are versioned" | "versioned" is an adjective (files with a version), not a passive verb |
| `configuration.md` | PASSIVE "are malformed" | "malformed" is an adjective |
| `configuration.md` | PHRASAL "start in" | "start" plus "in these conditions"; not a phrasal verb |
| `examples.md` | ING "billing" | Quoted output of the summary model (a stored uses line) |
| `development.md` | PHRASAL "end through" | "from start to end through agents"; not a phrasal verb |
| `trade-offs-and-next-steps.md` | ING "mining" | A quoted query, "cryptocurrency mining rig" |

Other exceptions under the epic's rules, not flagged by the checker: code,
commands, variable names and the JSON responses. Table cells were checked
for length too, and all are under the limits.

## 5. Checks after the rewrite (phase 5)

Script `after.sh`, run after the first full rewrite. `development.md`
then had one more listed finding (ING "sending"), fixed afterwards
("disables the resend"); section 5.2 is the final STE run.

### 5.1 First run after the rewrite

```
$ git rev-parse --short HEAD
74581e5
(exit 0)

$ git status --short
 M .gitignore
 M Makefile
 M docs/configuration.md
 M docs/development.md
 M docs/evaluation.md
 M docs/examples.md
 M docs/operations.md
 M docs/trade-offs-and-next-steps.md
(exit 0)

$ wc -l docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
  319 docs/operations.md
  197 docs/configuration.md
   67 docs/evaluation.md
   83 docs/examples.md
   52 docs/development.md
  718 total
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md: PASSIVE [are versioned] Both pipelines are versioned files in CODE.
docs/operations.md: PASSIVE 1
docs/configuration.md: PHRASAL [start in] The API does not start in these conditions:
docs/configuration.md: PASSIVE [are malformed] Examples are malformed JSON and invalid UTF-8.
docs/configuration.md: PASSIVE 1, PHRASAL 1
docs/evaluation.md: clean
docs/examples.md: ING [billing] In an earlier run, the uses line was "Record of electricity usage, billing details, payment method".
docs/examples.md: ING 1
docs/development.md: PHRASAL [end through] In a Claude Code session, CODE runs the next ticket from start to end through agents.
docs/development.md: ING [sending] The API stops aiohttp from sending a request again after a lost connection.
docs/development.md: ING 1, PHRASAL 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py docs/trade-offs-and-next-steps.md
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: ING 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/link_check.py --pending=/checks/pending.txt docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md docs/trade-offs-and-next-steps.md
ok: docs/operations.md:14 -> #health
ok: docs/operations.md:14 -> #startup-check
ok: docs/operations.md:29 -> evaluation.md
ok: docs/operations.md:106 -> #logs
ok: docs/operations.md:174 -> #health
ok: docs/operations.md:206 -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md:256 -> configuration.md#logging
ok: docs/configuration.md:24 -> operations.md#logs
pending (link contract): docs/configuration.md:158 -> api.md#documents
ok: docs/configuration.md:176 -> operations.md#errors-in-detail
pending (link contract): docs/configuration.md:191 -> ../QUICKSTART.md
ok: docs/configuration.md:197 -> #redaction
ok: docs/evaluation.md:41 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md:67 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
pending (link contract): docs/examples.md:14 -> api.md#search
ok: docs/examples.md:56 -> trade-offs-and-next-steps.md#known-limitations
ok: docs/development.md:5 -> ../CLAUDE.md
ok: docs/development.md:14 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md:15 -> ../meta/decisions/
ok: docs/development.md:21 -> ../.claude/skills/orchestrate/SKILL.md
ok: docs/trade-offs-and-next-steps.md:5 -> #trade-offs
ok: docs/trade-offs-and-next-steps.md:5 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:6 -> #known-limitations
ok: docs/trade-offs-and-next-steps.md:6 -> #next-steps
pending (link contract): docs/trade-offs-and-next-steps.md:7 -> ../QUICKSTART.md
ok: docs/trade-offs-and-next-steps.md:8 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/trade-offs-and-next-steps.md:9 -> ../meta/decisions/
ok: docs/trade-offs-and-next-steps.md:28 -> ../meta/decisions/ADR-0001-python-fastapi-stack.md
ok: docs/trade-offs-and-next-steps.md:44 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:45 -> ../meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: docs/trade-offs-and-next-steps.md:65 -> ../meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: docs/trade-offs-and-next-steps.md:81 -> ../meta/decisions/ADR-0004-local-embedding-model.md
ok: docs/trade-offs-and-next-steps.md:83 -> ../meta/notes/2026-12-06-0022-brief-address-proof-example.md
ok: docs/trade-offs-and-next-steps.md:87 -> ../meta/notes/2026-12-08-0045-embedding-model-probe.md
ok: docs/trade-offs-and-next-steps.md:89 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:90 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:102 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:117 -> ../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: docs/trade-offs-and-next-steps.md:118 -> ../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md
ok: docs/trade-offs-and-next-steps.md:119 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:135 -> ../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: docs/trade-offs-and-next-steps.md:136 -> operations.md#startup-check
ok: docs/trade-offs-and-next-steps.md:149 -> ../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: docs/trade-offs-and-next-steps.md:150 -> configuration.md#authentication
ok: docs/trade-offs-and-next-steps.md:166 -> ../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check
ok: docs/trade-offs-and-next-steps.md:167 -> ../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
ok: docs/trade-offs-and-next-steps.md:187 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:188 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:189 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:190 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:191 -> configuration.md#the-uses-line
ok: docs/trade-offs-and-next-steps.md:205 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:208 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:226 -> ../meta/decisions/ADR-0005-unified-search-response.md
pending (link contract): docs/trade-offs-and-next-steps.md:227 -> api.md
ok: docs/trade-offs-and-next-steps.md:237 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:238 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:239 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:240 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:241 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:242 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:243 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:248 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:248 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:263 -> evaluation.md
ok: docs/trade-offs-and-next-steps.md:278 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:282 -> configuration.md#document-limits
ok: docs/trade-offs-and-next-steps.md:292 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:306 -> operations.md#health
ok: docs/trade-offs-and-next-steps.md:313 -> operations.md#startup-check
links checked: 77, broken: 0, pending: 5
(exit 0)

$ grep -n ^# docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md:1:# Operations
docs/operations.md:3:## Developer workflow
docs/operations.md:44:## Running the stack
docs/operations.md:76:## Health
docs/operations.md:126:## Startup check
docs/operations.md:254:## Logs
docs/operations.md:296:## Errors in detail
docs/configuration.md:1:# Configuration
docs/configuration.md:9:## Logging
docs/configuration.md:27:## Request IDs
docs/configuration.md:43:## Redaction
docs/configuration.md:121:## Summaries
docs/configuration.md:143:## Document limits
docs/configuration.md:155:## The uses line
docs/configuration.md:164:## Authentication
docs/evaluation.md:1:# Evaluation
docs/evaluation.md:3:## Running an evaluation
docs/evaluation.md:25:## Recorded runs
docs/evaluation.md:43:## The similarity threshold
docs/examples.md:1:# Example queries
docs/development.md:1:# Development
docs/development.md:3:## Project rules
docs/development.md:17:## Agent workflow
docs/development.md:48:## Dependency upgrades
(exit 0)

$ grep -nEi \bthe app\b|the service\b|lexical|full-text|by meaning|vector search|closeness|cut-off|minimum score|\bLLM\b|uses expansion|\benvironment\b|\blaunch|bring up|spin up|shut down|\bwipe|bootstrap|\btoken\b|\bingest|\bscores?\b|\bcosine|\bthe api\b|\bdev stack docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md:14:| `make up` | Create `.env` if it is missing (as `make env`), build the `api` image and start the stack. Then wait until OpenSearch, Ollama and the API are healthy. The API is healthy when its startup check has passed and both dependencies are up, so searches and uploads work (see [Health](#health) and [Startup check](#startup-check)) |
docs/operations.md:52:| `ollama` | Not published. Only the API connects to it | Runs the summary model for document summaries |
docs/operations.md:54:    make up     # creates .env with a random API key if it is missing, builds the api image,
docs/operations.md:55:                # starts the stack, waits for opensearch, ollama and the api
docs/operations.md:94:A restart of OpenSearch alone, while the API runs, also causes a redeploy.
docs/operations.md:108:The compose health check of the API calls `/health` every 5 s. So `make ps`
docs/operations.md:109:shows the API `healthy` when its startup check has passed and both
docs/operations.md:113:The compose health check gives the API 45 minutes to start
docs/operations.md:121:for the start of the API itself. `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`
docs/operations.md:124:a few minutes. The API is healthy at the first check that passes.
docs/operations.md:128:Before it serves, the API checks the services it depends on, in this
docs/operations.md:143:   With the second setting, a write to an alias or index name of the API
docs/operations.md:146:   first write. The API makes the list from the mapping files.
docs/operations.md:150:   mapping, the API writes the new list. The log shows both lists. This
docs/operations.md:152:   a name with no mapping in this build, the API stops. This occurs, for
docs/operations.md:154:   Any other value of either setting stops the API, and the error says
docs/operations.md:175:   redeploys the model by itself. The API waits for that, and does not
docs/operations.md:176:   deploy the model again. If the redeploy does not occur in time, the API
docs/operations.md:178:4. It creates the ingest pipeline `documents-ingest` if it is missing, with
docs/operations.md:183:   keyword search scores and the semantic search scores, with the weights
docs/operations.md:186:Both pipelines are versioned files in `app/bootstrap/resources/pipelines/`.
docs/operations.md:187:The API checks a pipeline that exists, and does not write it again. If its
docs/operations.md:188:version or its model ID is different, the API stops. The error gives the
docs/operations.md:197:   `app/bootstrap/resources/mappings/`. Each alias has one mapping file. If
docs/operations.md:198:   two files have the same alias, the API stops at the start, and the
docs/operations.md:208:   The API creates each index together with its alias: `client-emails`,
docs/operations.md:209:   `clients` or `documents`. The API uses only the alias names. The API
docs/operations.md:210:   checks an index that exists, and does not write it again. The API stops
docs/operations.md:219:   matches `:latest`. If the model is missing, the API pulls it (986 MB,
docs/operations.md:231:The API does not retry the OpenSearch calls between the waits (steps 2 to
docs/operations.md:246:`make up` returns when the API is healthy, after the startup check. On a
docs/operations.md:249:in a first start, the API continues to start. Before you run `make up`
docs/operations.md:250:again, wait until `make ps` shows the API healthy. As an alternative, wait
docs/operations.md:264:  - the save failed, and the API cannot remove the reservation;
docs/operations.md:277:  `Document search` lines give the hit IDs, the scores and the matched
docs/operations.md:279:- **Health:** the API logs the reason that a dependency is down at
docs/operations.md:281:- **Unexpected errors:** the API logs each one once, as `Unhandled error`,
docs/operations.md:284:- **Dependency failures** in a request to a business endpoint: the API
docs/operations.md:301:`413` comes first: the API does not read a body over the limit to the
docs/operations.md:302:end, and does not parse it. The API refuses a declared `Content-Length`
docs/operations.md:306:the API also accepts `application/*+json`.
docs/configuration.md:3:Environment variables configure the API. The API validates them at
docs/configuration.md:6:value stops the API. `make logs` shows the wrong variable, by its name in
docs/configuration.md:11:The API writes JSON lines to stdout (`make logs`), one line for each
docs/configuration.md:21:stops the API before the logging starts, so that error is plain text. The
docs/configuration.md:24:[Operations](operations.md#logs) lists the log lines that the API writes
docs/configuration.md:29:Every response has an `X-Request-ID` header. The API keeps the
docs/configuration.md:31:`_`. A UUID agrees with this rule. If not, the API makes a new UUID. Each
docs/configuration.md:32:log line that the API writes for the request has that ID as `request_id`.
docs/configuration.md:58:  can link lines. It needs `LOG_REDACT_HMAC_KEY`, or the API does not
docs/configuration.md:64:strategy or a repeated name stops the API. The default is
docs/configuration.md:73:- `x_api_key` (the API key header), `api_key`, `api_keys`, `apikey`,
docs/configuration.md:74:  `authorization`, `cookie`, `set_cookie`, `token` and `secret`;
docs/configuration.md:131:The API refuses input that is too long for the context, and never cuts it
docs/configuration.md:133:end of the context. The API then cuts it back to its last full sentence.
docs/configuration.md:134:A sentence is full only if whitespace follows it. So the API drops a
docs/configuration.md:146:most `DOCUMENT_CONTENT_MAX_CHARS` (20000) characters. The API counts the
docs/configuration.md:148:with `422`, and never cuts it. The API does not start in these conditions:
docs/configuration.md:152:- the cap with a full title can exceed the analyser token limit of the
docs/configuration.md:159:and stores no `uses` field. So the API embeds no uses chunk, and all else
docs/configuration.md:167:a key with an overlap. The API trims each key. A key must have only
docs/configuration.md:169:value, such as a blank entry, stops the API. The error names `api_keys`,
docs/configuration.md:173:The API compares the header with every key in constant time. A body with
docs/configuration.md:178:FastAPI reads the body before the API checks the key. So a body that
docs/configuration.md:189:The API accepts the `.env.example` placeholder,
docs/examples.md:27:The API splits the email into words, so `neviswealth` matches its domain.
docs/development.md:50:The API stops aiohttp from sending a request again after a lost
(exit 0)

$ grep -nP (?<!ADR-)\b00[0-9]{2}\b docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/evaluation.md:29:| `meta/evaluation/0050` | Three MiniLM runs with one chunk per uses phrase. The 0.56 threshold comes from these runs |
docs/evaluation.md:30:| `meta/evaluation/0047` | Earlier MiniLM and bge-m3 runs, with the uses line off and on. In these runs, the whole uses line was one chunk |
docs/evaluation.md:35:    make eval-report EVAL_RESULTS=meta/evaluation/0050
docs/evaluation.md:41:[the evaluation note](../meta/notes/2026-12-08-0047-evaluation.md).
docs/evaluation.md:67:[the per-phrase uses chunks note](../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md).
(exit 0)

$ grep -nE meta/(tickets|plans|validations) docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
(exit 1)

```

The case-insensitive terms grep in 5.1 matched "the API" and other
allowed words (`ingest pipeline`, `token` as a code name or the analyser
token limit, BM25 "scores", log "scores"). 5.3 repeats it case-sensitive
for "the api" and without those words. The ticket-number grep finds only
the evaluation folder names and the note file names, which the reader
needs (scope addition 1). The `meta/(tickets|plans|validations)` grep
finds nothing (exit 1).

### 5.2 Final STE and link check

```
$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md: PASSIVE [are versioned] Both pipelines are versioned files in CODE.
docs/operations.md: PASSIVE 1
docs/configuration.md: PHRASAL [start in] The API does not start in these conditions:
docs/configuration.md: PASSIVE [are malformed] Examples are malformed JSON and invalid UTF-8.
docs/configuration.md: PASSIVE 1, PHRASAL 1
docs/evaluation.md: clean
docs/examples.md: ING [billing] In an earlier run, the uses line was "Record of electricity usage, billing details, payment method".
docs/examples.md: ING 1
docs/development.md: PHRASAL [end through] In a Claude Code session, CODE runs the next ticket from start to end through agents.
docs/development.md: PHRASAL 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/ste_check.py docs/trade-offs-and-next-steps.md
docs/trade-offs-and-next-steps.md: ING [mining] The negative queries are "NevisWealth", "cryptocurrency mining rig" and "holiday in Portugal".
docs/trade-offs-and-next-steps.md: ING 1
blocking findings (LENGTH, CONTRACTION): 0
(exit 0)

$ docker compose run --rm -T -v /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t60/checks:/checks:ro tools python /checks/link_check.py --pending=/checks/pending.txt docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md docs/trade-offs-and-next-steps.md
ok: docs/operations.md:14 -> #health
ok: docs/operations.md:14 -> #startup-check
ok: docs/operations.md:29 -> evaluation.md
ok: docs/operations.md:106 -> #logs
ok: docs/operations.md:174 -> #health
ok: docs/operations.md:206 -> ../meta/research/2026-12-01-search-api-architecture.md#21-clients
ok: docs/operations.md:256 -> configuration.md#logging
ok: docs/configuration.md:24 -> operations.md#logs
pending (link contract): docs/configuration.md:158 -> api.md#documents
ok: docs/configuration.md:176 -> operations.md#errors-in-detail
pending (link contract): docs/configuration.md:191 -> ../QUICKSTART.md
ok: docs/configuration.md:197 -> #redaction
ok: docs/evaluation.md:41 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/evaluation.md:67 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
pending (link contract): docs/examples.md:14 -> api.md#search
ok: docs/examples.md:56 -> trade-offs-and-next-steps.md#known-limitations
ok: docs/development.md:5 -> ../CLAUDE.md
ok: docs/development.md:14 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/development.md:15 -> ../meta/decisions/
ok: docs/development.md:21 -> ../.claude/skills/orchestrate/SKILL.md
ok: docs/trade-offs-and-next-steps.md:5 -> #trade-offs
ok: docs/trade-offs-and-next-steps.md:5 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:6 -> #known-limitations
ok: docs/trade-offs-and-next-steps.md:6 -> #next-steps
pending (link contract): docs/trade-offs-and-next-steps.md:7 -> ../QUICKSTART.md
ok: docs/trade-offs-and-next-steps.md:8 -> ../meta/research/2026-12-01-search-api-architecture.md
ok: docs/trade-offs-and-next-steps.md:9 -> ../meta/decisions/
ok: docs/trade-offs-and-next-steps.md:28 -> ../meta/decisions/ADR-0001-python-fastapi-stack.md
ok: docs/trade-offs-and-next-steps.md:44 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:45 -> ../meta/decisions/ADR-0002-postgres-pgvector-storage.md
ok: docs/trade-offs-and-next-steps.md:65 -> ../meta/decisions/ADR-0003-hybrid-search-strategy.md
ok: docs/trade-offs-and-next-steps.md:81 -> ../meta/decisions/ADR-0004-local-embedding-model.md
ok: docs/trade-offs-and-next-steps.md:83 -> ../meta/notes/2026-12-06-0022-brief-address-proof-example.md
ok: docs/trade-offs-and-next-steps.md:87 -> ../meta/notes/2026-12-08-0045-embedding-model-probe.md
ok: docs/trade-offs-and-next-steps.md:89 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:90 -> #evaluation-evidence
ok: docs/trade-offs-and-next-steps.md:102 -> ../meta/decisions/ADR-0005-unified-search-response.md
ok: docs/trade-offs-and-next-steps.md:117 -> ../meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md
ok: docs/trade-offs-and-next-steps.md:118 -> ../meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md
ok: docs/trade-offs-and-next-steps.md:119 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:135 -> ../meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md
ok: docs/trade-offs-and-next-steps.md:136 -> operations.md#startup-check
ok: docs/trade-offs-and-next-steps.md:149 -> ../meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md
ok: docs/trade-offs-and-next-steps.md:150 -> configuration.md#authentication
ok: docs/trade-offs-and-next-steps.md:166 -> ../meta/research/2026-12-01-search-api-architecture.md#44-absolute-relevance-check
ok: docs/trade-offs-and-next-steps.md:167 -> ../meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
ok: docs/trade-offs-and-next-steps.md:187 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:188 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:189 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:190 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:191 -> configuration.md#the-uses-line
ok: docs/trade-offs-and-next-steps.md:205 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:208 -> ../meta/decisions/ADR-0007-opensearch-single-store.md
ok: docs/trade-offs-and-next-steps.md:226 -> ../meta/decisions/ADR-0005-unified-search-response.md
pending (link contract): docs/trade-offs-and-next-steps.md:227 -> api.md
ok: docs/trade-offs-and-next-steps.md:237 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:238 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:239 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:240 -> ../meta/decisions/ADR-0010-selectable-embedding-model-bge-m3-through-ollama.md
ok: docs/trade-offs-and-next-steps.md:241 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:242 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:243 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:244 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0045-uses-expansion-probe.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:245 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:246 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:247 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:248 -> ../meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
ok: docs/trade-offs-and-next-steps.md:248 -> ../meta/notes/2026-12-08-0047-evaluation.md
ok: docs/trade-offs-and-next-steps.md:263 -> evaluation.md
ok: docs/trade-offs-and-next-steps.md:278 -> evaluation.md#the-similarity-threshold
ok: docs/trade-offs-and-next-steps.md:282 -> configuration.md#document-limits
ok: docs/trade-offs-and-next-steps.md:292 -> operations.md#logs
ok: docs/trade-offs-and-next-steps.md:306 -> operations.md#health
ok: docs/trade-offs-and-next-steps.md:313 -> operations.md#startup-check
links checked: 77, broken: 0, pending: 5
(exit 0)

$ grep -n ^# docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md:1:# Operations
docs/operations.md:3:## Developer workflow
docs/operations.md:44:## Running the stack
docs/operations.md:76:## Health
docs/operations.md:126:## Startup check
docs/operations.md:254:## Logs
docs/operations.md:296:## Errors in detail
docs/configuration.md:1:# Configuration
docs/configuration.md:9:## Logging
docs/configuration.md:27:## Request IDs
docs/configuration.md:43:## Redaction
docs/configuration.md:121:## Summaries
docs/configuration.md:143:## Document limits
docs/configuration.md:155:## The uses line
docs/configuration.md:164:## Authentication
docs/evaluation.md:1:# Evaluation
docs/evaluation.md:3:## Running an evaluation
docs/evaluation.md:25:## Recorded runs
docs/evaluation.md:43:## The similarity threshold
docs/examples.md:1:# Example queries
docs/development.md:1:# Development
docs/development.md:3:## Project rules
docs/development.md:17:## Agent workflow
docs/development.md:48:## Dependency upgrades
(exit 0)

```

### 5.3 Terms grep, the `make eval` default (phase 6) and `make check`

Script `final.sh`. Its first command, the STE check, is in 5.2: in this
capture, the `make` error line on stderr overwrote the start of the file,
so that section is left out here. The terms grep hits are code paths
(`app/bootstrap/...`) and the comments of a code block about the `api`
container; there are no hits in prose.

Before, from section 1: `make -n eval` wrote to
`meta/evaluation/0047/minilm-uses-true-run1`, and `make -n eval-report`
reported on `meta/evaluation/0047`, the runs before one chunk per uses
phrase.

```
$ grep -nEi \bthe app\b|the service\b|lexical|full-text|by meaning|vector search|closeness|cut-off|minimum score|\bLLM\b|uses expansion|\blaunch|bring up|spin up|shut down|\bwipe|bootstrap|\bcosine|\bdev stack|\bregister (a|the) client|\badd (a|the) client docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md:186:Both pipelines are versioned files in `app/bootstrap/resources/pipelines/`.
docs/operations.md:197:   `app/bootstrap/resources/mappings/`. Each alias has one mapping file. If
(exit 0)

$ grep -n \bthe api\b docs/operations.md docs/configuration.md docs/evaluation.md docs/examples.md docs/development.md
docs/operations.md:54:    make up     # creates .env with a random API key if it is missing, builds the api image,
docs/operations.md:55:                # starts the stack, waits for opensearch, ollama and the api
(exit 0)

$ grep -n make help\|eval Makefile
4:EVAL_COMPOSE := docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml
9:EVAL_RESULTS ?= meta/evaluation/local
14:.PHONY: help build env up down clean seed logs ps shell lint format typecheck test-unit test-component test-integration check lock eval eval-report
18:		'make help              List the targets' \
36:		'make eval              One evaluation run (DOCUMENT_USES_EXPANSION, RUN) on a fresh nevis-eval stack, written to EVAL_RESULTS (meta/evaluation/local)' \
37:		'make eval-report       Tables from every evaluation run in EVAL_RESULTS (meta/evaluation/local)'
99:eval:
104:		bash scripts/evaluation/memory.sh nevis-eval $(EVAL_OUT)/memory.tsv & sampler=$$!; \
105:		$(EVAL_ENV) $(EVAL_COMPOSE) run --rm tools python -m scripts.evaluation.run $(EVAL_OUT) $(EVAL_LIMIT); \
111:eval-report:
113:		echo "No evaluation runs in $(EVAL_RESULTS). Run make eval, or report on the recorded runs: make eval-report EVAL_RESULTS=meta/evaluation/0050"; \
115:	$(TOOLS) python -m scripts.evaluation.report $(EVAL_RESULTS)
(exit 0)

$ make help
make help              List the targets
make build             Build the dev and runtime images
make env               Create .env with a random API key (never overwrites)
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy
make down              Stop the stack, keeping data
make clean             Stop the stack and delete all data and models
make seed              Load the README example clients and documents into the running stack
make logs              Follow the service logs
make ps                Show service status
make shell             Shell in the tools container
make lint              ruff check and ruff format --check
make format            ruff format
make typecheck         mypy in strict mode
make test-unit         Unit tests
make test-component    Component tests
make test-integration  Integration tests against a separate stack; Ollama models are kept in nevis-test-ollama-models
make check             lint, typecheck, unit and component tests, 90% coverage minimum
make lock              Regenerate uv.lock after changing pyproject.toml
make eval              One evaluation run (DOCUMENT_USES_EXPANSION, RUN) on a fresh nevis-eval stack, written to EVAL_RESULTS (meta/evaluation/local)
make eval-report       Tables from every evaluation run in EVAL_RESULTS (meta/evaluation/local)
(exit 0)

$ make -n eval
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/local/minilm-uses-true-run1
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/local/minilm-uses-true-run1/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/local/minilm-uses-true-run1 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/local/minilm-uses-true-run1/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status
(exit 0)

$ make -n eval-report
ls meta/evaluation/local/*/run.json >/dev/null 2>&1 || { \
	echo "No evaluation runs in meta/evaluation/local. Run make eval, or report on the recorded runs: make eval-report EVAL_RESULTS=meta/evaluation/0050"; \
	exit 1; }
docker compose run --rm tools python -m scripts.evaluation.report meta/evaluation/local
(exit 0)

$ ls meta/evaluation
0047
0050
(exit 0)

$ make eval-report
No evaluation runs in meta/evaluation/local. Run make eval, or report on the recorded runs: make eval-report EVAL_RESULTS=meta/evaluation/0050
(exit 2)

$ git check-ignore -v meta/evaluation/local/minilm-uses-true-run1/run.json
.gitignore:20:/meta/evaluation/local/	meta/evaluation/local/minilm-uses-true-run1/run.json
(exit 0)

$ make eval-report EVAL_RESULTS=meta/evaluation/0050
docker compose run --rm tools python -m scripts.evaluation.report meta/evaluation/0050
## Quality

| Run | Default T | Errors at T (of judged) | Brief-example errors | Gap (lowest rel - highest irr) | Tuned T, errors, margin | Tuned on 0022's five -> errors on new |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 0.45 | 62 of 526 | 4 | 0.2807 - 1.0000 = -0.7193 | 0.564, 33, 0.0053 | 0.5636 (5 on 0022's) -> 28 of 418 |
| minilm-uses-true-run2 | 0.45 | 66 of 526 | 5 | 0.2391 - 1.0000 = -0.7609 | 0.564, 36, 0.0053 | 0.5636 (8 on 0022's) -> 28 of 418 |
| minilm-uses-true-run3 | 0.45 | 60 of 526 | 4 | 0.2261 - 1.0000 = -0.7739 | 0.569, 35, 0.0003 | 0.5593 (6 on 0022's) -> 31 of 418 |

## Latency

| Run | Uploads ok | Upload wall s (median / p90 / max) | summary_seconds | uses_seconds | save_seconds | Warm /search ms (median of 10) |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 25 of 25 | 6.02 / 7.21 / 8.02 | 4.12 / 5.42 / 5.78 | 1.13 / 1.85 / 2.42 | 0.540 / 1.046 / 1.129 | 24.5 |
| minilm-uses-true-run2 | 25 of 25 | 6.02 / 8.02 / 8.02 | 4.03 / 5.72 / 5.86 | 1.17 / 1.77 / 2.70 | 0.560 / 1.040 / 1.186 | 24.5 |
| minilm-uses-true-run3 | 25 of 25 | 6.02 / 8.02 / 8.02 | 4.06 / 5.74 / 5.87 | 1.14 / 1.77 / 1.87 | 0.737 / 1.085 / 1.189 | 25.2 |

## Memory (MiB, docker stats: last in phase (peak in phase))

| Run | ollama-1 idle | ollama-1 after_ingest | ollama-1 search | opensearch-1 idle | opensearch-1 after_ingest | opensearch-1 search |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 116 (116) | 1676 (1677) | 1676 (1676) | 3049 (3049) | 3249 (3249) | 3288 (3288) |
| minilm-uses-true-run2 | 116 (117) | 1673 (1673) | 1673 (1673) | 3065 (3065) | 3246 (3246) | 3301 (3302) |
| minilm-uses-true-run3 | 179 (179) | 1671 (1672) | 1671 (1671) | 3032 (3032) | 3197 (3197) | 3297 (3298) |

## Gap per query (lowest relevant - highest irrelevant)

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | -0.6471 | -0.6710 | -0.6621 |
| utility bill | 0.0703 | 0.0703 | 0.0703 |
| proof of address | -0.7013 | -0.6672 | -0.6869 |
| proof of residence | -0.1270 | -0.3302 | -0.2863 |
| proof of income | -0.5094 | -0.5094 | -0.5094 |
| evidence of earnings | -0.0089 | 0.0000 | 0.0000 |
| salary | -0.1161 | -0.0693 | 0.0000 |
| proof of identity | -0.5999 | -0.5999 | -0.5999 |
| identity document | -0.0191 | -0.0256 | -0.0779 |
| source of wealth | -0.1595 | -0.1595 | -0.2142 |
| tax document | 0.0409 | -0.1400 | 0.0898 |
| insurance cover | 0.5327 | 0.1474 | 0.1727 |
| bank statement | 0.0203 | 0.0203 | 0.0095 |
| electricity bill | 0.1413 | 0.1413 | 0.1413 |
| pension | 0.1349 | 0.1408 | 0.1508 |
| property sale | 0.2306 | 0.0748 | 0.2705 |
| rental agreement | 0.1959 | 0.2633 | 0.2909 |
| investment performance | 0.3080 | 0.2737 | 0.4129 |
| vehicle maintenance | 0.3598 | 0.1116 | 0.3598 |

## Documents returned at the default threshold, GET /search

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | 0001 0023 0017 0007 0003 0014 0013 0008 0011 | 0003 0007 0017 0012 0023 0011 0014 0006 0013 0008 | 0007 0006 0001 0023 0003 0014 0008 0013 0011 |
| utility bill | 0001 0017 | 0001 0017 0018 | 0001 0017 |
| NevisWealth | none | none | none |
| cryptocurrency mining rig | none | none | none |
| holiday in Portugal | none | none | none |

## Documents returned at the tuned threshold, the app's document query

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | 0001 0023 0017 0007 0003 0014 | 0003 0007 0017 0012 0023 0011 0014 | 0007 0006 0001 0023 0003 0014 |
| utility bill | 0001 | 0001 | 0001 |
| NevisWealth | none | none | none |
| cryptocurrency mining rig | none | none | none |
| holiday in Portugal | none | none | none |

## Errors

- **minilm-uses-true-run1** at 0.45: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0012 Mortgage offer (irrelevant, 0.4572); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4701); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5505); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5171); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4527); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); proof of income -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4778); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5419); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0013 Annual pension statement 2025 (irrelevant, 0.5027); proof of identity -> 0001 Electricity bill, March 2026 (irrelevant, 0.4595); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 0.4595); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 0.4577); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4562); proof of identity -> 0017 Gas bill, January 2026 (irrelevant, 0.4595); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4595); identity document -> 0007 Current account statement, February 2026 (irrelevant, 0.4760); identity document -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0004 Passport scan (irrelevant, 0.4926); tax document -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.5587); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5493); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5579); bank statement -> 0012 Mortgage offer (irrelevant, 0.4944); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5493); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5536); bank statement -> 0021 Car service invoice (irrelevant, 0.4895); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); bank statement -> 0024 Theatre booking confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865)
  - at the tuned 0.564: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4569); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
  - new 20 at 0022's tuned 0.5636: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
- **minilm-uses-true-run2** at 0.45: address proof -> 0001 Electricity bill, March 2026 (relevant, 0.2766); address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0001 Electricity bill, March 2026 (relevant, 0.3328); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0021 Car service invoice (irrelevant, 0.4701); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4572); proof of residence -> 0001 Electricity bill, March 2026 (relevant, 0.2391); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0021 Car service invoice (irrelevant, 0.5171); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5265); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4527); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5296); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.5367); proof of income -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4778); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5419); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); evidence of earnings -> 0017 Gas bill, January 2026 (irrelevant, 0.4670); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0013 Annual pension statement 2025 (irrelevant, 0.4559); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 0.4595); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4562); proof of identity -> 0017 Gas bill, January 2026 (irrelevant, 0.4595); proof of identity -> 0021 Car service invoice (irrelevant, 0.4595); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4577); identity document -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0010 Home contents insurance renewal (irrelevant, 0.4777); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); tax document -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.5587); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5485); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5579); bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4983); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5493); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5485); bank statement -> 0021 Car service invoice (irrelevant, 0.5493); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865); property sale -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5336); vehicle maintenance -> 0002 Garden maintenance notes (irrelevant, 0.6304)
  - at the tuned 0.564: address proof -> 0001 Electricity bill, March 2026 (relevant, 0.2766); address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.4610); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0001 Electricity bill, March 2026 (relevant, 0.3328); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.5059); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0001 Electricity bill, March 2026 (relevant, 0.2391); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4503); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5287); vehicle maintenance -> 0002 Garden maintenance notes (irrelevant, 0.6304)
  - new 20 at 0022's tuned 0.5636: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.4610); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.5059); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5287)
- **minilm-uses-true-run3** at 0.45: address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4701); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5505); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5171); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4843); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); proof of identity -> 0001 Electricity bill, March 2026 (irrelevant, 0.4595); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 1.0000); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5139); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4595); identity document -> 0003 Council tax bill 2026/27 (irrelevant, 0.4760); identity document -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.4760); identity document -> 0012 Mortgage offer (irrelevant, 0.4760); identity document -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5348); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.3043); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0004 Passport scan (irrelevant, 0.4926); tax document -> 0010 Home contents insurance renewal (irrelevant, 0.4777); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5493); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4668); bank statement -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5493); bank statement -> 0009 Payslip, March 2026 (irrelevant, 0.5526); bank statement -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4884); bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4983); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5687); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5687); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); bank statement -> 0024 Theatre booking confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865)
  - at the tuned 0.569: address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 1.0000); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4569); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.3043); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
  - new 20 at 0022's tuned 0.5593: address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5687); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5687); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)

## Stored uses lines

| Document | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| 0001 Electricity bill, March 2026 | ['Proof of payment', 'proof of address', 'billing information'] | ['Record of electricity usage', 'billing details', 'payment method'] | ['Proof of payment', 'proof of address', 'bill summary'] |
| 0002 Garden maintenance notes | ['Garden maintenance records', 'daily tasks', 'plant care instructions'] | ['Maintenance records', 'daily tasks', 'gardening log'] | ['Garden maintenance records', 'daily routine', 'plant care instructions'] |
| 0003 Council tax bill 2026/27 | ['Proof of address', 'proof of payment', 'record of charges'] | ['Proof of address', 'proof of payment', 'record of charges'] | ['Proof of payment', 'proof of address', 'proof of identity'] |
| 0004 Passport scan | ['Identification', 'travel authorization', 'document validity'] | ['Identification', 'travel authorization', 'passport validity'] | ['Identification', 'travel authorization', 'document validity'] |
| 0005 Portfolio review, first quarter 2026 | ['Portfolio performance analysis', 'investment strategy adjustment', 'financial report'] | ['Portfolio performance analysis', 'investment strategy adjustment', 'financial report'] | ['Record of investment performance', 'financial analysis', 'market recommendations'] |
| 0006 Assured shorthold tenancy agreement | ['Document type: Assured shorthold tenancy agreement'] | ['Proof of tenancy agreement', 'proof of rent', 'record of property details', 'protection of deposits', 'obligations of both parties'] | ['Proof of tenancy agreement', 'proof of rent', 'proof of payment', 'proof of address', 'proof of identity'] |
| 0007 Current account statement, February 2026 | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address', 'proof of identity'] | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address'] | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address'] |
| 0008 P60 End of Year Certificate, tax year to 5 April 2026 | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return preparation', 'claim tax credits'] | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return', 'claim tax credits'] | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return', 'claim tax credits'] |
| 0009 Payslip, March 2026 | ['Record of earnings', 'tax information', 'deductions', 'net pay'] | ['Record of earnings', 'tax information', 'deductions', 'net pay'] | ['Record of earnings', 'financial information', 'payroll details'] |
| 0010 Home contents insurance renewal | ['document renewal notification', 'premium details', 'policy information', 'policy renewal', 'insurance coverage'] | ['document renewal notice', 'policy details', 'premium information', 'no-claims discount', 'policy renewal process'] | ['document renewal notice', 'policy details', 'premium information', 'renewal process'] |
| 0011 HMRC tax calculation, 2024 to 2025 | ['Proof of income', 'proof of employment', 'record of transactions', 'record of tax payment', 'proof of identity'] | ['Proof of income', 'proof of employment', 'record of transactions', 'proof of address', 'proof of identity'] | ['Proof of income', 'proof of employment', 'record of transactions', 'tax calculation', 'repayment notice'] |
| 0012 Mortgage offer | ['Proof of income', 'proof of purchase', 'record of loan details', 'product fee information', 'mortgage offer details'] | ['Proof of income', 'proof of address', 'loan offer', 'mortgage terms', 'product fee'] | ['Proof of income', 'proof of identity', 'mortgage offer details', 'product fee', 'repayment charges'] |
| 0013 Annual pension statement 2025 | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate of future earnings'] | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate of retirement income'] | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate', 'guarantee'] |
| 0014 Driving licence, photocard | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] |
| 0015 Birth certificate | ['Identification', 'family history', 'registration record'] | ['Proof of identity', 'evidence of birth', 'family relationships', 'registration process'] | ['Proof of identity', 'record of birth', 'family history'] |
| 0016 Completion of sale, Flat 3, 22 Quayside | ['Proof of sale', 'completion date', "seller's ownership history", 'net proceeds', 'tax implications'] | ['Proof of sale', 'completion date', 'property details', "seller's ownership history", 'transaction details'] | ['Proof of sale', 'completion date', 'transaction details', "seller's ownership history", "buyer's identity"] |
| 0017 Gas bill, January 2026 | ['Proof of payment', 'proof of address', 'record of consumption'] | ['Proof of payment', 'proof of address', 'bill summary', 'financial record'] | ['Record of gas usage', 'billing information', 'payment details'] |
| 0018 Mobile phone bill, February 2026 | ['Record of payment', 'billing information', 'financial transaction'] | ['Record of mobile phone usage', 'payment', 'data usage', 'billing details'] | ['Record of mobile phone usage', 'payment details', 'data usage'] |
| 0019 Chickpea and spinach curry | ['Recipe', 'cooking instructions', 'food preparation'] | ['Recipe', 'cooking instructions', 'food preparation', 'meal planning'] | ['Recipe', 'cooking instructions', 'food preparation', 'recipe for curry'] |
| 0020 Team meeting notes, 3 March 2026 | ['Plan', 'task', 'decision', 'action', 'review'] | ['Plan', 'tasks', 'decisions', 'updates', 'meeting records'] | ['Plan', 'task', 'decision', 'action', 'review'] |
| 0021 Car service invoice | ['Record of vehicle maintenance', 'invoice details', 'payment history'] | ['Record of vehicle maintenance', 'proof of payment', 'invoice details'] | ['Record of vehicle maintenance', 'invoice details', 'payment method'] |
| 0022 School report, autumn term 2025 | ['Record of academic performance', 'behavior assessment', 'educational targets'] | ['Record of school performance', 'targets for improvement', 'teacher feedback'] | ['Record of academic performance', 'behavior assessment', 'targets for improvement'] |
| 0023 Gym membership confirmation | ['Proof of membership', 'proof of payment', 'record of gym classes', 'proof of address'] | ['Proof of membership', 'proof of payment', 'record of gym usage', 'proof of address'] | ['Proof of membership', 'proof of payment', 'record of gym usage', 'proof of address'] |
| 0024 Theatre booking confirmation | ['Proof of ticket purchase', 'proof of payment', 'performance details', 'exchange policy', 'theatre information'] | ['Proof of purchase', 'confirmation of event', 'schedule', 'ticket details', 'performance information'] | ['Proof of ticket purchase', 'confirmation of performance details', 'proof of payment', 'scheduling information'] |
| 0025 Stocks and shares ISA annual statement | ['Record of investment performance', 'tax-free returns', 'ISA allowance usage'] | ['Record of investment performance', 'tax-free returns', 'ISA allowance usage'] | ['Record of investment performance', 'tax-exempt gains', 'ISA allowance usage'] |
(exit 0)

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
===================== 1276 passed, 82 deselected in 49.56s =====================
(exit 0)

$ git status --short
 M .gitignore
 M Makefile
 M docs/configuration.md
 M docs/development.md
 M docs/evaluation.md
 M docs/examples.md
 M docs/operations.md
 M docs/trade-offs-and-next-steps.md
(exit 0)

```

### 5.4 Default `make eval-report`, stderr in order

```
$ make eval-report
No evaluation runs in meta/evaluation/local. Run make eval, or report on the recorded runs: make eval-report EVAL_RESULTS=meta/evaluation/0050
make: *** [Makefile:112: eval-report] Error 1
(exit 2)

```

`make eval-report` with no runs prints the message from the `Makefile`
guard and exits 2 (make's code for a failed recipe). The tools container
does not start. No `make eval` was run: it starts a stack.

## 6. Plan checks

| Plan check | Run? | Where | Result |
|---|---|---|---|
| 1. Baseline: `wc -l`, `ste_check.py`, headings | Yes | Section 1 | 557 lines; 77 blocking; headings listed |
| 2. Rewrite, read-through per file | Yes | Section 2 | Five files rewritten in the plan's order |
| 3. Fact map | Yes | Section 2 | Every paragraph mapped; no fact removed |
| 4. Sources for each fixed comment | Yes | Section 3 | 10 comments, each with a source |
| 5. `ste_check.py` | Yes | 5.1, 5.2 | 0 blocking; 6 listed findings kept with reasons (section 4) |
| 5. `link_check.py --pending=…` | Yes | 5.1, 5.2 | 0 broken, 5 pending (lane A contract) |
| 5. Anchors unchanged for the contract | Yes | Sections 1 and 5.1 | All contract anchors kept |
| 5. Terms grep | Yes | 5.1, 5.3 | No hits in prose |
| 5. `make check` | Yes | 5.3 | Exit 0, 1276 passed, 100% |
| 6. `make -n eval`, `make -n eval-report` before and after | Yes | Section 1, 5.3 | `0047` before, `local` after, with the guard |
| 6. `make eval-report` with no runs | Yes | 5.3, 5.4 | Message, exit 2 |
| 6. `make eval-report EVAL_RESULTS=meta/evaluation/0050` | Yes | 5.3 | Tables for the three runs, exit 0 |
| 6. `git check-ignore` on the new folder | Yes | 5.3 | Ignored by `.gitignore:20` |
| 7. Trade-offs fix, STE and link check | Yes | 5.1, 5.2 | 0 blocking, 0 broken |
