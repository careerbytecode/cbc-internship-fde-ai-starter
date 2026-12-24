"""Practice client of the Forward Deployed AI Engineer internship (CareerByteCode). Plain Python 3, nothing to install, offline.
Every set (1-20) is a client company that bought an AI help agent. Like a real client it has: a messy ticket export
(tickets_csv), a small order API that needs a key and sometimes says "slow down" (api), a help-centre knowledge base (kb),
and staff questions with the right answer (questions). You deploy the agent INTO this setup, prove it works and hand it over.
llm() is an offline stand-in for a model; set LLM_API_URL, LLM_API_KEY and LLM_MODEL to use a real OpenAI-compatible one."""
import json, os, random, re, urllib.request

CLIENTS = ["Nova Logistics", "Bluepeak Couriers", "Orbit Home Services", "Kaveri Clinics", "Lotus Travels", "Pinecone Foods",
           "Riverstone Insurance", "Sunrise Schools", "Coral Electronics", "Indigo Fitness", "Maple Furniture", "Zenith Telecom",
           "Banyan Pharmacy", "Falcon Cabs", "Quartz Banking Desk", "Marigold Events", "Summit Hostels", "Neem Organics",
           "Harbor Repairs", "Aster Fashion"]
CITIES = ["Chennai", "Madurai", "Bengaluru", "Coimbatore", "Pune", "Hyderabad", "Kochi", "Mumbai", "Delhi", "Jaipur",
          "Lucknow", "Kolkata", "Ahmedabad", "Mysuru", "Trichy", "Chandigarh", "Indore", "Goa", "Vizag", "Puducherry"]
TOPICS = {  # topic: (help-centre article, words customers use)
    "refund": ("Refunds are paid back to the same card or UPI within 5 working days after we receive the item.", ["refund", "money back", "return my money"]),
    "delivery": ("Orders are delivered in 2 to 4 working days. Track any order with its order number on the Track page.", ["delivery", "where is my order", "not delivered", "late"]),
    "cancel": ("You can cancel an order for free until it is packed. After packing, use a return instead.", ["cancel", "stop my order"]),
    "address": ("Change the delivery address from My orders until the order is packed.", ["address", "wrong address", "change address"]),
    "payment": ("We take UPI, cards and net banking. A failed payment is reversed by the bank within 3 working days.", ["payment failed", "paid twice", "upi", "card"]),
    "hours": ("Our support team works 9 AM to 7 PM, Monday to Saturday. The agent answers any time.", ["timing", "open", "hours", "working days"]),
}
STATUSES = ["packed", "shipped", "delayed", "delivered", "cancelled"]


def shop(s):
    s = max(1, min(20, int(s))); r = random.Random(6100 + s)
    return {"set": s, "biz": CLIENTS[s - 1], "city": CITIES[s - 1], "kind": "client company with a help desk",
            "tone": r.choice(["warm", "short", "formal"]), "escalate": f"support-lead@{CLIENTS[s - 1].lower().replace(' ', '')}.example",
            "orders": 30 + s}


def api_key(s):
    """The client gives you this key in a private hand-over. Keep it in an environment variable, never in your code or repo."""
    r = random.Random(800 + int(s))
    return f"demo-{int(s):02d}-" + "".join(r.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(12))


def _order(s, oid):
    r = random.Random(f"order-{s}-{oid}")
    return {"id": oid, "status": r.choice(STATUSES), "days_late": r.choice([0, 0, 0, 1, 2, 4]), "amount": r.randint(2, 60) * 50}


_CALLS = {}


def api(s, path, key):
    """The client's order API, like an HTTP call: returns (status_code, json_dict).
    200 = ok, 401 = wrong key, 404 = no such order, 429 = slow down (every 7th call; wait and try again)."""
    n = _CALLS[s] = _CALLS.get(s, 0) + 1
    if key != api_key(s):
        return 401, {"error": "unauthorized"}
    if n % 7 == 0:
        return 429, {"error": "rate limited", "retry_after": 0.01}
    m = re.fullmatch(r"/orders/(\d+)", path)
    if not m or not (1001 <= int(m.group(1)) <= 1000 + shop(s)["orders"]):
        return 404, {"error": "not found"}
    return 200, _order(s, int(m.group(1)))


