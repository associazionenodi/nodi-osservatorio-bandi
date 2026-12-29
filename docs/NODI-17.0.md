# NODI 17.0 · Accuratezza e completezza dei bandi

Progetto tecnico del 18 dicembre 2026 · Stato proposto · Nessuna modifica in produzione

## Obiettivo e perimetro

Consentire a chi consulta una scheda di distinguere la scadenza per candidarsi, la dotazione del bando e il contributo per progetto. Una data o una cifra senza prova riferibile alla stessa edizione resta da verificare. Conservare grafica, indirizzo pubblico, aggiornamento quotidiano, backup e recupero esistenti. Usare le librerie già disponibili e i limiti attuali di GitHub Actions, senza servizi a pagamento.

Il [rapporto documentale](../document-status.json) del 17 dicembre registra 84 schede riesaminate, 78 con almeno un documento leggibile nella cronologia. Il [benchmark](../benchmark-results.json) misura solo 68 campi di 40 schede prima delle integrazioni manuali. I risultati non descrivono l'intero portale. Versioni Git dei file di partenza, rispettivamente `14d51d2` e `49e2d1f`. Campione `b4414ff`.

| Esito iniziale | Campi | Interpretazione |
|---|---:|---|
| Corrispondenza | 23 | Da proteggere con test di regressione |
| Valore diverso | 4 | Tre scadenze e una dotazione |
| Conflitto | 1 | Importi da distinguere per ambito e precisione |
| Assenza | 40 | Da classificare per causa |

Precisione 23/27 = 85,19%. Copertura esatta 23/68 = 33,82%. La precisione può salire se il sistema omette dati difficili. Per questo il collaudo controlla entrambe le misure e confronta i singoli campi.

## Ordine di realizzazione

### 1 · Riprodurre gli errori prima di intervenire

Fissare versione del codice, campione e impronte dei documenti. In un ambiente di prova ripetere la lettura delle cinque schede con cache vuota e poi con cache e coda pregresse. Registrare per ogni valore URL richiesto e finale, pagina o sezione, estratto breve, data di lettura, impronta, regola applicata e motivo di esclusione. Conservare i testi integrali nella cache privata già prevista. Confrontare il risultato con il fascicolo e con la scheda visibile, che possono contenere revisioni successive.

L'[indice di revisione](../review-index.json) associa anche Sofigreen a Economia circolare, il bando storico-artistico a Biblioteche e l'edizione 2026 a Volontariato 2024. L'inventario include letture precedenti. Per stabilire la causa occorre seguire il singolo estratto fino al documento da cui proviene.

### 2 · Isolare il bando e gli allegati

In [document_intelligence.py](../document_intelligence.py), applicare la stessa selezione del contenuto a testo e collegamenti, anche dopo il rendering. Oggi una seconda lettura dell'HTML originale può reintrodurre link esterni esclusi. Separare le schede correlate per contenitore e verificare che gli allegati successivi restino leggibili. Controllare anche la coda pregressa, i reindirizzamenti e il documento padre di ogni PDF. Un allegato di un altro bando può trovarsi sullo stesso dominio.

Conservare il ruolo della fonte per ogni passaggio. Un risultato trovato per somiglianza del titolo resta candidato anche per gli importi. In [temporal_recovery.py](../temporal_recovery.py) usare l'anno come segnale di controllo e verificare le eccezioni pluriennali. Separare pubblicazione, apertura, scadenza, proroga, seconda fase e rendicontazione. Una proroga sostituisce la data precedente solo se riguarda la stessa fase ed edizione. Mantenere la data originaria nel registro. Verificare che il recupero dei valori precedenti non ripristini un valore escluso.

### 3 · Distinguere le cifre e recuperare i campi

