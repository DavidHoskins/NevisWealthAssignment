# Example queries

Real responses from a fresh dev stack after `make clean`, `make up` and
`make seed`, which loads `data/seed.json`: three clients and four
documents. The clients are John Doe (`john.doe@neviswealth.com`), Anika
Patel, and Mary Smith, whose description is "Sent a utility bill as proof
of her new address". The documents are Anika's electricity bill with her
name and address, a passport scan, a portfolio review and garden notes.
The searches were run at the default 0.56 threshold. How search works is
in the [README](../README.md#search).

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=NevisWealth'

```json
[
  {"type": "client", "client": {"id": "1607a9d8-…", "first_name": "John", "last_name": "Doe",
    "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth",
    "social_links": ["https://www.linkedin.com/in/johndoe"]}}
]
```

The email is split into words, so `neviswealth` matches its domain.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=address%20proof'

```json
[
  {"type": "client", "client": {"id": "75d354ad-…", "first_name": "Mary", "last_name": "Smith",
    "email": "mary.smith@example.com",
    "description": "Sent a utility bill as proof of her new address", "social_links": []}},
  {"type": "document", "document": {"id": "989c5cf1-…", "client_id": "d162f74c-…",
    "title": "Electricity bill, March 2026", "created_at": "2026-12-08T21:23:08.890499Z",
    "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh …"}}
]
```

Mary matches on her description's words. The bill can only match by
meaning, through a phrase of the LLM's uses line, so whether it is
returned varies from upload to upload. Here it was: the model gave the
bill "Proof of payment, proof of address, bill summary", and its best
chunk reached a cosine of 0.948. When the line names no "proof of
address", the bill isn't returned: in an earlier run the line was "Record
of electricity usage, billing details, payment method", and the closest
phrase reached 0.277. See
[Known limitations](../README.md#known-limitations).

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=utility%20bill'

```json
[
  {"type": "client", "client": {"id": "75d354ad-…", "first_name": "Mary", "last_name": "Smith",
    "email": "mary.smith@example.com",
    "description": "Sent a utility bill as proof of her new address", "social_links": []}},
  {"type": "document", "document": {"id": "989c5cf1-…", "client_id": "d162f74c-…",
    "title": "Electricity bill, March 2026", "created_at": "2026-12-08T21:23:08.890499Z",
    "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh …"}}
]
```

Mary matches on her description's words. The bill matches by meaning: it
never says "utility", so the keywords don't match, but its best chunk
scores 0.572, just over the 0.56 threshold.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'

```json
[]
```

No word matches and no document chunk reaches the 0.56 threshold (the
closest, in the passport scan, scores 0.236).
