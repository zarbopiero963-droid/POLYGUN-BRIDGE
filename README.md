# 🔫 POLYGUN-BRIDGE

Independent Telegram Integration & Management System for PolyGun

Python · Telethon · Aiogram · SQLite · Linux · Self-Hosted · 24/7

Versione: 0.1.0
Stato: In progettazione
Distribuzione: uso personale; repository attualmente pubblico
Ambiente: Linux
Licenza: Proprietaria — tutti i diritti riservati

---

1. Panoramica del progetto

POLYGUN-BRIDGE è un'applicazione Python indipendente e self-hosted progettata per integrare diverse fonti Telegram con il bot PolyGun.

Il progetto nasce per consentire la ricezione, l'interpretazione e la gestione centralizzata dei messaggi Telegram, attraverso un servizio persistente installato su una VPS Linux e controllabile mediante un bot Telegram personale.

L'applicazione non richiede un sito web, un server MCP o un'interfaccia desktop.

Ogni installazione utilizza esclusivamente le credenziali e l'account Telegram del proprietario.

---

2. Obiettivi principali

- Funzionamento continuativo H24.
- Gestione centralizzata delle fonti Telegram.
- Integrazione con PolyGun mediante Telethon.
- Interpretazione strutturata dei messaggi ricevuti.
- Consultazione dei mercati Polymarket.
- Monitoraggio delle risposte di PolyGun.
- Gestione dei pulsanti inline informativi.
- Consultazione di saldo, portafoglio e ordini.
- Bot Telegram gestionale personale.
- Protezione contro messaggi duplicati.
- Gestione degli errori e delle disconnessioni.
- Storico persistente.
- Installazione semplificata su Linux.
- Protezione delle credenziali.
- Arresto di emergenza.
- Aggiornamenti controllati.

---

3. Principi del progetto

POLYGUN-BRIDGE deve essere:

- Indipendente: nessuna dipendenza da altri progetti personali.
- Self-hosted: installato su una VPS controllata dal proprietario.
- Privato: nessuna condivisione delle credenziali con terzi.
- Configurabile: gestione delle impostazioni tramite Telegram.
- Modulare: componenti separati e aggiornabili.
- Affidabile: recupero controllato dagli errori.
- Tracciabile: registrazione delle attività.
- Sicuro: accessi limitati e protezione della sessione Telegram.
- Leggero: consumo contenuto di risorse.
- Estensibile: predisposto per future funzionalità autorizzate.

---

4. Architettura generale

Fonti Telegram:

- Gruppi.
- Canali.
- Bot.
- Chat private.
- Messaggi salvati.

↓

Ricevitore Telethon

↓

Validazione e interpretazione dei messaggi

↓

Gestione delle richieste e delle code

↓

Interfaccia PolyGun

↓

Monitoraggio delle risposte

↓

Database SQLite e notifiche

↓

Bot Telegram gestionale personale

Il sistema deve mantenere separati il ricevitore Telegram, il motore di interpretazione, l'interfaccia PolyGun, il database e il pannello gestionale.

---

5. Fonti Telegram supportate

Fonte| Supporto previsto
Gruppi pubblici| Sì
Gruppi privati| Sì
Canali pubblici| Sì
Canali privati| Sì
Bot Telegram| Sì
Chat private| Sì
Messaggi salvati| Sì
Fonti multiple contemporanee| Sì

L'accesso è subordinato ai permessi effettivi dell'account Telegram autenticato.

Gestione delle fonti

Ogni fonte deve poter essere:

- Aggiunta.
- Rimossa.
- Modificata.
- Attivata.
- Disattivata.
- Rinominata.
- Associata a un formato di messaggio.
- Sottoposta a controlli di validazione.

Le fonti devono essere identificabili mediante ID Telegram o altri identificatori supportati.

Nessuna fonte non autorizzata deve essere elaborata.

---

6. Motore di interpretazione dei messaggi

Il motore deve supportare differenti formati di messaggi Telegram.

Informazioni riconoscibili

