"""Avvia l'interfaccia web dello scraper."""

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError

from scraper import scarica_annuncio


ASSET = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}
WEB = Path(__file__).resolve().parent / "web"


class Applicazione(BaseHTTPRequestHandler):
    def invia(self, stato, contenuto, tipo):
        self.send_response(stato)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(contenuto)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(contenuto)

    def json(self, stato, dati):
        contenuto = json.dumps(dati, ensure_ascii=False, default=str).encode("utf-8")
        self.invia(stato, contenuto, "application/json")

    def do_GET(self):
        risorsa = ASSET.get(self.path)
        if risorsa is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        nome, tipo = risorsa
        self.invia(HTTPStatus.OK, (WEB / nome).read_bytes(), tipo)

    def do_POST(self):
        if self.path != "/api/annuncio":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            lunghezza = int(self.headers.get("Content-Length", "0"))
            if not 0 < lunghezza <= 4096:
                raise ValueError
            dati = json.loads(self.rfile.read(lunghezza))
            if not isinstance(dati, dict) or not isinstance(dati.get("url"), str):
                raise ValueError
        except ValueError:
            self.json(HTTPStatus.BAD_REQUEST, {"errore": "Inserisci un URL valido."})
            return

        try:
            risultato = scarica_annuncio(dati["url"].strip())
        except HTTPError as errore:
            messaggio = f"Immobiliare.it non ha reso disponibile l’annuncio (HTTP {errore.code})."
            self.json(HTTPStatus.BAD_GATEWAY, {"errore": messaggio})
        except (URLError, OSError):
            self.json(HTTPStatus.BAD_GATEWAY, {"errore": "Immobiliare.it non è raggiungibile. Riprova."})
        except ValueError as errore:
            self.json(HTTPStatus.BAD_REQUEST, {"errore": str(errore)})
        else:
            self.json(HTTPStatus.OK, risultato)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    opzioni = parser.parse_args()
    with ThreadingHTTPServer((opzioni.host, opzioni.port), Applicazione) as server:
        server.serve_forever()
