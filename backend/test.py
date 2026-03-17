import requests
import os

TOKEN = os.getenv("LICHESS_TOKEN")
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

r = requests.get("https://lichess.org/api/account", headers=HEADERS)
print(r.status_code)
print(r.json())