- URL Polymarket.
- Nome dell'evento.
- Sport.
- Competizione.
- Squadre.
- Data dell'evento.
- Tipologia di mercato.
- Esito.
- Prezzo.
- Quota.
- Importo indicato.
- Identificativo del messaggio.
- Fonte del messaggio.
- Timestamp.
- Informazioni aggiuntive.

Formati supportati

- Testo semplice.
- Messaggi strutturati.
- Messaggi inoltrati.
- Messaggi contenenti URL.
- Messaggi multilinea.
- Formati personalizzati.
- Dati JSON ricevuti come testo.

Validazione

Il sistema deve riconoscere:

- Messaggi incompleti.
- Link non validi.
- Mercati ambigui.
- Importi non validi.
- Valori mancanti.
- Messaggi obsoleti.
- Messaggi duplicati.
- Formati sconosciuti.
- Fonti non autorizzate.

Le informazioni estratte devono essere conservate nello storico.

Nessuna interpretazione ambigua deve essere considerata automaticamente valida.

---

7. Integrazione PolyGun

PolyGun è un bot Telegram indipendente che consente di interagire con i mercati Polymarket.

POLYGUN-BRIDGE utilizza Telethon per comunicare attraverso l'account Telegram autenticato del proprietario.

Funzionalità informative previste

- Apertura dei mercati tramite URL.
- Lettura delle risposte.
- Riconoscimento degli eventi.
- Consultazione dei mercati disponibili.
- Lettura delle quote.
- Lettura dei prezzi YES e NO.
- Lettura della liquidità.
- Lettura dei volumi.
- Lettura delle informazioni temporali.
- Consultazione del saldo.
- Consultazione del portafoglio.
- Consultazione degli ordini.
- Consultazione dello storico disponibile.

Le funzionalità effettive dipendono dai menu e dalle risposte disponibili in PolyGun.

Limitazioni conosciute

- PolyGun non dispone attualmente di un'API ufficiale per sviluppatori, secondo quanto comunicato dal supporto.
- Non è disponibile un comando unico documentato per specificare mercato, esito e importo.
- La modalità Expert elimina le conferme aggiuntive, ma non elimina la navigazione dei menu.
- Non risulta disponibile una modalità PAPER nativa.
- Le operazioni con fondi reali rimangono sotto il controllo dell'utente.

---

8. Mercati supportati

L'architettura deve essere indipendente dalla tipologia di mercato.

Mercati sportivi

- Moneyline.
- Vincente.
- Pareggio.
- Handicap.
- Spread.
- Over/Under.
- Totali.
- Mercati alternativi.
- Altri mercati disponibili tramite PolyGun.

Prediction markets

- YES.
- NO.
- Eventi binari.
- Eventi con esiti multipli.
- Altre tipologie supportate da Polymarket.

L'effettiva compatibilità di ciascuna tipologia deve essere verificata individualmente.

---

9. Parametri economici conosciuti

Informazioni comunicate dal supporto PolyGun:

Parametro| Valore
Importo minimo| $1,10
Minimo Market Order| $1,10
Minimo Limit Order| $1,10
Commissione standard acquisto| 1%
Commissione standard vendita| 1%
Commissione ridotta acquisto| 0,5% (confermata dal supporto)
Condizione commissione ridotta| Sempre applicata quando il prezzo della share è superiore a $0,90
Commissioni| Aggiunte all'importo dell'ordine
Valuta| USD

Esempio teorico

Importo: $1,10.

Commissione standard: $0,011.

Costo complessivo teorico: $1,111, esclusi eventuali costi aggiuntivi Polymarket.

Secondo il supporto PolyGun, le commissioni non vengono arrotondate. Esistono anche commissioni Polymarket, visualizzate on-chain insieme alle commissioni del servizio sotto la denominazione «PolyGun Fees». Il costo totale effettivo resta da verificare mediante riscontro delle transazioni personali.

Informazioni da confermare

- Importo e condizioni delle commissioni aggiuntive Polymarket.
- Eventuali costi di rete.
- Dettagli delle impostazioni di slippage disponibili per il copy trading.

### Prezzo e slippage

