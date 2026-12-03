const form = document.querySelector("#lookup");
const status = document.querySelector("#status");
const result = document.querySelector("#result");
const button = form.querySelector("button");
const currency = new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR" });

function showStatus(message, error = false) {
  status.textContent = message;
  status.hidden = !message;
  status.classList.toggle("error", error);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const url = form.elements.url.value.trim();
  result.hidden = true;
  button.disabled = true;
  showStatus("Lettura dell’annuncio…");

  try {
    const response = await fetch("/api/annuncio", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await response.json();
    if (!response.ok) {
      showStatus(data.errore || "Impossibile leggere l’annuncio.", true);
      return;
    }

    for (const field of result.querySelectorAll("dd")) {
      const value = data[field.id];
      field.textContent = value == null
        ? (field.id === "canone_totale_eur_mese" ? "Non calcolabile" : "Non disponibile")
        : field.id.endsWith("_eur_mese") ? currency.format(Number(value)) : value;
    }
    document.querySelector("#source").href = data.url;
    result.hidden = false;
    showStatus("Estrazione completata.");
  } catch {
    showStatus("Connessione interrotta. Riprova.", true);
  } finally {
    button.disabled = false;
  }
});
