import urllib.request
import json
import os
import re
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator
import xml.etree.ElementTree as ET

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

# ========================
# UTILS
# ========================
def traduire(texte):
    try:
        return GoogleTranslator(source='auto', target='fr').translate(texte[:500])
    except:
        return texte

def clean_html(text):
    return text.replace("<", "&lt;").replace(">", "&gt;")

# ========================
# TELEGRAM SAFE SEND
# ========================
def envoyer_telegram_final(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    data = json.dumps({
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }).encode()

    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print("Erreur Telegram :", e)

# découpe intelligente
def split_message(message, max_size=4000):
    parts = []
    current = ""

    for line in message.split("\n"):
        if len(current) + len(line) + 1 > max_size:
            parts.append(current)
            current = ""
        current += line + "\n"

    if current:
        parts.append(current)

    return parts

def envoyer_telegram(message):
    morceaux = split_message(message)
    print(f"Envoi en {len(morceaux)} message(s)")

    for i, chunk in enumerate(morceaux):
        print(f"→ Envoi partie {i+1} ({len(chunk)} caractères)")
        envoyer_telegram_final(chunk)

# ========================
# RSS
# ========================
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
        msg = "<b>🚨 CERT-FR</b>\n\n"
        for item in rss("https://www.cert.ssi.gouv.fr/avis/feed/"):
            msg += f"• {clean_html(item.find('title').text)}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "CERT-FR indisponible\n\n"

def veille_anssi():
    try:
        msg = "<b>📰 ANSSI</b>\n\n"
        for item in rss("https://www.cert.ssi.gouv.fr/actualite/feed/"):
            msg += f"• {clean_html(item.find('title').text)}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "ANSSI indisponible\n\n"

def veille_cybermalveillance():
    try:
        msg = "<b>⚠️ Cybermalveillance</b>\n\n"
        for item in rss("https://www.cybermalveillance.gouv.fr/feed/atom-flux-complet"):
            msg += f"• {clean_html(item.find('title').text)}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "Cybermalveillance indisponible\n\n"

def veille_cve():
    scores = []
    try:
        hier = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
        aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%dT23:59:59")

        url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?pubStartDate={hier}&pubEndDate={aujourdhui}"

        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req).read())

        msg = "<b>🛠️ CVE CRITIQUES</b>\n\n"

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

            emoji = "🔴" if score >= 9 else "🟠"

            desc = clean_html(traduire(cve.get("descriptions", [{}])[0].get("value", "")))

            msg += f"{emoji} <b>{cve['id']}</b> (CVSS {score})\n"
            msg += f"{desc[:200]}\n"
            msg += f"https://nvd.nist.gov/vuln/detail/{cve['id']}\n\n"

            count += 1
            if count >= 10:
                break

        return msg, scores

    except:
        return "CVE indisponible\n\n", scores

def veille_malwares():
    try:
        msg = "<b>🦠 MENACES</b>\n\n"
        for item in rss("https://feeds.feedburner.com/TheHackersNews"):
            msg += f"• {clean_html(traduire(item.find('title').text))}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "Menaces indisponibles\n\n"

def veille_fuites():
    try:
        url = "https://haveibeenpwned.com/api/v3/breaches"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        breaches = json.loads(urllib.request.urlopen(req).read())

        msg = "<b>💣 FUITES</b>\n\n"
        for b in breaches[:3]:
            msg += f"• {b['Name']} ({b['BreachDate']})\n"
        return msg + "\n"
    except:
        return "Fuites indisponibles\n\n"

def veille_cnil():
    try:
        msg = "<b>🔒 CNIL</b>\n\n"
        for item in rss("https://www.cnil.fr/fr/rss.xml"):
            msg += f"• {clean_html(item.find('title').text)}\n{item.find('link').text}\n\n"
        return msg
    except:
        return "CNIL indisponible\n\n"

# ========================
# EXECUTION
# ========================
print("Demarrage...")

message = f"<b>🔐 VEILLE CYBER - {DATE}</b>\n\n"

cve_msg, scores = veille_cve()
risque = calcul_risque(scores)

message += f"<b>📊 RISQUE GLOBAL : {risque}</b>\n\n"

message += veille_certfr()
message += veille_anssi()
message += veille_cybermalveillance()

message += cve_msg
message += veille_malwares()
message += veille_fuites()
message += veille_cnil()

print("Longueur totale :", len(message))

# 🔥 ENVOI SAFE MULTI-MESSAGES
envoyer_telegram(message)

print("Veille envoyée !")
