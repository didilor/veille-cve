# ========================
# SPLIT TELEGRAM
# ========================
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

    for i, chunk in enumerate(morceaux):
        try:
            envoyer_telegram_final(chunk)
        except Exception as e:
            print(f"Erreur envoi morceau {i}:", e)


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

# 🔥 ENVOI MULTI-MESSAGES
envoyer_telegram(message_global)

print("Veille envoyée !")
