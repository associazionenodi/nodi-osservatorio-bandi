# NODI 17.0 · Collaudo del 18 dicembre 2026

**Candidata in prova. Pubblicazione sospesa.** Il codice testato è nel commit `838c1ae`. Il sito e la pianificazione su main restano invariati.

## Confronti

| Prova su 40 schede e 68 campi | Esatti | Diversi | Conflitti | Mancanti | Precisione | Copertura |
|---|---:|---:|---:|---:|---:|---:|
| Storico del 17 dicembre | 23 | 4 | 1 | 40 | 85,19% | 33,82% |
| Codice precedente sugli input locali | 21 | 4 | 1 | 42 | 84,00% | 30,88% |
| Candidata sugli stessi input | 63 | 1 | 0 | 4 | 98,44% | 92,65% |

La prova appaiata guadagna 42 corrispondenze e conserva tutte le 21 iniziali. Le fonti disponibili differiscono da quelle dello storico. Precisione = 63/64 previsioni confrontabili. Copertura = 63/68 campi previsti. Il campione ha guidato lo sviluppo e comprende riferimenti indicizzati. Queste percentuali non stimano l'affidabilità dell'intero archivio.

[Registro dei 68 confronti, fonti e impronte](benchmark-17-rc.json). Il campione originale e i risultati di produzione non sono stati sovrascritti.

## Casi prioritari

| Scheda | Risultato in prova |
|---|---|
| Storico-artistico e culturale | 18 marzo 2026 |
| Economia circolare al Sud | 29 novembre 2024 |
| Biblioteche e Comunità, terza edizione | 28 luglio 2023 |
| Volontariato 2024 | € 3.000.000 |
| Inclusione digitale | € 9.480.452 nel [regolamento, pagina 2](https://www.fondorepubblicadigitale.it/wp-content/uploads/2026/03/Regolamento-iniziative-in-cofinanziamento_Seconda-edizione.pdf). La [pagina di sintesi](https://www.fondorepubblicadigitale.it/iniziative-cofinanziamento/) arrotonda a circa 9,5 milioni. Il confronto esatto registra una differenza. Il registro revisionato conserva entrambi. |

Per Nave Italia la pagina e lo ZIP hanno restituito un controllo di accesso. Apertura, scadenza e quota unitaria rimangono disponibili come riscontri precedenti. Il cofinanziamento resta da verificare. Nessuno dei quattro campi entra tra le corrispondenze. Tre erano esatti nello storico.

## Esecuzione e limiti

- 107 test Python superati. Superati anche il test del modello HTML, il controllo strutturale e le prove Chromium a 1440 × 1000 e 390 × 844. Per le prove locali è stato specificato il percorso del browser disponibile.
- Il confronto appaiato usa 52 input inclusa la pagina di edizione Erasmus+. Le copie HTML e PDF sono rimaste locali. Per ripetere la prova usare il registro delle fonti, salvare in una cartella ogni file con la chiave indicata e affiancare agli allegati con doppio trattino basso il file omonimo con estensione .url. Verificare SHA-256 prima del confronto. Eseguire `python replay.py CARTELLA` dalla radice. Il codice precedente può essere passato come modulo al parametro engine di run. Il replay non esegue OCR. Il documento 7 è una risposta priva di testo utile.
- La simulazione di document_intelligence.run su 84 schede, con rete sostituita dalle stesse acquisizioni e rendering remoto disabilitato, riproduce i 68 esiti. Le altre risorse non disponibili localmente non sono state valutate. Il portale pubblicato ha fornito l'archivio iniziale, senza modifiche al sito. Le prove non equivalgono a una scansione completa online o a un deploy.
- Nella simulazione 33 schede non hanno una fonte ufficiale associata, 77 hanno stato temporale da verificare e tutte presentano almeno una lacuna di classificazione. La validità strutturale non garantisce completezza.
- Prove esplorative fuori campione sulle schede 9, 11 e 24. Due PDF hanno rivelato limiti sulle colonne affiancate e sugli intervalli di candidatura. Dopo la correzione, apertura e scadenza coincidono in entrambi, incluso l'orario per la scheda 9. Per la scheda 11 non è stato inventato un anno assente. I tre casi ora fanno parte dello sviluppo. 

## Controllo fuori campione a codice congelato

Dopo il commit `838c1ae` sono stati fissati tre valori da fonti pubbliche esterne al campione e confrontati con le estrazioni HTML. Nessuna modifica al motore dopo la prova.

| Pagina | Campo | Atteso ed estratto |
|---|---|---|
| [Futura+](https://www.fondorepubblicadigitale.it/bandi/bando-futura-plus/) | Dotazione | € 15.000.000 |
| [Social Film Production Con il Sud](https://www.fondazioneconilsud.it/bando/social-film-production-con-il-sud-terza-edizione/) | Scadenza | 3 novembre 2025 |
| [Nature Calling](https://www.fondazionecariplo.it/bando/nature-calling-2/) | Scadenza | 3 marzo 2027 |

Tre riscontri su tre. Selezione mirata, troppo piccola per stimare l'accuratezza generale. I risultati restano separati dai 68 campi.

## Prima della pubblicazione

Eseguire la candidata in ambiente isolato con accesso completo alle fonti pubbliche consentite. Ricontrollare Nave Italia, i documenti in attesa, le cinque schede e ampliare il campione indipendente. Richiedere almeno 95% di precisione, 55 su 68 valori esatti e assenza di perdite ingiustificate. Verificare sette giornate consecutive di aggiornamenti programmati riusciti in Europe/Rome, ciascuna con log, versione e riscontro sul portale. Non conteggiare le prove locali come giornate. Dopo il rilascio confrontare i checksum e ripetere i test sul portale. Ripristinare la coppia dati e codice precedente se i controlli falliscono.