Il prezzo mostrato nel mercato non garantisce il prezzo medio di esecuzione. Il supporto conferma che gli ordini a mercato dipendono dalla profondità del book: se il livello a $0,50 contiene solo 100 shares, un acquisto di 200 shares può avere un prezzo medio superiore. Il 31 dicembre 2026 il supporto PolyGun ha confermato che la tolleranza massima di slippage configurabile è disponibile esclusivamente per il copy trading, non per i normali ordini a mercato. Nella stessa conversazione ha confermato che la commissione di acquisto dello 0,5% si applica sempre quando il prezzo della share supera $0,90.

I valori economici non devono essere considerati immutabili.

---

10. Bot Telegram gestionale

Il proprietario deve poter controllare l'applicazione direttamente da Telegram.

Menu principale

🟢 Avvia servizio

🔴 Arresta servizio

📡 Fonti Telegram

⚙️ Impostazioni

⚽ Mercati

💰 Saldo

📂 Portafoglio

📋 Ordini

📊 Statistiche

📜 Storico

🔔 Notifiche

🛡 Sicurezza

🖥 Stato VPS

🔄 Riavvia servizio

ℹ️ Informazioni

Comandi previsti

- "/start" — Menu principale.
- "/help" — Guida.
- "/status" — Stato del servizio.
- "/sources" — Gestione fonti.
- "/settings" — Impostazioni.
- "/markets" — Consultazione mercati.
- "/balance" — Consultazione saldo.
- "/portfolio" — Consultazione portafoglio.
- "/orders" — Consultazione ordini.
- "/history" — Storico.
- "/stats" — Statistiche.
- "/logs" — Diagnostica.
- "/pause" — Sospensione del servizio.
- "/resume" — Ripresa del servizio.
- "/stop" — Arresto del servizio.
- "/system" — Risorse della VPS.
- "/version" — Versione installata.

I comandi devono essere accessibili esclusivamente agli utenti autorizzati.

---

11. Gestione delle notifiche

Il sistema deve poter notificare:

- Avvio del servizio.
- Arresto del servizio.
- Riavvio.
- Nuova fonte configurata.
- Messaggio ricevuto.
- Messaggio interpretato.
- Messaggio rifiutato.
- Messaggio duplicato.
- Mercato non riconosciuto.
- Risposta ricevuta da PolyGun.
- Timeout.
- Disconnessione Telegram.
- Riconnessione Telegram.
- Errori di autenticazione.
- Errori del database.
- Risorse VPS insufficienti.
- Aggiornamento disponibile.
- Arresto di emergenza.

Le notifiche devono essere configurabili individualmente.

---

12. Protezione contro i duplicati

Il sistema deve impedire l'elaborazione ripetuta dello stesso messaggio.

I controlli devono considerare:

- ID della fonte.
- ID del messaggio.
- Timestamp.
- Hash del contenuto.
- Stato di elaborazione.
- Messaggi inoltrati ripetutamente.
- Riconnessioni Telegram.
- Riavvii del servizio.

Lo stato deve essere persistente nel database.

In presenza di uno stato incerto, il sistema deve sospendere la richiesta interessata e notificare l'utente.

---

13. Gestione degli errori

Il programma deve gestire:

- Timeout.
- Errori di rete.
- Disconnessioni.
- FloodWait Telegram.
- Sessioni scadute.
- Autenticazione non valida.
- Risposte incomplete.
- Pulsanti non disponibili.
- Modifiche ai menu PolyGun.
- Messaggi inattesi.
- Database non disponibile.
- Disco insufficiente.
- Memoria insufficiente.
- Arresti improvvisi.

I tentativi di riconnessione devono rispettare i limiti Telegram.

Non devono essere effettuati tentativi illimitati o aggressivi.

---

14. Database persistente

Il database iniziale sarà SQLite.

Informazioni conservate

- Configurazione generale.
- Fonti autorizzate.
- Messaggi ricevuti.
- Informazioni estratte.
- Risposte PolyGun.
- Mercati consultati.
- Stati delle richieste.
- Eventi diagnostici.
- Errori.
- Notifiche.
- Identificativi dei duplicati.
- Versione del programma.
- Storico delle modifiche alle impostazioni.

