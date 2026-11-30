import urllib.request
import json
import os
import re
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator, MyMemoryTranslator
import time
import xml.etree.ElementTree as ET

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
TEAMS_URL = os.environ.get("TEAMS_URL")

def traduire(texte):
    """Traduit en francais.
    Google bloque souvent les serveurs GitHub Actions (TooManyRequests) :
    on essaie Google, puis MyMemory en secours, avec 2 essais chacun."""
    if not texte:
        return texte
    texte = texte[:450]
    moteurs = [
        ("Google", lambda: GoogleTranslator(source="auto", target="fr")),
        ("MyMemory", lambda: MyMemoryTranslator(source="en-GB", target="fr-FR")),
    ]
    for nom, moteur in moteurs:
        for essai in range(2):
            try:
                resultat = moteur().translate(texte)
                if (resultat and resultat.strip()
                        and resultat.strip() != texte.strip()
                        and "MYMEMORY WARNING" not in resultat.upper()):
                    print(f"Traduction OK ({nom}) : {resultat[:100]}")
                    time.sleep(1)
                    return resultat
                print(f"Traduction {nom} essai {essai + 1} : resultat vide ou identique")
            except Exception as e:
                print(f"Traduction {nom} essai {essai + 1} : {repr(e)}")
            time.sleep(3)
    print("Traduction impossible, texte laisse en anglais")
    return texte

def envoyer_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = json.dumps({"chat_id": CHAT_ID, "text": message, "parse_mode": "HTML"}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

def envoyer_teams(message):
    if not TEAMS_URL:
        return
    try:
        texte = message.replace("<b>", "**").replace("</b>", "**").replace("\n", "\n\n")
        data = json.dumps({"text": texte}).encode()
        req = urllib.request.Request(
            TEAMS_URL,
            data=data,
            headers={"Content-Type": "application/json"}
        )
        urllib.request.urlopen(req)
    except Exception as e:
        print(f"Erreur Teams : {e}")

def rss(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    reponse = urllib.request.urlopen(req, timeout=10)
    root = ET.fromstring(reponse.read())
    return root.findall(".//item")[:5]

DATE = datetime.now(timezone.utc).strftime("%d/%m/%Y")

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
        envoyer_telegram(f"<b>CERT-FR du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"CERT-FR du {DATE} - Source temporairement indisponible.")
        print(f"Erreur CERT-FR : {e}")

def veille_anssi():
    try:
        items = rss("https://www.cert.ssi.gouv.fr/actualite/feed/")
        msg = f"<b>ANSSI du {DATE}</b>\n\n"
        if not items:
            msg += "Aucune publication aujourd'hui."
        else:
            for item in items:
                titre = item.find("title").text or "Sans titre"
                lien = item.find("link").text or ""
                msg += f"[INFO] {titre}\n{lien}\n\n"
        msg += "Source : ssi.gouv.fr"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>ANSSI du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"ANSSI du {DATE} - Source temporairement indisponible.")
        print(f"Erreur ANSSI : {e}")

def veille_cybermalveillance():
    try:
        items = rss("https://www.cybermalveillance.gouv.fr/feed/atom-flux-complet")
        msg = f"<b>Cybermalveillance.gouv.fr du {DATE}</b>\n\n"
        if not items:
            msg += "Aucune alerte pour les collectivites aujourd'hui."
        else:
            for item in items:
                titre = item.find("title").text or "Sans titre"
                lien = item.find("link").text or ""
                msg += f"[ALERTE] {titre}\n{lien}\n\n"
        msg += "Source : cybermalveillance.gouv.fr"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>Cybermalveillance du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"Cybermalveillance du {DATE} - Source temporairement indisponible.")
        print(f"Erreur Cybermalveillance : {e}")

def veille_cve():
    try:
        hier = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00")
        aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%dT23:59:59")
        url = (f"https://services.nvd.nist.gov/rest/json/cves/2.0?"
               f"cvssV3Severity=CRITICAL&pubStartDate={hier}&pubEndDate={aujourdhui}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        cves = json.loads(urllib.request.urlopen(req, timeout=60).read()).get("vulnerabilities", [])
        if not cves:
            envoyer_telegram(f"<b>CVE Critiques du {DATE}</b>\n\nAucune faille critique aujourd'hui.")
            envoyer_teams(f"CVE Critiques du {DATE} - Aucune faille critique aujourd'hui.")
            return
        msg = f"<b>CVE Critiques du {DATE}</b>\n{len(cves)} faille(s) detectee(s) :\n\n"
        for item in cves[:5]:
            cve = item["cve"]
            cve_id = cve["id"]
            descriptions = cve.get("descriptions", [])
            description = descriptions[0]["value"][:300] if descriptions else "Description non disponible"
            desc_fr = traduire(description)
            msg += f"[CRITIQUE] <b>{cve_id}</b>\n{desc_fr}\n\n"
        msg += "Source : nvd.nist.gov"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>CVE du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"CVE du {DATE} - Source temporairement indisponible.")
        print(f"Erreur CVE : {e}")

def veille_malwares():
    try:
        items = rss("https://feeds.feedburner.com/TheHackersNews")
        msg = f"<b>Menaces Cyber du {DATE}</b>\n\n"
        if not items:
            msg += "Aucune menace detectee."
        else:
            for item in items:
                titre = traduire(item.find("title").text or "Inconnu")
                lien = item.find("link").text or ""
                msg += f"[MENACE] {titre}\n{lien}\n\n"
        msg += "Source : thehackernews.com"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>Menaces du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"Menaces du {DATE} - Source temporairement indisponible.")
        print(f"Erreur Menaces : {e}")

