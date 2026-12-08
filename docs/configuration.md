# Configuration

Environment variables configure the API. The API validates them at
startup (`app/config.py`). `.env.example` lists each variable with its
default. To change one, set it in `.env` and run `make up`. An invalid
value stops the API. `make logs` shows the wrong variable, by its name in
lower case (for example `opensearch_startup_timeout_seconds`).

## Logging

The API writes JSON lines to stdout (`make logs`), one line for each
record. This includes the lines of uvicorn. Each line has `timestamp`
(UTC, ISO 8601), `level`, `logger`, `event` (the message), `request_id` and
any context fields. A record with an exception has its traceback in
`exception`. When startup or shutdown fails, uvicorn logs the traceback as
text in `event`.

`LOG_LEVEL` is one of `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`
(default `INFO`). The loggers of OpenSearch and httpx stay at `WARNING` or
higher at any level, because they write request bodies. An invalid setting
stops the API before the logging starts, so that error is plain text. The
error names the variable, but never shows its value.

[Operations](operations.md#logs) lists the log lines that the API writes
for requests, documents, clients and errors.

## Request IDs

Every response has an `X-Request-ID` header. The API keeps the
`X-Request-ID` of the request if it has 1 to 64 letters, digits, `-` or
`_`. A UUID agrees with this rule. If not, the API makes a new UUID. Each
log line that the API writes for the request has that ID as `request_id`.
Other lines have `null`.

A valid ID can look like a phone, card or IBAN number, and so match a
redaction pattern. Then the header shows the ID unchanged, but the log
shows `[REDACTED]`.

The access log of uvicorn is off. Instead, one `Request handled` line for
each request gives `method`, `path`, `status` and `duration_ms`. `path`
never includes the query string.

## Redaction

Every log line, also the lines of uvicorn and the libraries, goes through
a redaction filter. The filter replaces personal data and secrets that it
recognises by field name or by pattern. It cannot recognise a name in free
text, for example a name in a message or in a request path. The logged
`path` is text that the client chose.

`LOG_REDACT_FIELDS` lists context field names, with commas between them.
Each name can have a strategy (`name:strategy`):

- `mask`: an email keeps its first character and its domain
  (`j***@neviswealth.com`). The filter redacts any other value.
- `redact` (the default): `[REDACTED]`.
- `hash`: `hmac-sha256:<hex>`. The same value gives the same hash, so you
  can link lines. It needs `LOG_REDACT_HMAC_KEY`, or the API does not
  start.

Names match in any case. The filter reads `-` as `_`, and a dotted name by
its first part (`email.parts` as `email`). Names match in nested objects,
lists, dataclasses and pydantic models too. A blank name, an unknown
strategy or a repeated name stops the API. The default is
`email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,embedding_chunks,q,query,query_text`.

When you set the variable, your value replaces the whole list. Without
`q`, `query` and `query_text` in the list, the log shows search queries.
Use this only to tune relevance.

The filter always redacts credentials, whatever the list says:

- `x_api_key` (the API key header), `api_key`, `api_keys`, `apikey`,
  `authorization`, `cookie`, `set_cookie`, `token` and `secret`;
- any name that contains `password`;
- any name that ends in `_token`, `_secret` or `_api_key`
  (`access_token`).

A list or tuple of two items can have one of these names as its first
item, such as a header pair `("x-api-key", key)`. The filter redacts its
second item. The filter walks any other pair, such as
`("first_name", "asc")`, as a list. A message argument can be a dict,
list, tuple, set, dataclass or pydantic model. The filter walks it in the
same way before it renders the message. So
`logger.info("%s", {"X-API-Key": key})` does not show the key.

The filter also applies patterns to the message, the tracebacks, the stack
text and every string in the context. It turns other objects into text
first:

- A URL's `user:password@` becomes `[REDACTED]@`, for any host.
- An email, with `@` or `%40`, becomes masked. The pattern matches only
  ASCII letters, digits and `._%+-`, in any case. The domain must have a
  dot.
- An IBAN, in upper case only, becomes `[REDACTED]`.
- A card number becomes `[REDACTED]`. A card number has 13 to 19 digits
  and starts with 2 to 6. The digits are contiguous or in groups of four,
  with single spaces or `-` between the groups. They must pass the Luhn
  check.
- A phone number becomes `[REDACTED]`. It has 9 to 15 digits (E.164), and
  starts with `+`, `%2B`, or a `0` followed by a digit. Single spaces, `-`
  or a group in brackets, such as `(0)`, can be between digits. A North
  American number, `(415) 555-2671` or `415-555-2671`, also matches. Any
  other digit run without such a prefix, plain or with spaces, is not a
  phone number. So the filter redacts `0441234567`, but keeps `441234567`,
  `took 123456789 ns` and `ports 9200 9300 5601`.
- The filter does not match a card or phone number in these positions:
  - inside a word;
  - after `.`, `-` or `+`;
  - before a letter or `-`;
  - before `.` or `:` and a digit.

  So it keeps IP addresses, ports, timestamps, UUIDs and hashes.

The filter keeps an `int` or `float` in the context as it is. A number in
the message is text, and goes through the patterns like all other text.

If the filter cannot redact a line, it writes
`Log record could not be redacted` in its place.

## Summaries

The summary model (`SUMMARY_MODEL` in Ollama) writes the summary of a
document, with these settings:

- `SUMMARY_NUM_CTX` (8192);
- `SUMMARY_MAX_TOKENS` (150, less than `SUMMARY_NUM_CTX`);
- `SUMMARY_TEMPERATURE` (0.2, from 0 to 2);
- `SUMMARY_TIMEOUT_SECONDS` (110), the time limit.

The API refuses input that is too long for the context, and never cuts it
(`502`). A summary can run out of room, at `SUMMARY_MAX_TOKENS` or at the
end of the context. The API then cuts it back to its last full sentence.
A sentence is full only if whitespace follows it. So the API drops a
complete last sentence with nothing after it. A reply that is one such
sentence is a `502`. A summary with no full sentence, or an empty summary,
is a `502`.

When Ollama refuses the connection, or the host name does not resolve, the
answer is `503`. A connection that hangs gives `504` after
`SUMMARY_TIMEOUT_SECONDS`.

## Document limits

The `title` of a document has at most 200 characters. Its `content` has at
most `DOCUMENT_CONTENT_MAX_CHARS` (20000) characters. The API counts the
text as sent, and again after NFC normalisation. It refuses longer content
with `422`, and never cuts it. The API does not start in these conditions:

- `REQUEST_BODY_MAX_BYTES` cannot hold the largest body at the cap
  (`12 × (200 + cap) + 25` bytes);
- the cap with a full title can exceed the analyser token limit of the
  `documents` index (`index.analyze.max_token_count`, 25000).

## The uses line

`DOCUMENT_USES_EXPANSION` (default `true`) controls the uses line (see
[Documents](api.md#documents)). With `false`, an upload makes no uses call
and stores no `uses` field. So the API embeds no uses chunk, and all else
stays the same. The setting applies to the documents that you upload while
it is set. To compare the two modes, upload the documents again in each
mode.

## Authentication

`API_KEYS` is a list of keys, with commas between them. So you can rotate
a key with an overlap. The API trims each key. A key must have only
visible ASCII characters, with no spaces. An unset, empty or malformed
value, such as a blank entry, stops the API. The error names `api_keys`,
never the value. The `.env` from `make env` or `make up` holds one random
key.

The API compares the header with every key in constant time. A body with
a `Content-Length` over `REQUEST_BODY_MAX_BYTES` gets `413` before all
other checks. For streamed bodies, see
[Errors in detail](operations.md#errors-in-detail).

FastAPI reads the body before the API checks the key. So a body that
FastAPI cannot read or parse gets `400`, also without a key. Examples are
malformed JSON and invalid UTF-8. An unknown path gets `404`, and a wrong
method gets `405`, also without a key. Any other request to a business
endpoint without a valid key gets `401` before validation.

A test fails if an operation in the OpenAPI document, other than
`GET /health`, does not require the key. The test does not check routes
outside OpenAPI: `include_in_schema=False`, `app.add_route`, `app.mount`
and websockets.

The API accepts the `.env.example` placeholder,
`replace-with-a-random-key`, as a real key. The
[quick start](../QUICKSTART.md) copies `.env.example` to `.env` on the
path without `make`. That copy is for local use only, because the stack
listens on 127.0.0.1. On other computers, use `make env` or set a random
key.

The log never shows keys. The filter always redacts the header and the
setting (see [Redaction](#redaction)).
