"""Stdlib HTTP REST API + static UI. SQLite (in-memory, seeded) storage."""
import json, os, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import sys
sys.path.insert(0, str(Path(__file__).parent))
from blood import SAMPLE_DONORS, SAMPLE_REQUESTS, match_donors, validate_donor, eligibility, transition_request

DB = sqlite3.connect(":memory:", check_same_thread=False)
DB.row_factory = sqlite3.Row
DB.executescript("""
CREATE TABLE donors(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,blood_group TEXT,city TEXT,
 age INTEGER,weight_kg REAL,last_donation TEXT,available INTEGER);
CREATE TABLE requests(id INTEGER PRIMARY KEY AUTOINCREMENT,blood_group TEXT,city TEXT,
 units INTEGER,status TEXT,hospital TEXT);""")
for d in SAMPLE_DONORS:
    DB.execute("INSERT INTO donors VALUES (?,?,?,?,?,?,?,?)",
               (d["id"], d["name"], d["blood_group"], d["city"], d["age"], d["weight_kg"], d["last_donation"], int(d["available"])))
for r in SAMPLE_REQUESTS:
    DB.execute("INSERT INTO requests VALUES (?,?,?,?,?,?)", (r["id"], r["blood_group"], r["city"], r["units"], r["status"], r["hospital"]))
DB.commit()
PUBLIC = Path(__file__).parent.parent / "public" / "index.html"


def donors():
    return [{**dict(r), "available": bool(r["available"])} for r in DB.execute("SELECT * FROM donors")]


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise ValueError("Body too large")
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path in ("/", "/index.html"):
                data = PUBLIC.read_bytes(); self.send_response(200)
                self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(data)))
                self.end_headers(); self.wfile.write(data)
            elif u.path == "/api/health":
                self._send(200, {"ok": True, "service": "blood-donor-connect"})
            elif u.path == "/api/donors":
                self._send(200, {"donors": [{**d, "eligible": eligibility(d)[0]} for d in donors()]})
            elif u.path == "/api/requests":
                self._send(200, {"requests": [dict(r) for r in DB.execute("SELECT * FROM requests")]})
            elif u.path == "/api/match":
                group = q.get("group", [""])[0]; city = q.get("city", [""])[0]
                self._send(200, {"matches": match_donors(donors(), group, city)})
            else:
                self._send(404, {"error": "Not found"})
        except Exception as e:
            self._send(400, {"error": str(e)})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            data = self._body()
            if u.path == "/api/donors":
                errors = validate_donor(data)
                if errors:
                    return self._send(400, {"errors": errors})
                cur = DB.execute("INSERT INTO donors(name,blood_group,city,age,weight_kg,last_donation,available) VALUES (?,?,?,?,?,?,1)",
                                 (data["name"].strip(), data["blood_group"], data["city"].strip(), data["age"], data["weight_kg"], data.get("last_donation")))
                DB.commit(); self._send(201, {"id": cur.lastrowid})
            elif u.path == "/api/requests":
                if data.get("blood_group") not in ("O-","O+","A-","A+","B-","B+","AB-","AB+") or int(data.get("units", 0)) < 1:
                    return self._send(400, {"error": "Valid blood_group and units >= 1 required"})
                cur = DB.execute("INSERT INTO requests(blood_group,city,units,status,hospital) VALUES (?,?,?,'open',?)",
                                 (data["blood_group"], str(data.get("city","")).strip(), int(data["units"]), str(data.get("hospital","Demo Hospital"))))
                DB.commit(); self._send(201, {"id": cur.lastrowid, "status": "open"})
            elif u.path.startswith("/api/requests/") and u.path.endswith("/status"):
                rid = int(u.path.split("/")[3])
                row = DB.execute("SELECT * FROM requests WHERE id=?", (rid,)).fetchone()
                if not row:
                    return self._send(404, {"error": "Request not found"})
                updated = transition_request(dict(row), data.get("status", ""))
                DB.execute("UPDATE requests SET status=? WHERE id=?", (updated["status"], rid)); DB.commit()
                self._send(200, updated)
            else:
                self._send(404, {"error": "Not found"})
        except Exception as e:
            self._send(400, {"error": str(e)})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Blood Donor Connect at http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