Per ogni importo memorizzare valuta, natura, ambito, edizione e indicazione di approssimazione. Per la scheda 14 confrontare la pagina che arrotonda a circa 9,5 milioni con il [regolamento della seconda edizione](https://www.fondorepubblicadigitale.it/wp-content/uploads/2026/03/Regolamento-iniziative-in-cofinanziamento_Seconda-edizione.pdf). Verificare se € 9.480.452 si riferisce allo stesso stanziamento e alla stessa data di efficacia. Solo in tal caso mostrare il dato puntuale con la fonte e conservare l'arrotondamento come riscontro. Tenere separati i massimali e il 50% richiesto ai cofinanziatori. Se il riferimento va corretto, pubblicare in parallelo i risultati del campione originario e di quello revisionato con motivazione e fonte.

| Gruppo di recupero | Campi mancanti | Intervento e prova |
|---|---:|---|
| Scadenze, aperture e orari | 15 + 2 + 2 | Leggere finestre e tabelle con etichette. Tenere l'ora associata alla sua data e al fuso dichiarato |
| Dotazioni, minimi, massimi e cofinanziamento | 6 + 1 + 1 + 2 | Distinguere importi complessivi, intervalli in USD, percentuali e soggetto tenuto a versarle |
| Durata, procedura e invio | 2 + 1 + 1 | Collegare `procedure_evidence` a `extract`. Provare le negazioni e distinguere durata massima e intervallo |
| Destinatari, anzianità, requisiti, territorio, partenariato e forma giuridica | 1 + 1 + 1 + 2 + 1 + 1 | Conservare eccezioni, limiti territoriali e obblighi distinti dalle preferenze |

Nel ciclo dei campi di `review` mancano `target`, `submission` e `legalForm`. Per `requirements`, `territory` e `partnership` il ramo corrente conserva solo riferimenti. Integrare valori strutturati esclusivamente in presenza di clausole esplicite. Un titolo di sezione da solo non basta. Mantenere compatibili `value`, `references` e `conflict`. Aggiungere un motivo facoltativo per le assenze, distinguendo mancato riesame, fonte inaccessibile, pagina illeggibile, ambito incerto, regola mancante e dato non presente dopo verifica. Usare OCR nei limiti esistenti e riprendere le pagine incomplete al ciclo successivo.

### 4 · Collaudo e rilascio

- Eseguire i test esistenti e aggiungere casi locali ripetibili per le cinque righe prioritarie. Variare date e cifre nei test per escludere risposte fissate nel codice. Provare due edizioni, allegato legittimo dopo i correlati, PDF estraneo, proroga, fase distinta, fonte irraggiungibile e riuso della cache.
- In [hybrid_research.py](../hybrid_research.py) conservare il confronto esatto originale. Separare fonti dirette e indicizzate. Associare a ogni campo il risultato prima e dopo. Escludere dalle previsioni i registri manuali, i valori conservati e le risposte attese. Segnalare le esecuzioni incomplete senza ridurre il denominatore.
- Verificare le 45 righe seguenti sulle fonti. Per i casi non documentabili conservare motivo, URL e ultimo tentativo. Ripetere il confronto su bandi di altri enti esclusi dalla messa a punto e riportare separatamente il risultato.
- Per il rilascio richiedere la risoluzione documentata dei cinque casi, nessuna perdita ingiustificata dei 23 riscontri, precisione almeno 95% sulle previsioni confrontabili e controllo della copertura. **Propongo una prima soglia di copertura dell'80%**, almeno 55 corrispondenze su 68, pari a 32 in più rispetto alla base. È un obiettivo progettuale da valutare dopo l'audit. Il 95% di precisione da solo non certifica l'accuratezza dell'archivio.
- Verificare sette giorni consecutivi in Europe/Rome con aggiornamento programmato riuscito, validazione JSON e riscontro sul [portale](https://associazionenodi.github.io/nodi-osservatorio-bandi/). Registrare data, esecuzione e versione dei dati. Due esecuzioni nello stesso giorno valgono un giorno. Confrontare le cinque schede e provare ricerca e filtri su desktop e telefono.
- Fino al superamento del collaudo mantenere attiva la versione corrente. In caso di regressione dopo il passaggio ripristinare codice e dati dall'ultima coppia validata, verificare la pagina pubblica e conservare i log per la diagnosi.

## Registro iniziale delle 45 verifiche

Le prime cinque righe hanno priorità. I riferimenti sono quelli del [campione esistente](../reference-sample.json) e richiedono riscontro indipendente. La colonna automatica riguarda l'estrazione fresca. Il trattino indica un dato assente.

| Scheda e fonte da verificare | Campo | Automatico | Riferimento | Provenienza |
|---|---|---|---|---|
| [Iniziative in cofinanziamento inclusione digitale](<https://www.fondorepubblicadigitale.it/iniziative-cofinanziamento/>) · `14` | budget | Conflitto | Circa € 9.500.000 | direct |
| [Bando storico-artistico e culturale](<https://www.fondazioneconilsud.it/bandi/bando-storico-artistico-e-culturale/>) · `auto-b7c1303433601022c068` | deadlineDate | 2025-11-03 | 2026-03-18 | direct |
| [Bando per l’economia circolare al Sud](<https://www.fondazioneconilsud.it/bandi/bando-per-leconomia-circolare-al-sud/>) · `auto-aecd83976c7751153986` | deadlineDate | 2024-07-19 | 2024-11-29 | direct |
| [Bando Biblioteche e Comunità – Terza edizione](<https://www.fondazioneconilsud.it/bandi/bando-biblioteche-e-comunita-terza-edizione/>) · `auto-2b0b23332c9b7f67094c` | deadlineDate | 2026-03-18 | 2023-07-28 | direct |
| [Bando Volontariato 2024](<https://www.fondazioneconilsud.it/bandi/bando-volontariato-2024/>) · `auto-98e12e2ccad3ecd0768f` | budget | € 4.000.000 | € 3.000.000 | direct |
| [Erase Indifference Challenge 2026](<https://www.eraseindifference.org/challenge/>) · `6` | deadlineDate | — | 2026-12-11 | indexed-only |
| [Nave Italia progetti 2027](<https://www.naveitalia.org/progetti/presenta-il-tuo-progetto/>) · `7` | co | — | 50% del costo a bordo, oltre ai trasferimenti | indexed-only |
| [Iniziativa Beni confiscati 2026](<https://www.fondazioneconilsud.it/bandi/iniziativa-2026-per-la-valorizzazione-dei-beni-confiscati-alle-mafie/>) · `8` | budget | — | € 2.000.000 | direct |
| [Iniziativa Beni confiscati 2026](<https://fondazioneconilsud.it/2026/02/13/beni-confiscati-assegnazione-e-valorizzazione-presentazione-online/>) · `8` | procedure | — | A sportello | indexed-only |
| [Fabbrica Spazi Civici per la Gioventù](<https://www.politichegiovanili.gov.it/comunicazione/avvisi-e-bandi/politiche-giovanili/fabbrica/>) · `10` | duration | — | 18–24 mesi | indexed-only |
| [Fabbrica Spazi Civici per la Gioventù](<https://www.politichegiovanili.gov.it/comunicazione/avvisi-e-bandi/politiche-giovanili/fabbrica/>) · `10` | closingTime | — | 12:00 | indexed-only |
| [Fabbrica Spazi Civici per la Gioventù](<https://www.politichegiovanili.gov.it/comunicazione/news/2026/10/webinar-fabbrica>) · `10` | budget | — | € 27.000.000 | indexed-only |
| [Iniziative in cofinanziamento inclusione digitale](<https://www.fondorepubblicadigitale.it/iniziative-cofinanziamento/>) · `14` | co | — | 50% minimo da enti cofinanziatori | direct |
| [Incentivi ETS assunzioni persone con disabilità under 35](<https://disabilita.governo.it/it/avvisi-e-bandi/pubblicato-il-decreto-per-gli-incentivi-al-lavoro-delle-persone-con-disabilita-negli-enti-del-terzo-settore/>) · `15` | target | — | Persone con disabilità di età inferiore a 35 anni | indexed-only |
| [Fondo di beneficenza Intesa Sanpaolo 2025-2026](<https://group.intesasanpaolo.com/it/sociale/fondo-di-beneficenza/linee-guida>) · `16` | constitutionAge | — | 2 anni, salvo cooperative e imprese sociali | direct |
| [Fondo nazionale rievocazione storica 2027](<https://spettacolo.cultura.gov.it/bando-fondo-nazionale-rievocazione-storica-2027-attivazione-della-modulistica-online-per-la-presentazione-delle-domande-di-contributo/>) · `21` | openingDate | — | 2026-11-03 | indexed-only |
| [Fondo nazionale rievocazione storica 2027](<https://spettacolo.cultura.gov.it/bando-fondo-nazionale-rievocazione-storica-2027-attivazione-della-modulistica-online-per-la-presentazione-delle-domande-di-contributo/>) · `21` | deadlineDate | — | 2027-01-31 | indexed-only |
| [KA1 mobilità personale nello sport](<https://erasmus-plus.ec.europa.eu/mt/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `23` | deadlineDate | — | 2027-02-11 | indexed-only |
| [KA1 mobilità istruzione e formazione professionale](<https://erasmus-plus.ec.europa.eu/mt/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `25` | deadlineDate | — | 2027-02-18 | indexed-only |
| [KA1 mobilità educazione adulti](<https://erasmus-plus.ec.europa.eu/mt/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `26` | deadlineDate | — | 2027-02-18 | indexed-only |
| [KA1 mobilità nel settore scuola](<https://erasmus-plus.ec.europa.eu/mt/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `27` | deadlineDate | — | 2027-02-18 | indexed-only |
| [Presentazione progetti a Enel Cuore](<https://www.enelcuore.it/supporto-presentazione-progetti-terzo-settore>) · `32` | submission | — | Piattaforma digitale dedicata | legacy-rechecked-direct |
| [Cofinanziamento infrastrutturazione sociale Mezzogiorno](<https://www.fondazioneconilsud.it/bandi/iniziative-in-cofinanziamento/>) · `33` | requirements | — | Enti erogatori e soggetti non profit | direct |
| [Internet Freedom Fund](<https://www.opentech.fund/funds/internet-freedom-fund/>) · `38` | min | — | USD 10.000 | direct |
| [Internet Freedom Fund](<https://www.opentech.fund/funds/internet-freedom-fund/>) · `38` | max | — | USD 900.000 | direct |
| [Internet Freedom Fund](<https://www.opentech.fund/funds/internet-freedom-fund/>) · `38` | duration | — | Fino a 24 mesi | direct |
| [Erasmus+ 2027 – partenariati su piccola scala](<https://erasmus-plus.ec.europa.eu/it/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `41` | deadlineDate | — | 2027-03-09 | legacy-rechecked-index |
| [Corpo europeo di solidarietà – squadre in aree prioritarie](<https://youth.europa.eu/solidarity/organisations/calls-for-proposals_en/>) · `45` | deadlineDate | — | 2027-03-04 | indexed-only |
| [Cultura nei piccoli comuni – Edizione 2](<https://pianoolivetti.cultura.gov.it/percorsi/piccoli-comuni-seconda-edizione>) · `46` | territory | — | Comuni italiani con meno di 25.000 abitanti | indexed-only |
| [Erasmus+ 2027 – KA152 Scambi di giovani](<https://erasmus-plus.ec.europa.eu/it/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `47` | deadlineDate | — | 2027-02-11 | legacy-rechecked-index |
| [Erasmus+ 2027 – KA153 Mobilità animatori socioeducativi](<https://erasmus-plus.ec.europa.eu/it/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `48` | deadlineDate | — | 2027-02-11 | legacy-rechecked-index |
| [Erasmus+ 2027 – KA154 Partecipazione dei giovani](<https://erasmus-plus.ec.europa.eu/it/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `49` | deadlineDate | — | 2027-02-11 | legacy-rechecked-index |
| [Erasmus+ 2027 – DiscoverEU Inclusione](<https://erasmus-plus.ec.europa.eu/it/resources-and-tools/documents-and-guidelines/call-for-proposals-2027-erasmus-programme>) · `50` | deadlineDate | — | 2027-02-11 | legacy-rechecked-index |
| [Regione Campania – Iniziative di rilevanza locale del Terzo Settore (artt. 72 e 73)](<https://www.regione.campania.it/regione-informa/notizie/terzo-settore-richiesta-contributi-iniziative-rilevanza-locale-al-servizio-digitale>) · `53` | openingDate | — | 2026-08-03 | direct |
| [Regione Campania – Iniziative di rilevanza locale del Terzo Settore (artt. 72 e 73)](<https://www.regione.campania.it/regione-informa/notizie/terzo-settore-richiesta-contributi-iniziative-rilevanza-locale-al-servizio-digitale>) · `53` | deadlineDate | — | 2026-09-24 | direct |
| [Regione Campania – Iniziative di rilevanza locale del Terzo Settore (artt. 72 e 73)](<https://www.regione.campania.it/regione-informa/notizie/terzo-settore-richiesta-contributi-iniziative-rilevanza-locale-al-servizio-digitale>) · `53` | closingTime | — | 17:00 | direct |
| [Regione Campania – Iniziative di rilevanza locale del Terzo Settore (artt. 72 e 73)](<https://www.regione.campania.it/regione-informa/notizie/terzo-settore-richiesta-contributi-iniziative-rilevanza-locale-al-servizio-digitale>) · `53` | partnership | — | Obbligatorio | direct |
| [Regione Campania – Iniziative di rilevanza locale del Terzo Settore (artt. 72 e 73)](<https://www.regione.campania.it/regione-informa/notizie/terzo-settore-richiesta-contributi-iniziative-rilevanza-locale-al-servizio-digitale>) · `53` | legalForm | — | ODV, APS e Fondazioni iscritte al RUNTS | direct |
| [Bando Volontariato 2026](<https://fondazioneconilsud.it/bandi/bando-volontariato-2026/>) · `auto-64ea499646dc829b5967` | budget | — | € 4.000.000 | legacy-rechecked-index |
| [Bando Volontariato 2026](<https://fondazioneconilsud.it/bandi/bando-volontariato-2026/>) · `auto-64ea499646dc829b5967` | deadlineDate | — | 2026-09-30 | legacy-rechecked-index |
| [Bando Volontariato 2026](<https://fondazioneconilsud.it/bandi/bando-volontariato-2026/>) · `auto-64ea499646dc829b5967` | territory | — | Piccoli comuni delle aree interne del Mezzogiorno, massimo 5.000 abitanti | legacy-rechecked-index |
| [Avviso per la valorizzazione della “Biblioteca multimediale Peter Mozino” di Montebello Jonico (RC)](<https://www.fondazioneconilsud.it/bandi/avviso-per-la-valorizzazione-della-biblioteca-multimediale-peter-mozino-di-montebello-jonico-rc/>) · `auto-3279be71c4bf0ce89c8d` | budget | — | € 30.000 | direct |
| [Avviso pubblico per la valorizzazione del Complesso Monumentale del San Giovanni di Catanzaro](<https://www.fondazioneconilsud.it/bandi/avviso-pubblico-per-la-valorizzazione-del-complesso-monumentale-del-san-giovanni-di-catanzaro/>) · `auto-67c3460a5f3145e6dfba` | budget | — | € 500.000 | direct |
| [Bando per la valorizzazione dei Beni confiscati alle mafie 2023](<https://www.fondazioneconilsud.it/bandi/bando-per-la-valorizzazione-dei-beni-confiscati-alle-mafie/>) · `auto-ab38ed9d59c730b313bd` | deadlineDate | — | 2023-09-14 | direct |
| [Play District: Avviso pubblico per la creazione di spazi civici di comunità - Avviso scaduto il 30/09/2022 ore 12:00](<https://www.politichegiovanili.gov.it/politiche-giovanili/avvisi-pubblici-e-progetti-di-politiche-giovanili/bando-play-district/>) · `auto-8067647d7c1558e89b12` | budget | — | € 10.000.000 | direct |
