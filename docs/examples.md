# Example queries

These are real responses from a fresh stack after `make clean`, `make up`
and `make seed`. `make seed` loads `data/seed.json`: three clients and four
documents. The clients are:

- John Doe (`john.doe@neviswealth.com`);
- Anika Patel;
- Mary Smith, whose description is "Sent a utility bill as proof of her
  new address".

The documents are Anika's electricity bill with her name and address, a
passport scan, a portfolio review and garden notes. The searches used the
default threshold, 0.56. [Search](api.md#search) explains how search
works.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=NevisWealth'

```json
[
  {"type": "client", "client": {"id": "1607a9d8-…", "first_name": "John", "last_name": "Doe",
    "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth",
    "social_links": ["https://www.linkedin.com/in/johndoe"]}}
]
```

The API splits the email into words, so `neviswealth` matches its domain.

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

Mary matches on the words of her description. The bill can match only
through semantic search, on a phrase of its uses line. The summary model
writes the uses line at each upload, so the result can change from upload
to upload.

- In this run, the uses line was "Proof of payment, proof of address,
  bill summary". The best chunk of the bill had a similarity of 0.948, and
  the bill was in the results.
- In an earlier run, the uses line was "Record of electricity usage,
  billing details, payment method". Its closest phrase had a similarity of
  0.277, and the bill was not in the results.

These are observations from two recorded runs, not a rule for all
uploads. See
[Known limitations](trade-offs-and-next-steps.md#known-limitations).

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

Mary matches on the words of her description. The bill matches through
semantic search. The bill does not contain the word "utility", so keyword
search does not match it. But its best chunk has a similarity of 0.572,
just over the 0.56 threshold.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'

```json
[]
```

No word matches, and no document chunk reaches the 0.56 threshold. The
closest chunk, in the passport scan, has a similarity of 0.236.
