# Digi Mio Conto per Home Assistant

Custom integration read-only per `mioconto.digimobil.it`.

## Installazione

1. Copiare `custom_components/digi_mio_conto` nella cartella `config/custom_components/` di Home Assistant.
2. Riavviare Home Assistant.
3. Aprire **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cercare **Digi Mio Conto**.
4. Inserire numero di telefono e password Digi.
5. Importare [digi_mio_conto_dashboard.yaml](./digi_mio_conto_dashboard.yaml) in una dashboard YAML oppure ricreare le card nella UI.

L'integrazione aggiorna i dati ogni 15 minuti e crea entità read-only per credito, giga residui, giga consumati, giga totali del piano, minuti, numero e opzione attiva.

## Automazione soglia giga

Il blueprint riusabile si trova in `config/blueprints/automation/digi_mio_conto/giga_residui_bassi.yaml`.
In Home Assistant aprire **Impostazioni → Automazioni e scene → Blueprint**, creare un'automazione dal blueprint, selezionare il sensore dei giga residui, impostare la soglia e il servizio `notify` da utilizzare.

## Home Assistant locale

Avviare l'istanza di test dalla root del repository:

```bash
docker compose up -d
```

Aprire `http://localhost:8123`, completare il primo avvio e aggiungere **Digi Mio Conto** da **Impostazioni → Dispositivi e servizi**. La dashboard di test sarà disponibile nella sidebar come **Digi Mio Conto**.

Per fermarla:

```bash
docker compose down
```

## Nota sicurezza

Le credenziali sono memorizzate nella config entry di Home Assistant e non sono incluse nel repository. Il sito può richiedere un CAPTCHA dopo molti tentativi: in quel caso correggere le credenziali o riprovare dalla UI Digi.