Requisiti

- Persistenza dopo il riavvio.
- Transazioni coerenti.
- Backup.
- Ripristino.
- Migrazioni dello schema.
- Controlli di integrità.
- Protezione dei dati sensibili.
- Politiche configurabili di conservazione.

---

15. Sicurezza e autenticazione

La sicurezza rappresenta un requisito fondamentale.

Credenziali richieste

- Telegram API ID.
- Telegram API Hash.
- Sessione Telethon.
- Token del bot gestionale.
- ID Telegram del proprietario.

Protezioni obbligatorie

- Nessuna credenziale nel repository.
- Nessuna credenziale nei log.
- File di configurazione protetti.
- Permessi Linux restrittivi.
- Accesso limitato al proprietario.
- Sessione Telegram isolata.
- Autenticazione Telegram eseguita personalmente.
- Supporto alla verifica in due passaggi.
- Protezione del token del bot.
- Esclusione dei segreti dai backup non cifrati.
- Revoca e sostituzione delle credenziali.
- Arresto controllato.

Il file di sessione Telethon deve essere considerato una credenziale sensibile equivalente a un accesso autenticato all'account Telegram.

---

16. Arresto di emergenza

Il sistema deve prevedere un arresto globale accessibile dal bot gestionale.

L'arresto deve:

- Sospendere la ricezione operativa.
- Interrompere l'elaborazione delle nuove richieste.
- Conservare lo storico.
- Registrare il motivo dell'arresto.
- Segnalare eventuali richieste ancora pendenti.
- Impedire riattivazioni non autorizzate.

L'arresto locale del servizio non implica automaticamente la cancellazione di eventuali ordini già presenti su PolyGun.

---

17. Monitoraggio della VPS

Il bot gestionale deve mostrare:

- Utilizzo CPU.
- RAM totale.
- RAM disponibile.
- Spazio disco.
- Uptime.
- Stato del processo Python.
- Stato della connessione Telegram.
- Stato del database.
- Ultimo messaggio ricevuto.
- Ultima risposta PolyGun.
- Numero di errori.
- Versione installata.

Le soglie di allarme devono essere configurabili.

---

18. Requisiti hardware indicativi

Risorsa| Minimo indicativo| Consigliato
CPU| 1 vCPU| 2 vCPU
RAM| 1 GB| 2 GB
Disco| 5 GB| 10–20 GB
Sistema| Linux| Debian 12 / Ubuntu 24.04
Connessione| Internet stabile| Internet stabile H24

I requisiti definitivi saranno stabiliti dopo i test di carico.

---

19. Stack tecnologico

Componente| Tecnologia
Linguaggio| Python
Client Telegram| Telethon
Bot gestionale| Aiogram
Database| SQLite
Configurazione| Variabili ambiente e file protetti
Logging| Python Logging
Test| Pytest
Servizio Linux| systemd, se disponibile
Versionamento| Git
Repository| GitHub
CI| GitHub Actions
Hosting| VPS Linux

---

20. Struttura prevista del repository

- "README.md" — Documentazione principale.
- "LICENSE" — Condizioni di licenza.
- "CHANGELOG.md" — Storico delle versioni.
- "SECURITY.md" — Politiche di sicurezza.
- "requirements.txt" — Dipendenze Python.
- "pyproject.toml" — Configurazione progetto.
- ".env.example" — Configurazione di esempio senza segreti.
- ".gitignore" — Esclusioni Git.
- "src/" — Codice sorgente.
- "src/core/" — Componenti principali.
- "src/telegram/" — Connessione Telegram.
- "src/sources/" — Gestione delle fonti.
- "src/parsers/" — Interpretazione dei messaggi.
- "src/polygun/" — Interfaccia informativa PolyGun.
- "src/management_bot/" — Bot gestionale.
- "src/database/" — Database e migrazioni.
- "src/security/" — Protezioni.
- "src/notifications/" — Notifiche.
- "src/monitoring/" — Diagnostica.
- "tests/" — Test automatici.
- "scripts/" — Installazione e manutenzione.
- "deploy/" — Configurazioni di distribuzione.
- "docs/" — Documentazione tecnica.
- ".github/workflows/" — Continuous Integration.

