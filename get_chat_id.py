import requests

TOKEN = "9085011484:AAFHE0PvKByEt88oZQpXwbTUXnU7dSZA5bk"

url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"

data = requests.get(url, timeout=10).json()
print(data)
