import urllib.request
import json
import os
import re
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator
import xml.etree.ElementTree as ET

# ========================
# VARIABLES
# ========================
TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
TEAMS_URL = os.environ.get("TEAMS_URL")

DATE = datetime.now(timezone.utc).strftime("%d/%m/%Y")

# ========================
# OUTILS
# ========================
def traduire(texte):
    try:
        return GoogleTranslator(source='auto', target='fr').translate(texte[:500])
    except:
        return texte

def envoyer_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        data = json.dumps({
            "chat_id": CHAT_ID,
            "text": message,
            "parse_mode": "HTML"
        }).encode()

        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req)
        print("Telegram OK")
    except Exception as e:
        print(f"Erreur Telegram : {e}")

def envoyer_teams(message):
    try:
        if not TEAMS_URL:
            print("TEAMS_URL manquant")
            return

        texte = message.replace("<b>", "**").replace("</b>", "**")

        data = json.dumps({
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "summary": "Veille Cyber",
            "themeColor": "0076D7",
            "title": f"🔐 Veille Cyber {DATE}",
            "text": texte
        }).encode("utf-8")

        req = urllib.request.Request(
            TEAMS_URL,
            data=data,
            headers={"Content-Type": "application/json"}
        )

        urllib.request.urlopen(req, timeout=10)
        print("Teams OK")

    except Exception as e:
        print("Erreur Teams (ignorée):", e)

def rss(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    reponse = urllib.request.urlopen(req, timeout=10)
    root = ET.fromstring(reponse.read())
    return root.findall(".//item")[:5]

def envoyer(msg):
    envoyer_telegram(msg)
    envoyer_teams(msg)  # sécurisé, ne bloque plus

# ========================
# VEILLES
# ========================

def veille_certfr():
    try:
        items = rss("https://www.cert.ssi.gouv.fr/avis/feed/")
        msg = "<b>CERT-FR</b>\n\n"

        for item in items:
            msg += f"[ALERTE] {item.find('title').text}\n{item.find('link').text}\n\n"

        envoyer(msg)
    except Exception as e:
        print("Erreur CERT-FR:", e)

def veille_anssi():
    try:
        items = rss("https://www.cert.ssi.gouv.fr/actualite/feed/")
        msg = "<b>ANSSI</b>\n\n"

        for item in items:
            msg += f"[INFO] {item.find('title').text}\n{item.find('link').text}\n\n"

        envoyer(msg)
    except Exception as e:
        print("Erreur ANSSI:", e)

def veille_cybermalveillance():
    try:
        items = rss("https://www.cybermalveillance.gouv.fr/feed/atom-flux-complet")
        msg = "<b>Cybermalveillance</b>\n\n"

        for item in items:
            msg += f"[ALERTE] {item.find('title').text}\n{item.find('link').text}\n\n"

        envoyer(msg)
    except Exception as e:
        print("Erreur Cybermalveillance:", e)

def veille_cve():
    try:
        hier = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
        aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%dT23:59:59")

        url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?cvssV3Severity=CRITICAL&pubStartDate={hier}&pubEndDate={aujourdhui}"

        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        cves = json.loads(urllib.request.urlopen(req).read()).get("vulnerabilities", [])

        msg = "<b>CVE CRITIQUES</b>\n\n"

        if not cves:
            msg += "Aucune faille critique\n"
        else:
            for item in cves[:5]:
                cve = item["cve"]
                desc = cve.get("descriptions", [{}])[0].get("value", "")
                msg += f"[CRITIQUE] {cve['id']}\n{traduire(desc)[:200]}\n\n"

        envoyer(msg)

    except Exception as e:
        print("Erreur CVE:", e)

def veille_malwares():
    try:
        items = rss("https://feeds.feedburner.com/TheHackersNews")
        msg = "<b>MENACES CYBER</b>\n\n"

        for item in items:
            titre = traduire(item.find("title").text)
            msg += f"[MENACE] {titre}\n{item.find('link').text}\n\n"

        envoyer(msg)
    except Exception as e:
        print("Erreur Malware:", e)

def veille_fuites():
    try:
        url = "https://haveibeenpwned.com/api/v3/breaches"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        breaches = json.loads(urllib.request.urlopen(req).read())

        msg = "<b>FUITES INTERNATIONALES</b>\n\n"

        for b in breaches[:3]:
            msg += f"[FUITE] {b['Name']} ({b['BreachDate']})\n{b['PwnCount']} comptes\n\n"

        envoyer(msg)

    except Exception as e:
        print("Erreur Fuites:", e)

def veille_cnil():
    try:
        items = rss("https://www.cnil.fr/fr/rss.xml")
        msg = "<b>CNIL</b>\n\n"

        for item in items:
            msg += f"[CNIL] {item.find('title').text}\n{item.find('link').text}\n\n"

        envoyer(msg)
    except Exception as e:
        print("Erreur CNIL:", e)

def veille_bonjourlafuite():
    print("BonjourLaFuite lancé")
    try:
        req = urllib.request.Request(
            "https://bonjourlafuite.eu.org/",
            headers={"User-Agent": "Mozilla/5.0"}
        )

        html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8")
        titres = re.findall(r'<h2[^>]*>(.*?)</h2>', html)

        msg = "<b>FUITES FR</b>\n\n"

        if not titres:
            msg += "Aucune donnée trouvée\n"
        else:
            for t in titres[:5]:
                propre = re.sub('<.*?>', '', t)
                msg += f"[FR] {propre}\n"

        envoyer(msg)

    except Exception as e:
        print("Erreur BonjourLaFuite:", e)
        envoyer("<b>FUITES FR</b>\nSite inaccessible")

def veille_frenchbreaches():
    print("FrenchBreaches lancé")
    try:
        msg = "<b>FRENCH BREACHES</b>\n\nhttps://frenchbreaches.com/"
        envoyer(msg)
    except Exception as e:
        print("Erreur FrenchBreaches:", e)

# ========================
# EXECUTION
# ========================
print("===== START =====")
print("TEAMS_URL =", TEAMS_URL)

veille_certfr()
veille_anssi()
veille_cybermalveillance()
veille_cve()
veille_malwares()
veille_fuites()
veille_cnil()
veille_bonjourlafuite()
veille_frenchbreaches()

print("===== FIN =====")