---

21. Installazione prevista

La procedura di installazione dovrà comprendere:

1. Verifica del sistema operativo.
2. Verifica delle risorse disponibili.
3. Creazione dell'ambiente Python isolato.
4. Installazione delle dipendenze.
5. Configurazione protetta delle credenziali.
6. Autenticazione personale Telegram.
7. Configurazione del bot gestionale.
8. Inizializzazione del database.
9. Verifica della connessione.
10. Collaudo della messaggistica.
11. Configurazione del servizio H24.
12. Verifica del riavvio.
13. Generazione del rapporto di installazione.

L'installer non deve modificare servizi estranei al progetto.

---

22. Backup e ripristino

Il sistema deve supportare:

- Backup manuali.
- Backup programmabili.
- Backup della configurazione.
- Backup del database.
- Verifica dell'integrità.
- Ripristino controllato.
- Conservazione configurabile.
- Protezione dei dati sensibili.

Il ripristino non deve riattivare automaticamente richieste precedentemente sospese o incerte.

---

23. Aggiornamenti

Gli aggiornamenti devono prevedere:

- Verifica della versione.
- Backup preventivo.
- Controllo delle dipendenze.
- Verifica dell'integrità.
- Migrazione del database.
- Arresto controllato.
- Installazione.
- Riavvio.
- Test di funzionamento.
- Rollback in caso di errore.

Nessun aggiornamento deve compromettere la sessione Telegram o lo storico.

---

24. Strategia di collaudo

Fase A — Test offline

- Interpretazione dei messaggi.
- Validazione dei dati.
- Risposte simulate.
- Pulsanti informativi simulati.
- Gestione duplicati.
- Timeout.
- Errori.
- Persistenza.
- Riavvio.
- Backup e ripristino.

Fase B — Telegram autentico

- Autenticazione.
- Ricezione da gruppi.
- Ricezione da canali.
- Ricezione da bot.
- Ricezione da chat private.
- Sincronizzazione con il telefono.
- Gestione del bot personale.

Fase C — PolyGun autentico

- Riconoscimento dei link.
- Consultazione degli eventi.
- Lettura dei mercati.
- Lettura dei prezzi.
- Lettura della liquidità.
- Consultazione del saldo.
- Consultazione del portafoglio.
- Consultazione degli ordini.
- Riconoscimento delle risposte inattese.

Fase D — Verifica operativa personale

Le eventuali operazioni con fondi reali saranno effettuate e confermate personalmente dall'utente.

Non è prevista la realizzazione di un motore PAPER completo, poiché PolyGun non offre attualmente una modalità PAPER nativa conosciuta.

Fase E — Stabilità H24

- Monitoraggio delle risorse.
- Verifica delle disconnessioni.
- Verifica delle riconnessioni.
- Controllo dei duplicati.
- Persistenza del database.
- Riavvio controllato.
- Rapporto finale.

---

25. Roadmap di sviluppo

V0.1 — Fondamenta

- [ ] Repository privato.
- [ ] Architettura Python.
- [ ] Configurazione ambiente.
- [ ] Database SQLite.
- [ ] Logging.
- [ ] Sicurezza di base.
- [ ] CI automatizzata.

V0.2 — Telegram

- [ ] Integrazione Telethon.
- [ ] Autenticazione protetta.
- [ ] Gestione delle fonti.
- [ ] Ricezione dei messaggi.
- [ ] Interpretazione dei messaggi.
- [ ] Protezione duplicati.

V0.3 — PolyGun

- [ ] Consultazione dei mercati.
- [ ] Lettura delle risposte.
- [ ] Riconoscimento dei menu informativi.
- [ ] Consultazione saldo.
- [ ] Consultazione portafoglio.
- [ ] Consultazione ordini.
- [ ] Gestione degli errori.

