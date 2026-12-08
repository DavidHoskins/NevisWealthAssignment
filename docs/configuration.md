# Configuration

The api is configured with environment variables, validated at startup
(`app/config.py`). `.env.example` lists each one with its default. To change
one, set it in `.env` and run `make up`. An invalid value stops the api;
`make logs` shows which variable is wrong, named in lower case (e.g.
`opensearch_startup_timeout_seconds`).

## Logging

The api logs JSON lines to stdout (`make logs`), one per record, uvicorn's
included. Each line has `timestamp` (UTC, ISO 8601), `level`, `logger`,
`event` (the message), `request_id` and any context fields. A record logged
with an exception carries its traceback in `exception`; a failed startup or
shutdown is logged by uvicorn with its traceback as text in `event`.
`LOG_LEVEL` is one of `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`
(default `INFO`). OpenSearch's and httpx's own loggers stay at `WARNING` or
above at any level, because they write request bodies. An invalid setting
stops the api before logging is set up, so that error is plain text. It
names the variable but never shows its value.

The log lines the api writes for requests, documents, clients and errors
are listed in [Operations](operations.md#logs).

## Request IDs

Every response carries an `X-Request-ID` header. A request's own
`X-Request-ID` is kept if it is 1 to 64 letters, digits, `-` or `_` (a
UUID qualifies); otherwise a new UUID is generated. Every log line written
while the request is handled has that ID as `request_id`; other lines have
`null`. A valid ID that matches a redaction pattern (one that looks like a
phone, card or IBAN number) comes back unchanged in the header but is
logged as `[REDACTED]`. uvicorn's access log is off: instead, one
`Request handled` line per request gives `method`, `path` (never the query
string), `status` and `duration_ms`.

## Redaction

Every log line, uvicorn's and the libraries' included, passes through a
redaction filter that replaces personal data and secrets it recognises by
field name or by pattern. It can't recognise a name in free text, such as
a name formatted into a message or in a request path: the logged `path` is
text the client chose. `LOG_REDACT_FIELDS` lists context field
names, comma-separated, each with an optional strategy (`name:strategy`):

- `mask`: an email keeps its first character and domain
  (`j***@neviswealth.com`); any other value is redacted.
- `redact` (the default): `[REDACTED]`.
- `hash`: `hmac-sha256:<hex>`, the same for the same value, so lines can be
  linked. It needs `LOG_REDACT_HMAC_KEY`, or the api won't start.

Names match in any case, with `-` read as `_` and a dotted name by its
first part (`email.parts` as `email`), in nested objects, lists,
dataclasses and pydantic models too. A blank name, an unknown strategy or
a repeated name stops the api. The default is
`email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,embedding_chunks,q,query,query_text`.
Setting the variable replaces the whole list; dropping `q`, `query` and
`query_text` logs search queries, for relevance tuning only. Credentials
are always redacted, whatever the list says: `x_api_key` (the API key
header), `api_key`, `api_keys`, `apikey`, `authorization`, `cookie`,
`set_cookie`, `token`, `secret`, any name containing `password`, and any
name ending in `_token`, `_secret` or `_api_key` (`access_token`). A
two-item list or tuple whose first item is one of these names, such as a
header pair `("x-api-key", key)`, has its second item redacted; any other
pair, such as `("first_name", "asc")`, is walked as a list. A message
argument that is a dict, list, tuple, set, dataclass or pydantic model is
walked the same way before the message is rendered, so
`logger.info("%s", {"X-API-Key": key})` doesn't show the key.

Patterns are also applied to the message, tracebacks, stack text and every
string in the context; other objects are turned into their text first:

- A URL's `user:password@` becomes `[REDACTED]@`, for any host.
- An email, with `@` or `%40`, is masked. Only ASCII letters, digits and
  `._%+-` are matched, in any case, and the domain needs a dot.
- An IBAN, in upper case only, becomes `[REDACTED]`.
- A card number becomes `[REDACTED]`: 13 to 19 digits starting with 2 to
  6, contiguous or in groups of four (single spaces or `-`), that pass the
  Luhn check.
- A phone number becomes `[REDACTED]`: 9 to 15 digits (E.164) that start
  with `+`, `%2B` or a `0` followed by a digit, with single spaces, `-` or
  a bracketed group such as `(0)` between digits; or a North American
  `(415) 555-2671` or `415-555-2671`. Any other digit run without such a
  prefix, plain or space-separated, isn't a phone number: `0441234567` is
  redacted, `441234567`, `took 123456789 ns` and `ports 9200 9300 5601`
  are kept.
- A card or phone number isn't matched inside a word, after `.`, `-` or `+`, or before a
  letter, `-`, or `.` or `:` and a digit, which keeps IP addresses, ports,
  timestamps, UUIDs and hashes.

An `int` or `float` in the context is kept as it is. A number formatted
into the message is text, and goes through the patterns like any other.

A line that can't be redacted is replaced by
`Log record could not be redacted`.

## Summaries

A document's summary comes from Ollama's `SUMMARY_MODEL` with
`SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS` (150, below
`SUMMARY_NUM_CTX`) and `SUMMARY_TEMPERATURE` (0.2, 0 to 2), within
`SUMMARY_TIMEOUT_SECONDS` (110). Input too long for the context is
refused, never cut (`502`). A summary that runs out of room
(`SUMMARY_MAX_TOKENS`, or the end of the context) is cut back to its last
full sentence. A sentence counts as full only if whitespace follows it, so
a complete last sentence with nothing after it is dropped, and a reply that
is one such sentence is a `502`. A summary with no full sentence, or an
empty one, is a `502`. Ollama refusing the connection, or a host name that
can't be resolved, is a `503`; a connect that hangs is a `504` after
`SUMMARY_TIMEOUT_SECONDS`.

## Document limits

A document's `title` is at most 200 characters and its `content` at most
`DOCUMENT_CONTENT_MAX_CHARS` (20000), counted on the text as sent and again
after NFC normalisation. Longer content is refused with `422`, never cut.
The api refuses to start if `REQUEST_BODY_MAX_BYTES` can't hold the largest
body at the cap (`12 × (200 + cap) + 25` bytes), or if the cap with a full
title can exceed the `documents` index's analyser token limit
(`index.analyze.max_token_count`, 25000).

## The uses line

`DOCUMENT_USES_EXPANSION` (default `true`) turns the uses line on or off
(see [Documents](../README.md#documents)). With `false`, an upload makes no
uses call and stores no `uses` field, so no uses chunk is embedded;
everything else is unchanged. It applies to documents uploaded while it is
set, so compare the two modes on documents uploaded in each.

## Authentication

`API_KEYS` is a comma-separated list of keys, so a key can be rotated with
an overlap. Each key is trimmed and must be visible ASCII characters (no
spaces). An unset, empty or malformed value, such as a blank entry, stops
the api with an error naming `api_keys`, never the value. The `.env` that
`make env` or `make up` creates holds one random key.

The header is compared with every key in constant time. A body whose
`Content-Length` is over `REQUEST_BODY_MAX_BYTES` gets `413` before
anything else (see [Errors in detail](operations.md#errors-in-detail) for streamed
bodies).
FastAPI reads the body before it checks the key, so a body it can't read or
parse (malformed JSON, invalid UTF-8) gets `400` even without a key, and an
unknown path or a wrong method gets `404` or `405`. Any other request to a
business endpoint without a valid key gets `401` before it is validated. A
test fails if an operation in the OpenAPI document, other than
`GET /health`, lacks the key. Routes left out of OpenAPI aren't checked:
`include_in_schema=False`, `app.add_route`, `app.mount` and websockets.

The `.env.example` placeholder, `replace-with-a-random-key`, is accepted as
a real key. Copying `.env.example` to `.env`, as the README's Quick start
does without make, is for local use only: the stack listens on 127.0.0.1.
Anywhere else, use `make env` or set a random key.

Keys are never logged: the header and the setting are always redacted (see
[Redaction](#redaction)).