def veille_fuites():
    try:
        url = "https://haveibeenpwned.com/api/v3/breaches"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        breaches = json.loads(urllib.request.urlopen(req, timeout=10).read())
        recents = sorted(breaches, key=lambda x: x.get("AddedDate", ""), reverse=True)[:3]
        msg = f"<b>Fuites de donnees du {DATE}</b>\n\n"
        for b in recents:
            nom = b.get("Name", "Inconnu")
            nb = f"{b.get('PwnCount', 0):,}".replace(",", " ")
            msg += f"[FUITE] <b>{nom}</b>\nComptes compromis : {nb}\nDate : {b.get('BreachDate', 'N/A')}\n\n"
        msg += "Source : haveibeenpwned.com"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>Fuites du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"Fuites du {DATE} - Source temporairement indisponible.")
        print(f"Erreur Fuites : {e}")

def veille_cnil():
    try:
        items = rss("https://www.cnil.fr/fr/rss.xml")
        msg = f"<b>CNIL du {DATE}</b>\n\n"
        if not items:
            msg += "Aucune publication aujourd'hui."
        else:
            for item in items:
                titre = item.find("title").text or "Sans titre"
                lien = item.find("link").text or ""
                msg += f"[CNIL] {titre}\n{lien}\n\n"
        msg += "Source : cnil.fr"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>CNIL du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"CNIL du {DATE} - Source temporairement indisponible.")
        print(f"Erreur CNIL : {e}")

def veille_bonjourlafuite():
    try:
        req = urllib.request.Request(
            "https://bonjourlafuite.eu.org/",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8")
        titres = re.findall(r'<h2[^>]*>(.*?)</h2>', html)
        msg = f"<b>Fuites FR du {DATE}</b> (bonjourlafuite.eu.org)\n\n"
        count = 0
        for titre in titres[:5]:
            titre_propre = re.sub(r'<[^>]+>', '', titre).strip()
            if titre_propre:
                msg += f"[FUITE FR] {titre_propre}\n"
                count += 1
        if count == 0:
            msg += "Aucune nouvelle fuite detectee."
        msg += "\nSource : bonjourlafuite.eu.org"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        envoyer_telegram(f"<b>Fuites FR du {DATE}</b>\n\nSource temporairement indisponible.")
        envoyer_teams(f"Fuites FR du {DATE} - Source temporairement indisponible.")
        print(f"Erreur BonjourLaFuite : {e}")

def veille_frenchbreaches():
    try:
        msg = f"<b>FrenchBreaches du {DATE}</b>\n\n"
        msg += "Consulter les dernieres vulnerabilites et compromissions francaises :\n"
        msg += "https://frenchbreaches.com/\n\n"
        msg += "Source : frenchbreaches.com"
        envoyer_telegram(msg)
        envoyer_teams(msg)
    except Exception as e:
        print(f"Erreur FrenchBreaches : {e}")

print("Demarrage de la veille complete...")
veille_certfr()
print("CERT-FR envoye")
veille_anssi()
print("ANSSI envoye")
veille_cybermalveillance()
print("Cybermalveillance envoye")
veille_cve()
print("CVE envoyees")
veille_malwares()
print("Malwares envoyes")
veille_fuites()
print("Fuites envoyees")
veille_cnil()
print("CNIL envoyee")
veille_bonjourlafuite()
print("BonjourLaFuite envoye")
veille_frenchbreaches()
print("FrenchBreaches envoye")
print("Veille complete terminee !")