V0.4 — Bot gestionale

- [ ] Integrazione Aiogram.
- [ ] Menu principale.
- [ ] Gestione fonti.
- [ ] Impostazioni.
- [ ] Notifiche.
- [ ] Storico.
- [ ] Diagnostica.
- [ ] Arresto di emergenza.

V0.5 — Installazione e manutenzione

- [ ] Installer Linux.
- [ ] Avvio automatico.
- [ ] Backup.
- [ ] Ripristino.
- [ ] Aggiornamenti.
- [ ] Rollback.

V1.0 — Prima versione stabile

- [ ] Test automatici completati.
- [ ] Collaudo Telegram autentico.
- [ ] Collaudo informativo PolyGun.
- [ ] Verifica sicurezza.
- [ ] Test H24.
- [ ] Documentazione completa.
- [ ] Certificazione delle funzionalità effettivamente verificate.

---

26. Autorizzazioni e conformità

Il supporto PolyGun ha comunicato che le interazioni programmatiche tramite Telegram sono consentite, subordinatamente alle condizioni di Telegram.

La conferma ricevuta riguarda l'utilizzo di client come Telethon e le interazioni automatizzate con il bot.

La documentazione delle autorizzazioni deve essere conservata privatamente.

Restano da verificare:

- Condizioni applicabili di Telegram.
- Condizioni applicabili di Polymarket.
- Eventuali limitazioni territoriali.
- Requisiti normativi.
- Requisiti legali e condizioni degli altri servizi per una futura distribuzione commerciale.

Il supporto PolyGun ha dichiarato di non porre restrizioni al modello di distribuzione indipendente self-hosted descritto, inclusa la vendita di licenze. Tale risposta non equivale a una licenza formale, né a un'autorizzazione da parte di Telegram, Polymarket o autorità competenti.

---

27. Modello di distribuzione

POLYGUN-BRIDGE nasce come software personale e privato.

Non è previsto inizialmente:

- Un servizio SaaS.
- Un'infrastruttura multiutente.
- Un sistema di abbonamenti.
- La custodia di fondi di terzi.
- La gestione delle credenziali di altri utenti.
- Un sito web commerciale.

Un'eventuale distribuzione futura potrà avvenire mediante licenza software self-hosted. Il supporto PolyGun non ha indicato restrizioni per tale modello; restano da verificare gli altri requisiti contrattuali e legali applicabili. La priorità attuale resta lo sviluppo e il collaudo per uso personale.

Ogni eventuale installazione sarà indipendente e gestita dal rispettivo proprietario.

---

28. Documentazione ufficiale di riferimento

PolyGun:

https://polygun.gitbook.io/polygun-docs

Indice completo:

https://polygun.gitbook.io/polygun-docs/llms.txt

Buying Positions:

https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/trading-on-the-bot/buying-positions

Trading Mode:

https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/settings/trading-mode

Telethon:

https://docs.telethon.dev/

Telegram API:

https://core.telegram.org/api

Telegram Bot API:

https://core.telegram.org/bots/api

Aiogram:

https://docs.aiogram.dev/

Polymarket:

https://polymarket.com/

---

29. Licenza e proprietà intellettuale

Copyright © 2026 POLYGUN-BRIDGE.

Tutti i diritti riservati.

Il codice sorgente è inizialmente destinato all'utilizzo privato del proprietario del progetto.

Nessuna autorizzazione alla redistribuzione, alla rivendita o alla pubblicazione del codice viene concessa implicitamente.

Le condizioni di una futura licenza commerciale saranno definite separatamente.

Le dipendenze di terze parti mantengono le rispettive licenze.

---

30. Disclaimer

POLYGUN-BRIDGE è un progetto indipendente.

Non è un prodotto ufficiale di PolyGun, Telegram o Polymarket e non implica affiliazione, partnership o approvazione commerciale da parte di tali servizi.

Il software non custodisce fondi e non fornisce consulenza finanziaria.

L'utilizzatore è responsabile delle proprie credenziali, delle proprie decisioni e del rispetto delle condizioni applicabili.

