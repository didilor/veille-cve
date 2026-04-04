import urllib.request
import json
import os
import re
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator
import xml.etree.ElementTree as ET

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

def traduire(texte):
    try:
        return GoogleTranslator(source='auto', target='fr').translate(texte[:500])
    except:
        return texte

def envoyer_telegram_final(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = json.dumps({
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

def rss(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    reponse = urllib.request.urlopen(req, timeout=10)
    root = ET.fromstring(reponse.read())
    return root.findall(".//item")[:5]

DATE = datetime.now(timezone.utc).strftime("%d/%m/%Y")

# ========================
# SCORE GLOBAL
# ========================
def calcul_risque(scores):
    if not scores:
        return "🟢 FAIBLE"
    avg = sum(scores) / len(scores)
    if avg >= 9:
        return "🔴 CRITIQUE"
    elif avg >= 7:
        return "🟠 ÉLEVÉ"
    else:
        return "🟢 MODÉRÉ"

# ========================
# VEILLE
# ========================
def veille_certfr():
    try:
        items = rss("https://www.cert.ssi.gouv.fr/avis/feed/")
        msg = f"<b>CERT-FR</b>\n\n"
        for item in items:
            msg += f"🚨 {item.find('title').text}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "CERT-FR indisponible"

def veille_anssi():
    try:
        items = rss("https://www.cert.ssi.gouv.fr/actualite/feed/")
        msg = "<b>ANSSI</b>\n\n"
        for item in items:
            msg += f"📰 {item.find('title').text}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "ANSSI indisponible"

def veille_cybermalveillance():
    try:
        items = rss("https://www.cybermalveillance.gouv.fr/feed/atom-flux-complet")
        msg = "<b>Cybermalveillance</b>\n\n"
        for item in items:
            msg += f"⚠️ {item.find('title').text}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "Cybermalveillance indisponible"

def veille_cve():
    scores = []
    try:
        hier = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
        aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%dT23:59:59")

        url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?pubStartDate={hier}&pubEndDate={aujourdhui}"

        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req).read())

        msg = "<b>CVE CRITIQUES</b>\n\n"

        count = 0
        for item in data.get("vulnerabilities", []):
            cve = item["cve"]

            try:
                score = cve["metrics"]["cvssMetricV31"][0]["cvssData"]["baseScore"]
            except:
                continue

            if score < 8:
                continue

            scores.append(score)

            if score >= 9:
                emoji = "🔴"
            elif score >= 8:
                emoji = "🟠"
            else:
                emoji = "🟢"

            desc = cve.get("descriptions", [{}])[0].get("value", "")

            msg += f"{emoji} <b>{cve['id']}</b> (CVSS {score})\n"
            msg += f"{traduire(desc)[:200]}\n"
            msg += f"https://nvd.nist.gov/vuln/detail/{cve['id']}\n\n"

            count += 1
            if count >= 5:
                break

        return msg, scores

    except:
        return "CVE indisponible", scores

def veille_malwares():
    try:
        items = rss("https://feeds.feedburner.com/TheHackersNews")
        msg = "<b>MENACES</b>\n\n"
        for item in items:
            msg += f"🦠 {traduire(item.find('title').text)}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "Menaces indisponibles"

def veille_fuites():
    try:
        url = "https://haveibeenpwned.com/api/v3/breaches"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        breaches = json.loads(urllib.request.urlopen(req).read())

        msg = "<b>FUITES</b>\n\n"
        for b in breaches[:3]:
            msg += f"💣 {b['Name']} ({b['BreachDate']})\n"
        return msg
    except:
        return "Fuites indisponibles"

def veille_cnil():
    try:
        items = rss("https://www.cnil.fr/fr/rss.xml")
        msg = "<b>CNIL</b>\n\n"
        for item in items:
            msg += f"🔒 {item.find('title').text}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "CNIL indisponible"

def veille_bonjourlafuite():
    try:
        html = urllib.request.urlopen("https://bonjourlafuite.eu.org/").read().decode()
        titres = re.findall(r'<h2[^>]*>(.*?)</h2>', html)

        msg = "<b>FUITES FR</b>\n\n"
        for t in titres[:5]:
            msg += f"🇫🇷 {re.sub('<.*?>','',t)}\n"
        return msg
    except:
        return "Fuites FR indisponibles"

def veille_frenchbreaches():
    return "<b>FrenchBreaches</b>\nhttps://frenchbreaches.com/"

# ========================
# EXECUTION
# ========================
print("Demarrage...")

message_global = f"<b>🔐 VEILLE CYBER - {DATE}</b>\n\n"

cve_msg, scores = veille_cve()
risque = calcul_risque(scores)

message_global += f"<b>📊 RISQUE GLOBAL : {risque}</b>\n\n"

message_global += "<b>🚨 ALERTES OFFICIELLES</b>\n\n"
message_global += veille_certfr() + "\n\n"
message_global += veille_anssi() + "\n\n"
message_global += veille_cybermalveillance() + "\n\n"

message_global += "<b>🛠️ VULNÉRABILITÉS</b>\n\n"
message_global += cve_msg + "\n\n"

message_global += "<b>🦠 MENACES</b>\n\n"
message_global += veille_malwares() + "\n\n"

message_global += "<b>📊 FUITES</b>\n\n"
message_global += veille_fuites() + "\n\n"
message_global += veille_bonjourlafuite() + "\n\n"
message_global += veille_frenchbreaches() + "\n\n"

message_global += "<b>🔒 RÉGLEMENTATION</b>\n\n"
message_global += veille_cnil()

if len(message_global) > 4000:
    message_global = message_global[:4000] + "\n\n...tronqué..."

envoyer_telegram_final(message_global)

print("Veille envoyée !")
