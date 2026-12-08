# Example queries

Real responses from a fresh dev stack (`make clean`, `make up`) holding
three clients and four documents. The clients are John Doe
(`john.doe@neviswealth.com`), Anika Patel, and Mary Smith, whose
description is "Sent a utility bill as proof of her new address". The
documents are Anika's electricity bill with her name and address, a
passport scan, a portfolio review and garden notes, from
`data/evaluation/documents.json`. The searches were run at the 0.56
threshold (and gave the same results at 0.45). How search works is in the
[README](../README.md#search).

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=NevisWealth'

```json
[
  {"type": "client", "client": {"id": "bb9f6490-…", "first_name": "John", "last_name": "Doe",
    "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth",
    "social_links": ["https://www.linkedin.com/in/johndoe"]}}
]
```

The email is split into words, so `neviswealth` matches its domain.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=address%20proof'

```json
[
  {"type": "client", "client": {"id": "4fedc5ae-…", "first_name": "Mary", "last_name": "Smith",
    "email": "mary.smith@example.com",
    "description": "Sent a utility bill as proof of her new address", "social_links": []}}
]
```

Mary matches on her description's words. The bill can only match by
meaning, through a phrase of the LLM's uses line, so whether it is
returned varies from upload to upload. Here it wasn't: the model gave the
bill "Record of electricity usage, billing details, payment method", with
no "proof of address", and the closest phrase reached a cosine of 0.277.
When the line does name "proof of address", that phrase alone scores
0.948 and the bill is returned. See
[Known limitations](../README.md#known-limitations).

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=utility%20bill'

```json
[
  {"type": "client", "client": {"id": "4fedc5ae-…", "first_name": "Mary", "last_name": "Smith",
    "email": "mary.smith@example.com",
    "description": "Sent a utility bill as proof of her new address", "social_links": []}},
  {"type": "document", "document": {"id": "f374ce11-…", "client_id": "5f58162a-…",
    "title": "Electricity bill, March 2026", "created_at": "2026-12-08T19:15:35.834817Z",
    "summary": "Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh …"}}
]
```

Mary matches on her description's words. The bill matches by meaning: it
never says "utility", so the keywords don't match, but its title-and-content
chunk scores 0.58.

    curl -H "X-API-Key: <key>" 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'

```json
[]
```

No word matches and no document chunk reaches the 0.56 threshold.
