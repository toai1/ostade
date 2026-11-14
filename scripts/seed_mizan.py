"""Seed Ostade with a handful of demo lawyers and legal posts.

Run it against a running Ostade backend:

    python scripts/seed_mizan.py [--base http://127.0.0.1:9876]

All demo accounts use the password  mizan12345  and are safe to delete.
The script is idempotent: existing accounts are logged into instead of recreated.
"""
import argparse
import json
import urllib.error
import urllib.request
import uuid

LAWYERS = [
    {
        "email": "amina@mizan.demo", "username": "amina.benali", "full_name": "Amina Benali",
        "headline": "Family law & mediation", "bar_number": "DZ-2019-4471",
        "jurisdiction": "Algeria", "location": "Algiers",
        "practice_areas": ["Family law", "Mediation", "Child custody"],
    },
    {
        "email": "karim@mizan.demo", "username": "karim.haddad", "full_name": "Karim Haddad",
        "headline": "Corporate, tax & compliance", "bar_number": "DZ-2015-1180",
        "jurisdiction": "Algeria", "location": "Oran",
        "practice_areas": ["Corporate law", "Tax", "Compliance"],
    },
    {
        "email": "yasmine@mizan.demo", "username": "yasmine.zerrouki", "full_name": "Yasmine Zerrouki",
        "headline": "Criminal defence & human rights", "bar_number": "DZ-2021-3092",
        "jurisdiction": "Algeria", "location": "Constantine",
        "practice_areas": ["Criminal defence", "Human rights"],
    },
    {
        "email": "nadia@mizan.demo", "username": "nadia.farsi", "full_name": "Nadia Farsi",
        "headline": "IP, technology & data contracts", "bar_number": "DZ-2016-2213",
        "jurisdiction": "Algeria", "location": "Algiers",
        "practice_areas": ["Intellectual property", "Technology", "Data protection"],
    },
    {
        "email": "omar@mizan.demo", "username": "omar.tayeb", "full_name": "Omar Tayeb",
        "headline": "Immigration & labour law", "bar_number": "FR-2017-8842",
        "jurisdiction": "France", "location": "Lyon",
        "practice_areas": ["Immigration", "Labour law"],
    },
]

POSTS = [
    {
        "author": "amina.benali",
        "category": "Case law",
        "title": "Custody: the child-interest test now prevails in practice",
        "body": (
            "The Court of Cassation reaffirmed last month that the welfare of the child prevails over the preference "
            "of either parent. In drafting submissions, I now attach a short chronology of the child's schooling and "
            "medical care — judges have responded well to it. Curious how colleagues handle the evidentiary side of this."
        ),
    },
    {
        "author": "karim.haddad",
        "category": "Contract",
        "title": "Clause to watch in distribution agreements",
        "body": (
            "Three disputes this year turned on the same wording: an exclusive territory defined by reference to the "
            "distributor's registered office rather than the actual sales region. If you draft distribution contracts, "
            "define the territory by map or by named wilayas, never by reference to a party's address."
        ),
    },
    {
        "author": "yasmine.zerrouki",
        "category": "Court practice",
        "title": "Practical note on pre-trial detention reviews",
        "body": (
            "Reminder for colleagues appearing in criminal matters: the review request must be filed in writing with "
            "the registry, not raised orally at the hearing. I lost two weeks on this in September. Filing the written "
            "request and keeping a stamped copy has fixed it every time since."
        ),
    },
    {
        "author": "nadia.farsi",
        "category": "Legal update",
        "title": "Data processing clauses after the new guidance",
        "body": (
            "The new guidance on cross-border transfers requires a named contact for data subjects in the contract "
            "itself. Most templates I review still point to a generic support address. Small edit, but it is the first "
            "thing a regulator checks."
        ),
    },
    {
        "author": "omar.tayeb",
        "category": "Question",
        "title": "Recognising a foreign divorce in a labour-law file",
        "body": (
            "A client's spousal benefits depend on recognising a divorce granted abroad. Has anyone obtained exequatur "
            "in an expedited procedure for this purpose? Any practical route would help — the labour hearing is in six weeks."
        ),
    },
]

COMMENTS = [
    ("karim.haddad", 1, "The chronology approach works. I also include the school's attendance certificate — it settles most arguments quickly."),
    ("nadia.farsi", 1, "Useful. Do you attach it as an annex to the submissions or file it separately with the registry?"),
    ("amina.benali", 3, "Same issue in family matters. A stamped copy of everything filed is now standard in my office."),
    ("yasmine.zerrouki", 2, "Agreed on the territory wording. I also add a fallback clause for the post-termination period."),
    ("amina.benali", 4, "The named contact point is also a requirement in the family mediation agreements we file."),
]

LIKES = [
    ("amina.benali", 2), ("yasmine.zerrouki", 2), ("nadia.farsi", 2),
    ("karim.haddad", 1), ("omar.tayeb", 1),
    ("nadia.farsi", 3), ("amina.benali", 3),
    ("karim.haddad", 4), ("omar.tayeb", 4),
    ("yasmine.zerrouki", 5),
]


def request(base, path, method="GET", body=None, token=None, form=None):
    """Call the API. ``form`` sends multipart/form-data (feed posts)."""
    url = f"{base}{path}"
    data = None
    headers = {}
    if form is not None:
        boundary = f"----OstadeSeed{uuid.uuid4().hex}"
        chunks = []
        for key, value in form.items():
            chunks.append(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'
            )
        chunks.append(f"--{boundary}--\r\n")
        data = "".join(chunks).encode("utf-8")
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method)
    for key, value in headers.items():
        req.add_header(key, value)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode() or "{}")
    except urllib.error.HTTPError as err:
        detail = err.read().decode()
        return {"__error__": err.code, "detail": detail}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:9876")
    args = parser.parse_args()
    base = args.base.rstrip("/")

    tokens = {}
    for lawyer in LAWYERS:
        payload = {**lawyer, "password": "mizan12345"}
        result = request(base, "/api/auth/register", "POST", payload)
        if "__error__" in result:
            result = request(base, "/api/auth/login", "POST", {"email": lawyer["email"], "password": "mizan12345"})
        if "__error__" in result:
            print(f"  ! could not create {lawyer['username']}: {result['detail'][:120]}")
            continue
        tokens[lawyer["username"]] = result["access_token"]
        print(f"  + lawyer {lawyer['username']}")

    post_ids = {}
    for post in POSTS:
        token = tokens.get(post["author"])
        if not token:
            continue
        fields = {"title": post["title"], "body": post["body"], "category": post["category"]}
        result = request(base, "/api/feed", "POST", token=token, form=fields)
        if "post" in result:
            post_ids[post["author"]] = result["post"]["id"]
            print(f"  + post {result['post']['id']}: {post['title'][:50]}")

    order = [p["author"] for p in POSTS if p["author"] in post_ids]
    for username, index in LIKES:
        token = tokens.get(username)
        if not token or index > len(order):
            continue
        request(base, f"/api/feed/{post_ids[order[index - 1]]}/like", "POST", None, token)

    for username, index, text in COMMENTS:
        token = tokens.get(username)
        if not token or index > len(order):
            continue
        request(base, f"/api/feed/{post_ids[order[index - 1]]}/comments", "POST", {"body": text}, token)

    print("Seeded. Demo password for every account: mizan12345")


if __name__ == "__main__":
    main()