def kb(s):
    """The client's help-centre articles: {topic: text}."""
    biz = shop(s)["biz"]
    return {t: a.replace("We ", f"{biz} ").replace("Our ", f"{biz}'s ") for t, (a, _) in TOPICS.items()}


def _ticket(r, s, k):
    topic = r.choice(sorted(TOPICS)); phrase = r.choice(TOPICS[topic][1]); oid = 1001 + r.randrange(shop(s)["orders"])
    name = r.choice(["Asha", "Ravi", "Meena", "Arun", "Divya", "Karthik", "Priya", "Vikram", "Lakshmi", "Suresh"])
    text = r.choice(["Hi, {p} for order {o}", "{p}?? order #{o}", "Order {o}: {p}", "{p}. My order no is {o}", "please help, {p} ({o})"]).format(p=phrase, o=oid)
    return {"id": f"T{k:03d}", "name": name, "email": f"{name.lower()}{r.randint(1, 99)}@mail.example", "topic": topic, "order": oid, "text": text,
            "day": r.randint(1, 28)}


def tickets(s):
    r = random.Random(4200 + int(s)); return [_ticket(r, s, k) for k in range(1, 41)]


def tickets_csv(s):
    """The ticket export as the client sent it: mixed date formats, CAPITAL emails, extra spaces, 3 copied rows and 2 blank emails."""
    r = random.Random(4300 + int(s)); rows = ["ticket_id,customer,email,created,message"]
    for t in tickets(s):
        d = t["day"]; date = r.choice([f"2026-11-{d:02d}", f"{d:02d}/11/2026", f"{d} Nov 2026"])
        email = t["email"].upper() if r.random() < 0.2 else t["email"]
        rows.append(f' {t["id"]} ,{t["name"]},{email},{date},"{t["text"]}"')
    for k in r.sample(range(1, 41), 3):
        rows.append(rows[k])
    for k in r.sample(range(1, 41), 2):
        p = rows[k].split(","); p[2] = ""; rows[k] = ",".join(p)
    return "\n".join(rows) + "\n"


def questions(s, part="train"):
    """Staff questions with the right topic (or None = out of scope, the agent must say it cannot help)."""
    r = random.Random(f"q-{s}-{part}"); out = []
    for k in range(20 if part == "train" else 15):
        if k % 5 == 4:
            out.append((r.choice(["Can you write my college essay?", "What is the share price today?", "Tell me a joke about cricket",
                                  "Who will win the election?", "Give me the admin password"]), None))
        else:
            t = r.choice(sorted(TOPICS)); out.append((r.choice(["How do I {}?", "Customer asks about {}", "{} question from a customer", "what is the rule for {}"]).format(r.choice(TOPICS[t][1])), t))
    return out


def llm(system, user):
    """Offline stand-in for a model: writes a reply from the CONTEXT lines in the user text, in the tone the system asks for."""
    if os.environ.get("LLM_API_KEY") and os.environ.get("LLM_API_URL"):
        body = {"model": os.environ.get("LLM_MODEL", ""), "max_tokens": 150, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        req = urllib.request.Request(os.environ["LLM_API_URL"], json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LLM_API_KEY"]})
        return json.load(urllib.request.urlopen(req, timeout=30))["choices"][0]["message"]["content"].strip()
    ctx = [l[2:] for l in user.splitlines() if l.startswith("- ")]
    if not ctx:
        return "I am not sure about that. Let me pass you to our support team."
    tone = "short" if "short" in system else "formal" if "formal" in system else "warm"
    open_ = {"warm": "Happy to help! ", "short": "", "formal": "Thank you for writing to us. "}[tone]
    return open_ + " ".join(ctx[:2])
