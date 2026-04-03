import urllib.request
import json
import os
import re
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator
import xml.etree.ElementTree as ET

# Variables d'environnement
TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
TEAMS_URL = os.environ.get("TEAMS_URL")

# ---------- FONCTIONS ----------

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
            print("TEAMS_URL manquant !")
            return

        texte = message.replace("<b>", "**").replace("</b>", "**")

        data = json.dumps({"text": texte}).encode("utf-8")

        req = urllib.request.Request(
            TEAMS_URL,
            data=data,
            headers={"Content-Type": "application/json"}
        )

        response = urllib.request.urlopen(req)
        print("Teams OK:", response.status)

    except Exception as e:
        print(f"Erreur Teams : {e}")

def rss(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    reponse = urllib.request.urlopen(req, timeout=10)
    root = ET.fromstring(reponse.read())
    return root.findall(".//item")[:5]

# ---------- DATE ----------
DATE = datetime.now(timezone.utc).strftime("%d/%m/%Y")

# ---------- VEILLE ----------

def veille_certfr():
    try:
        items = rss("https://www.cert.ssi.gouv.fr/avis/feed/")
        msg = f"<b>CERT-FR du {DATE}</b>\n\n"

        if not items:
            msg += "Aucune alerte aujourd'hui."
        else:
            for item in items:
                titre = item.find("title").text or "Sans titre"
                lien = item.find("link").text or ""
                msg += f"[ALERTE] {titre}\n{lien}\n\n"

        msg += "Source : cert.ssi.gouv.fr"
        envoyer_telegram(msg)
        envoyer_teams(msg)

    except Exception as e:
        print(f"Erreur CERT-FR : {e}")

def veille_cve():
    try:
        hier = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
        aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%dT23:59:59")

        url = (
            f"https://services.nvd.nist.gov/rest/json/cves/2.0?"
            f"cvssV3Severity=CRITICAL&pubStartDate={hier}&pubEndDate={aujourdhui}"
        )

        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        cves = json.loads(urllib.request.urlopen(req, timeout=30).read()).get("vulnerabilities", [])

        if not cves:
            envoyer_telegram(f"<b>CVE du {DATE}</b>\nAucune faille critique.")
            envoyer_teams(f"CVE du {DATE} - Aucune faille critique.")
            return

        msg = f"<b>CVE Critiques du {DATE}</b>\n\n"

        for item in cves[:5]:
            cve = item["cve"]
            cve_id = cve["id"]
            description = cve.get("descriptions", [{}])[0].get("value", "")
            desc_fr = traduire(description)

            msg += f"[CRITIQUE] <b>{cve_id}</b>\n{desc_fr[:200]}\n\n"

        envoyer_telegram(msg)
        envoyer_teams(msg)

    except Exception as e:
        print(f"Erreur CVE : {e}")

# ---------- EXECUTION ----------

print("===== DEBUG =====")
print("TEAMS_URL =", TEAMS_URL)

# 🔥 TEST TEAMS
envoyer_teams("TEST depuis GitHub")

print("===== DEMARRAGE =====")

veille_certfr()
veille_cve()

print("===== FIN =====")
