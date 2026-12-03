"""Estrae i dati pubblici da un annuncio di affitto su Immobiliare.it."""

import argparse
import csv
import json
import re
from decimal import Decimal
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


def url_annuncio(url):
    parti = urlsplit(url)
    percorso = re.fullmatch(r"/annunci/([0-9]+)/?", parti.path)
    if (
        parti.scheme != "https"
        or parti.netloc.lower() not in {"immobiliare.it", "www.immobiliare.it"}
        or not percorso
    ):
        raise ValueError("Inserisci un URL HTTPS di Immobiliare.it nel formato /annunci/ID/.")
    return f"https://www.immobiliare.it/annunci/{percorso[1]}/"


class SoloAnnunci(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url_annuncio(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class DatiPagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.legge_json = False
        self.frammenti = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "__NEXT_DATA__":
            self.legge_json = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.legge_json = False

    def handle_data(self, data):
        if self.legge_json:
            self.frammenti.append(data)


def nome(valore):
    if isinstance(valore, str):
        return " ".join(parte for parte in valore.split() if parte != ".") or None
    return None


def indirizzo(luogo):
    via = nome(luogo.get("address"))
    civico = nome(str(luogo.get("streetNumber") or ""))
    comune = nome(luogo.get("city"))
    if via and civico and not re.search(rf"(?:^|[ ,]){re.escape(civico)}$", via, re.I):
        via = f"{via} {civico}"
    return ", ".join(dict.fromkeys(valore for valore in (via, comune) if valore)) or None


def spese_mensili(valore):
    if not isinstance(valore, str):
        return None
    valore = " ".join(valore.casefold().split())
    if valore in {"nessuna spesa condominiale", "incluse nel canone", "incluse"}:
        return Decimal(0)
    importo = re.fullmatch(
        r"€\s*(\d{1,3}(?:[. ]\d{3})+|\d+)(,\d{1,2})?\s*/\s*mese", valore
    )
    if importo:
        intero = importo[1].replace(".", "").replace(" ", "")
        decimali = (importo[2] or "").replace(",", ".")
        return Decimal(intero + decimali)
    return None


def cellulare(*contatti):
    for contatto in contatti:
        for telefono in contatto.get("phones") or []:
            valore = telefono.get("value")
            if not isinstance(valore, str):
                continue
            numero = re.sub(r"[\s().-]", "", valore)
            mobile = re.fullmatch(r"(?:\+39|0039)?(3\d{8,9})", numero)
            if mobile:
                return "+39" + mobile[1]
    return None


def estrai(html, url):
    pagina = DatiPagina()
    pagina.feed(html)
    if not pagina.frammenti:
        raise ValueError("Dati dell’annuncio assenti. La pagina potrebbe essere indisponibile.")
    try:
        dati = json.loads("".join(pagina.frammenti), parse_float=Decimal)
        annuncio = dati["props"]["pageProps"]["detailData"]["realEstate"]
        immobile = annuncio["properties"][0]
    except (ValueError, KeyError, TypeError, IndexError) as errore:
        raise ValueError("Struttura dell’annuncio non riconosciuta.") from errore
    if annuncio.get("contract") != "rent":
        raise ValueError("L’annuncio non è un annuncio di affitto.")

    prezzo = annuncio.get("price") or immobile.get("price") or {}
    importo = prezzo.get("value")
    formato = prezzo.get("formattedValue") or ""
    canone = None
    if prezzo.get("visible") and isinstance(importo, (int, Decimal)):
        if re.search(r"/\s*mese\b", formato, re.I):
            canone = Decimal(importo)
    spese = spese_mensili((immobile.get("costs") or {}).get("condominiumExpenses"))
    totale = canone + spese if canone is not None and spese is not None else None

    inserzionista = annuncio.get("advertiser") or {}
    agenzia = inserzionista.get("agency") or {}
    agente = inserzionista.get("supervisor") or {}
    tipologia = immobile.get("typology") or annuncio.get("typology") or {}
    return {
        "url": url,
        "tipologia_immobile": nome(tipologia.get("name")),
        "indirizzo": indirizzo(immobile.get("location") or {}),
        "canone_locazione_eur_mese": canone,
        "spese_condominiali_eur_mese": spese,
        "canone_totale_eur_mese": totale,
        "nome_agente": nome(agente.get("displayName")),
        "agenzia": nome(agenzia.get("displayName")),
        "contatto_mobile": cellulare(agente, agenzia),
    }


def scarica_annuncio(url):
    url = url_annuncio(url)
    richiesta = Request(url, headers={"User-Agent": "ScraperAnnunci/1.0", "Accept-Language": "it"})
    with build_opener(SoloAnnunci()).open(richiesta, timeout=20) as risposta:
        html = risposta.read().decode("utf-8")
    return estrai(html, url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="URL pubblico dell’annuncio di affitto")
    parser.add_argument("--csv", metavar="FILE", help="Esporta il risultato in un nuovo file CSV")
    argomenti = parser.parse_args()
    try:
        risultato = scarica_annuncio(argomenti.url)
        if argomenti.csv:
            with open(argomenti.csv, "x", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=risultato, delimiter=";")
                writer.writeheader()
                writer.writerow(risultato)
        else:
            print(json.dumps(risultato, ensure_ascii=False, indent=2, default=str))
    except (ValueError, OSError, URLError) as errore:
        parser.exit(1, f"Errore: {errore}\n")


if __name__ == "__main__":
    main()
