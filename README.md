# Blood Donor Connect

Blood donor registry with an urgent-request matching engine: given a recipient blood group and city, it ranks eligible, compatible donors (exact group first, same city first, longest since last donation). Python standard library only (`http.server` + `sqlite3`), zero dependencies.

> **Demo note:** All donors, hospitals, and requests are fictional sample data — no real personal data. **Privacy design point:** in a real deployment, a donor's contact details must only be shared with their explicit consent (e.g. donor approves each request before any contact info is revealed); this demo stores no contact details at all.

## Problem statement
When a patient urgently needs blood, families scramble through personal networks without knowing who is compatible or eligible to donate. This system maintains a donor registry with eligibility rules and instantly ranks the best matches for an urgent request.

## Key features
- **Compatibility matrix** for all 8 groups (O− universal donor, AB+ universal recipient, Rh rules enforced).
- **Eligibility rules** — age 18–65, weight ≥ 50 kg, ≥ 90 days since last donation, donor availability flag; each failure returns a human-readable reason.
- **Matching engine** — exact-group → same-city → longest-since-donation ranking; incompatible/ineligible donors excluded.
- **Request lifecycle** — `open → fulfilled / expired`; invalid transitions rejected.
- **REST API** (stdlib HTTP) over SQLite (in-memory, seeded with fictional data each start) + **responsive web UI**: match search, donor registration with validation, open-request list with "mark fulfilled".

## Tech stack
Python 3.12 stdlib only, SQLite, vanilla HTML/CSS/JS.

## Installation & run
```bash
# no install step needed (zero dependencies; see requirements.txt)
python3 src/server.py                 # http://localhost:8000  (PORT env to change)
python3 -m unittest discover -s tests -v
```

## Folder structure
```
src/blood.py     core logic: compatibility, eligibility, validation, matching, lifecycle, seed data
src/server.py    REST API + SQLite storage + static UI
public/index.html responsive UI (search / register / requests)
tests/test_blood.py  unittest suite
sample_data.json fictional demo data summary
```

## API documentation
| Method | Route | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/donors` | Donors with computed `eligible` flag |
| POST | `/api/donors` | Register donor (validated; 400 with `errors[]`) |
| GET | `/api/match?group=A+&city=Jaipur` | Ranked eligible compatible donors |
| GET | `/api/requests` | Blood requests |
| POST | `/api/requests` | Create request `{blood_group,city,units,hospital}` |
| POST | `/api/requests/:id/status` | `{status: fulfilled\|expired}` lifecycle transition |

## Database schema (SQLite)
`donors(id,name,blood_group,city,age,weight_kg,last_donation,available)` · `requests(id,blood_group,city,units,status,hospital)`

## Future improvements
Persistent database, donor consent flow before contact sharing, SMS/WhatsApp alerts to matched donors, hospital verification, donation history & reminders, map-based distance ranking, authentication for hospitals/admins.

## License
MIT — see [LICENSE](LICENSE). Copyright 2026 Khushal Gehlot.