Le funzionalità descritte rappresentano obiettivi progettuali fino al completamento dei relativi test.

---

POLYGUN-BRIDGE

Private. Independent. Self-hosted. Telegram-native. 

## Estensione universale multiprovider

Le 30 sezioni precedenti restano il riferimento funzionale. POLYGUN-BRIDGE supporta adattatori informativi indipendenti. PolyGun è il primo provider parzialmente integrato. PolyCopy resta in valutazione, senza connessione o comandi. La rete è disabilitata per impostazione predefinita. Il titolare mantiene il controllo esclusivo dei fondi.

- [Architettura e isolamento](docs/UNIVERSAL_ARCHITECTURE.md)
- [Contratti di normalizzazione](docs/UNIVERSAL_MAPPING.md)
- [Interfaccia degli adattatori](docs/PROVIDER_INTERFACE.md)
- [Capacità e prove disponibili](docs/PROVIDER_CAPABILITIES.md)
- [Procedura di integrazione](docs/PROVIDER_INTEGRATION_GUIDE.md)
- [Matrice dei requisiti](docs/REQUIREMENTS_MATRIX.md) e [roadmap](docs/ROADMAP.md)

Il nuovo schema SQLite è la versione 4. Prima della migrazione creare un archivio cifrato verificato. Il funzionamento H24 e la compatibilità con le schermate reali restano da collaudare.

## Catalogo inline del provider

Nella chat privata del gestionale, il proprietario usa `/inline` o `/inline 2` per sfogliare le schermate osservate del provider selezionato. Il catalogo registra anche i controlli sconosciuti, oscurandone il testo. I tasti di pagina agiscono solo sul catalogo locale. Nessun callback autentico è abilitato.

Prima del passaggio a SQLite v5 conservare una copia cifrata del database e la release precedente. Vedere [procedura operativa](docs/OPERATIONS.md) e [campi del catalogo](docs/UNIVERSAL_MAPPING.md).

### Consultare le revisioni dal gestionale

Dopo la selezione del provider, usare `/menus` e scegliere una schermata. I pulsanti locali mostrano i dettagli e il confronto con la revisione precedente. `/capabilities` distingue le fonti di verifica e mostra con la barra iniziale solo i comandi informativi disponibili. Vedere il [manuale operativo](docs/OPERATIONS.md) per pagine, notifiche e limiti.

## Segnali Telegram universali · issue #20

Il proprietario configura ogni fonte con `/sources format ID standard` e `/signals ID`. Per leggere gli ultimi ingressi usa `/signal`, poi `/signal ID` per il dettaglio. Il formato automatico riconosce anche `https://polymarket.com/it/sports/demo/match + Over 2.5 YES` (esempio sintetico). L'esito YES si riferisce alla selezione Over. Il link da solo non identifica il mercato.

I segnali restano sospesi. La verifica locale richiede un catalogo economico verificato per provider, account e versione. PolyGun non dispone ancora di mapping autentici abilitati. Nessun segnale invia ordini o preme pulsanti. Consultare [sintassi, limiti ed esempi](docs/ISSUE_20_COMPATIBILITY.md).

### Gestione guidata da Telegram

Nella chat privata del gestionale inviare `/menu` o `/start`. Aprire **Fonti Telegram → Crea nuova fonte** per verificare l'ID e creare una fonte sospesa. Da **Parser** si può costruire una regola da un esempio, provarla, salvarla e ripristinare una revisione. Da **Provider** si possono creare profili informativi passivi, verificarne identità e formato direttamente su Telegram e associarli alle fonti. I percorsi guidati non richiedono JSON.

Il gestionale resta disponibile con la ricezione ferma. **Stop emergenza** blocca immediatamente il motore. **Settings → Sicurezza → Sblocca** richiede conferma e lascia il sistema in pausa. Per riattivare la ricezione scegliere **Riprendi**. Il pannello non ha privilegi di amministrazione Linux.

[Manuale passo per passo](docs/TELEGRAM_PANEL.md) · [Matrice completa della issue #20](docs/ISSUE_20_MATRIX.md)
