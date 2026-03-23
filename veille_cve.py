import urllib.request
import json
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator

TOKEN = "8593801869:AAFkEnWCEwbch5zXr4zohUbW6bCX1TIwk6w"
CHAT_ID = "8398087365"

def traduire(texte):
    try:
        return GoogleTranslator(source='en', target='fr').translate(texte)
    except:
        return texte

def envoyer_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = json.dumps({"chat_id": CHAT_ID, "text": message, "parse_mode": "HTML"}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

def recuperer_cve():
    hier = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
    aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%dT23:59:59")
    url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?cvssV3Severity=CRITICAL&pubStartDate={hier}&pubEndDate={aujourdhui}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    reponse = urllib.request.urlopen(req)
    data = json.loads(reponse.read())
    return data.get("vulnerabilities", [])

cves = recuperer_cve()
date = datetime.now(timezone.utc).strftime("%d/%m/%Y")

if not cves:
    envoyer_telegram(f"✅ Veille CVE du {date}\n\nAucune faille critique détectée aujourd'hui.")
else:
    message = f"🚨 <b>Veille CVE du {date}</b>\n{len(cves)} faille(s) critique(s) détectée(s) :\n\n"
    for item in cves[:5]:
        cve = item["cve"]
        identifiant = cve["id"]
        description_en = cve["descriptions"][0]["value"][:300]
        description_fr = traduire(description_en)
        message += f"🔴 <b>{identifiant}</b>\n{description_fr}\n\n"
    message += "Source : National Vulnerability Database (NVD)"
    envoyer_telegram(message)

print("Veille envoyée avec succès !")
