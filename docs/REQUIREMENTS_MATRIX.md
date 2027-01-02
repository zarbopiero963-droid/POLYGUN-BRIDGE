# Matrice dei requisiti

Riferimento [main 0b72434](https://github.com/zarbopiero963-droid/POLYGUN-BRIDGE/blob/0b7243490bedfb03bc85d0fe2467faf40c9f5a8f/README.md). La colonna PR identifica la provenienza storica della copertura. La ricostruzione della #4 conserva i controlli di main e aggiunge tests/test_runtime_safety.py. I percorsi Python abbreviati sono relativi a src/polygun_bridge. I nomi dei test sono suffissi di test_ in tests/test_bridge.py. Le associazioni per area indicano regressioni correlate, senza attestare la singola voce. A = offline, B = Telegram, C = PolyGun, D = proprietario, E = H24. Nessuna fase autentica eseguita.

## 1. Panoramica del progetto

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R01.01 | 1 | POLYGUN-BRIDGE è un'applicazione Python indipendente e self-hosted progettata per integrare diverse fonti Telegram con il bot PolyGun. | runtime.py | runtime | #4 | parziale | da verificare | H24 | E
R01.02 | 1 | Il progetto nasce per consentire la ricezione, l'interpretazione e la gestione centralizzata dei messaggi Telegram, attraverso un servizio persistente installato su una VPS Linux e controllabile mediante un bot Telegram personale. | scripts/install.sh | scripts | #4 | parziale | da verificare | H24 | E
R01.03 | 1 | L'applicazione non richiede un sito web, un server MCP o un'interfaccia desktop. | runtime.py | runtime | #4 | parziale | da verificare | H24 | E
R01.04 | 1 | Ogni installazione utilizza esclusivamente le credenziali e l'account Telegram del proprietario. | scripts/install.sh | scripts | #4 | parziale | da verificare | H24 | E

## 2. Obiettivi principali

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R02.01 | 2 | Funzionamento continuativo H24. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.02 | 2 | Gestione centralizzata delle fonti Telegram. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.03 | 2 | Integrazione con PolyGun mediante Telethon. | polygun/live.py | menu | #4 | parziale | da verificare | integrazione | E
R02.04 | 2 | Interpretazione strutturata dei messaggi ricevuti. | queue/intake.py | intake | #4 | parziale | da verificare | integrazione | E
R02.05 | 2 | Consultazione dei mercati Polymarket. | polygun/live.py | consult | #4 | parziale | da verificare | integrazione | E
R02.06 | 2 | Monitoraggio delle risposte di PolyGun. | polygun/live.py | menu | #4 | parziale | da verificare | integrazione | E
R02.07 | 2 | Gestione dei pulsanti inline informativi. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.08 | 2 | Consultazione di saldo, portafoglio e ordini. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.09 | 2 | Bot Telegram gestionale personale. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.10 | 2 | Protezione contro messaggi duplicati. | queue/intake.py | intake | #4 | parziale | da verificare | integrazione | E
R02.11 | 2 | Gestione degli errori e delle disconnessioni. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.12 | 2 | Storico persistente. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.13 | 2 | Installazione semplificata su Linux. | scripts/install.sh | scripts | #4 | parziale | da verificare | integrazione | E
R02.14 | 2 | Protezione delle credenziali. | runtime.py | runtime | #4 | parziale | da verificare | integrazione | E
R02.15 | 2 | Arresto di emergenza. | core/service.py | restart | #4 | parziale | da verificare | integrazione | E
R02.16 | 2 | Aggiornamenti controllati. | scripts/update.sh | update | #4 | parziale | da verificare | integrazione | E

## 3. Principi del progetto

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R03.01 | 3 | POLYGUN-BRIDGE deve essere: | polygun/live.py | menu | #4 | parziale | da verificare | revisione | E
R03.02 | 3 | Indipendente: nessuna dipendenza da altri progetti personali. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E
R03.03 | 3 | Self-hosted: installato su una VPS controllata dal proprietario. | scripts/install.sh | scripts | #4 | parziale | da verificare | revisione | E
R03.04 | 3 | Privato: nessuna condivisione delle credenziali con terzi. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E
R03.05 | 3 | Configurabile: gestione delle impostazioni tramite Telegram. | runtime.py | runtime | #4 | parziale | da verificare | revisione | E
R03.06 | 3 | Modulare: componenti separati e aggiornabili. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E
R03.07 | 3 | Affidabile: recupero controllato dagli errori. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E
R03.08 | 3 | Tracciabile: registrazione delle attività. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E
R03.09 | 3 | Sicuro: accessi limitati e protezione della sessione Telegram. | runtime.py | runtime | #4 | parziale | da verificare | revisione | E
R03.10 | 3 | Leggero: consumo contenuto di risorse. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E
R03.11 | 3 | Estensibile: predisposto per future funzionalità autorizzate. | core/service.py | runtime | #4 | parziale | da verificare | revisione | E

## 4. Architettura generale

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R04.01 | 4 | Fonti Telegram: | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.02 | 4 | Gruppi. | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.03 | 4 | Canali. | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.04 | 4 | Bot. | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.05 | 4 | Chat private. | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.06 | 4 | Messaggi salvati. | queue/intake.py | intake | #4 | parziale | da verificare | flusso reale | E
R04.07 | 4 | Ricevitore Telethon | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.08 | 4 | Validazione e interpretazione dei messaggi | queue/intake.py | intake | #4 | parziale | da verificare | flusso reale | E
R04.09 | 4 | Gestione delle richieste e delle code | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.10 | 4 | Interfaccia PolyGun | polygun/live.py | menu | #4 | parziale | da verificare | flusso reale | E
R04.11 | 4 | Monitoraggio delle risposte | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.12 | 4 | Database SQLite e notifiche | database/store.py | migration | #4 | parziale | da verificare | flusso reale | E
R04.13 | 4 | Bot Telegram gestionale personale | runtime.py | runtime | #4 | parziale | da verificare | flusso reale | E
R04.14 | 4 | Il sistema deve mantenere separati il ricevitore Telegram, il motore di interpretazione, l'interfaccia PolyGun, il database e il pannello gestionale. | database/store.py | migration | #4 | parziale | da verificare | flusso reale | E

## 5. Fonti Telegram supportate

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R05.01 | 5 | Gruppi pubblici →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.02 | 5 | Gruppi privati →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.03 | 5 | Canali pubblici →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.04 | 5 | Canali privati →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.05 | 5 | Bot Telegram →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.06 | 5 | Chat private →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.07 | 5 | Messaggi salvati →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.08 | 5 | Fonti multiple contemporanee →  Sì | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.09 | 5 | L'accesso è subordinato ai permessi effettivi dell'account Telegram autenticato. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.10 | 5 | Gestione delle fonti | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.11 | 5 | Ogni fonte deve poter essere: | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.12 | 5 | Aggiunta. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.13 | 5 | Rimossa. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.14 | 5 | Modificata. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.15 | 5 | Attivata. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.16 | 5 | Disattivata. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.17 | 5 | Rinominata. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.18 | 5 | Associata a un formato di messaggio. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.19 | 5 | Sottoposta a controlli di validazione. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.20 | 5 | Le fonti devono essere identificabili mediante ID Telegram o altri identificatori supportati. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B
R05.21 | 5 | Nessuna fonte non autorizzata deve essere elaborata. | sources/registry.py | intake | #4 | parziale | da verificare | permessi Telegram | B

## 6. Motore di interpretazione dei messaggi

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R06.01 | 6 | Il motore deve supportare differenti formati di messaggi Telegram. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.02 | 6 | Informazioni riconoscibili | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.03 | 6 | URL Polymarket. | parsers/messages.py | invalid, json, url, stale | #4 | implementato | A sintetica | formati reali | B
R06.04 | 6 | Nome dell'evento. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.05 | 6 | Sport. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.06 | 6 | Competizione. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.07 | 6 | Squadre. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.08 | 6 | Data dell'evento. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.09 | 6 | Tipologia di mercato. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.10 | 6 | Esito. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.11 | 6 | Prezzo. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.12 | 6 | Quota. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.13 | 6 | Importo indicato. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.14 | 6 | Identificativo del messaggio. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.15 | 6 | Fonte del messaggio. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.16 | 6 | Timestamp. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.17 | 6 | Informazioni aggiuntive. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.18 | 6 | Formati supportati | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.19 | 6 | Testo semplice. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.20 | 6 | Messaggi strutturati. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.21 | 6 | Messaggi inoltrati. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.22 | 6 | Messaggi contenenti URL. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.23 | 6 | Messaggi multilinea. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.24 | 6 | Formati personalizzati. | parsers/messages.py | invalid, json, url, stale | #4 | aperto | da verificare | formati reali | B
R06.25 | 6 | Dati JSON ricevuti come testo. | parsers/messages.py | invalid, json, url, stale | #4 | implementato | A sintetica | formati reali | B
R06.26 | 6 | Validazione | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.27 | 6 | Il sistema deve riconoscere: | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.28 | 6 | Messaggi incompleti. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.29 | 6 | Link non validi. | parsers/messages.py | invalid, json, url, stale | #4 | implementato | A sintetica | formati reali | B
R06.30 | 6 | Mercati ambigui. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.31 | 6 | Importi non validi. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.32 | 6 | Valori mancanti. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.33 | 6 | Messaggi obsoleti. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.34 | 6 | Messaggi duplicati. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.35 | 6 | Formati sconosciuti. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.36 | 6 | Fonti non autorizzate. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.37 | 6 | Le informazioni estratte devono essere conservate nello storico. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B
R06.38 | 6 | Nessuna interpretazione ambigua deve essere considerata automaticamente valida. | parsers/messages.py | invalid, json, url, stale | #4 | parziale | da verificare | formati reali | B

## 7. Integrazione PolyGun

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R07.01 | 7 | PolyGun è un bot Telegram indipendente che consente di interagire con i mercati Polymarket. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.02 | 7 | POLYGUN-BRIDGE utilizza Telethon per comunicare attraverso l'account Telegram autenticato del proprietario. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.03 | 7 | Funzionalità informative previste | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.04 | 7 | Apertura dei mercati tramite URL. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.05 | 7 | Lettura delle risposte. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.06 | 7 | Riconoscimento degli eventi. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.07 | 7 | Consultazione dei mercati disponibili. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.08 | 7 | Lettura delle quote. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.09 | 7 | Lettura dei prezzi YES e NO. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.10 | 7 | Lettura della liquidità. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.11 | 7 | Lettura dei volumi. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.12 | 7 | Lettura delle informazioni temporali. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.13 | 7 | Consultazione del saldo. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.14 | 7 | Consultazione del portafoglio. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.15 | 7 | Consultazione degli ordini. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.16 | 7 | Consultazione dello storico disponibile. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.17 | 7 | Le funzionalità effettive dipendono dai menu e dalle risposte disponibili in PolyGun. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.18 | 7 | Limitazioni conosciute | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.19 | 7 | PolyGun non dispone attualmente di un'API ufficiale per sviluppatori, secondo quanto comunicato dal supporto. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.20 | 7 | Non è disponibile un comando unico documentato per specificare mercato, esito e importo. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.21 | 7 | La modalità Expert elimina le conferme aggiuntive, ma non elimina la navigazione dei menu. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.22 | 7 | Non risulta disponibile una modalità PAPER nativa. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C
R07.23 | 7 | Le operazioni con fondi reali rimangono sotto il controllo dell'utente. | polygun/live.py | consult, menu | #4 | parziale | da verificare | menu reali | C

## 8. Mercati supportati

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R08.01 | 8 | L'architettura deve essere indipendente dalla tipologia di mercato. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.02 | 8 | Mercati sportivi | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.03 | 8 | Moneyline. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.04 | 8 | Vincente. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.05 | 8 | Pareggio. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.06 | 8 | Handicap. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.07 | 8 | Spread. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.08 | 8 | Over/Under. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.09 | 8 | Totali. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.10 | 8 | Mercati alternativi. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.11 | 8 | Altri mercati disponibili tramite PolyGun. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.12 | 8 | Prediction markets | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.13 | 8 | YES. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.14 | 8 | NO. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.15 | 8 | Eventi binari. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.16 | 8 | Eventi con esiti multipli. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.17 | 8 | Altre tipologie supportate da Polymarket. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C
R08.18 | 8 | L'effettiva compatibilità di ciascuna tipologia deve essere verificata individualmente. | polygun/live.py | — | #4 | aperto | da verificare | compatibilità individuale | C

## 9. Parametri economici conosciuti

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R09.01 | 9 | Informazioni comunicate dal supporto PolyGun: | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.02 | 9 | Importo minimo →  $1,10 | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.03 | 9 | Minimo Market Order →  $1,10 | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.04 | 9 | Minimo Limit Order →  $1,10 | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.05 | 9 | Commissione standard acquisto →  1% | polygun/fees.py | fees | #4 | implementato | A sintetica | costi aggiuntivi | D
R09.06 | 9 | Commissione standard vendita →  1% | polygun/fees.py | fees | #4 | implementato | A sintetica | costi aggiuntivi | D
R09.07 | 9 | Commissione ridotta acquisto →  0,5% (confermata dal supporto) | polygun/fees.py | fees | #4 | implementato | A sintetica | costi aggiuntivi | D
R09.08 | 9 | Condizione commissione ridotta →  Sempre applicata quando il prezzo della share è superiore a $0,90 | polygun/fees.py | fees | #4 | implementato | A sintetica | costi aggiuntivi | D
R09.09 | 9 | Commissioni →  Aggiunte all'importo dell'ordine | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.10 | 9 | Valuta →  USD | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.11 | 9 | Esempio teorico | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.12 | 9 | Importo: $1,10. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.13 | 9 | Commissione standard: $0,011. | polygun/fees.py | fees | #4 | implementato | A sintetica | costi aggiuntivi | D
R09.14 | 9 | Costo complessivo teorico: $1,111, esclusi eventuali costi aggiuntivi Polymarket. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.15 | 9 | Secondo il supporto PolyGun, le commissioni non vengono arrotondate. Esistono anche commissioni Polymarket, visualizzate on-chain insieme alle commissioni del servizio sotto la denominazione «PolyGun Fees». Il costo totale effettivo resta da verificare mediante riscontro delle transazioni personali. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.16 | 9 | Informazioni da confermare | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.17 | 9 | Importo e condizioni delle commissioni aggiuntive Polymarket. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.18 | 9 | Eventuali costi di rete. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.19 | 9 | Dettagli delle impostazioni di slippage disponibili per il copy trading. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.20 | 9 | ### Prezzo e slippage | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.21 | 9 | Il prezzo mostrato nel mercato non garantisce il prezzo medio di esecuzione. Il supporto conferma che gli ordini a mercato dipendono dalla profondità del book: se il livello a $0,50 contiene solo 100 shares, un acquisto di 200 shares può avere un prezzo medio superiore. Il 31 dicembre 2026 il supporto PolyGun ha confermato che la tolleranza massima di slippage configurabile è disponibile esclusivamente per il copy trading, non per i normali ordini a mercato. Nella stessa conversazione ha confermato che la commissione di acquisto dello 0,5% si applica sempre quando il prezzo della share supera $0,90. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D
R09.22 | 9 | I valori economici non devono essere considerati immutabili. | polygun/fees.py | fees | #4 | parziale | da verificare | costi aggiuntivi | D

## 10. Bot Telegram gestionale

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R10.01 | 10 | Il proprietario deve poter controllare l'applicazione direttamente da Telegram. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.02 | 10 | Menu principale | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.03 | 10 | 🟢 Avvia servizio | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.04 | 10 | 🔴 Arresta servizio | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.05 | 10 | 📡 Fonti Telegram | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.06 | 10 | ⚙️ Impostazioni | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.07 | 10 | ⚽ Mercati | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.08 | 10 | 💰 Saldo | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.09 | 10 | 📂 Portafoglio | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.10 | 10 | 📋 Ordini | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.11 | 10 | 📊 Statistiche | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.12 | 10 | 📜 Storico | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.13 | 10 | 🔔 Notifiche | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.14 | 10 | 🛡 Sicurezza | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.15 | 10 | 🖥 Stato VPS | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.16 | 10 | 🔄 Riavvia servizio | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.17 | 10 | ℹ️ Informazioni | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.18 | 10 | Comandi previsti | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.19 | 10 | "/start" — Menu principale. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.20 | 10 | "/help" — Guida. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.21 | 10 | "/status" — Stato del servizio. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.22 | 10 | "/sources" — Gestione fonti. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.23 | 10 | "/settings" — Impostazioni. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.24 | 10 | "/markets" — Consultazione mercati. | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.25 | 10 | "/balance" — Consultazione saldo. | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.26 | 10 | "/portfolio" — Consultazione portafoglio. | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.27 | 10 | "/orders" — Consultazione ordini. | polygun/live.py | menu, consult | #4 | parziale | da verificare | Telegram | B/C
R10.28 | 10 | "/history" — Storico. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.29 | 10 | "/stats" — Statistiche. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.30 | 10 | "/logs" — Diagnostica. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.31 | 10 | "/pause" — Sospensione del servizio. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.32 | 10 | "/resume" — Ripresa del servizio. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.33 | 10 | "/stop" — Arresto del servizio. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.34 | 10 | "/system" — Risorse della VPS. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.35 | 10 | "/version" — Versione installata. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C
R10.36 | 10 | I comandi devono essere accessibili esclusivamente agli utenti autorizzati. | management_bot/commands.py | owner, dispatcher_private_messages, restart | #4 | parziale | da verificare | Telegram | B/C

## 11. Gestione delle notifiche

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R11.01 | 11 | Il sistema deve poter notificare: | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.02 | 11 | Avvio del servizio. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.03 | 11 | Arresto del servizio. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.04 | 11 | Riavvio. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.05 | 11 | Nuova fonte configurata. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.06 | 11 | Messaggio ricevuto. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.07 | 11 | Messaggio interpretato. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.08 | 11 | Messaggio rifiutato. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.09 | 11 | Messaggio duplicato. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.10 | 11 | Mercato non riconosciuto. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.11 | 11 | Risposta ricevuta da PolyGun. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.12 | 11 | Timeout. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.13 | 11 | Disconnessione Telegram. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.14 | 11 | Riconnessione Telegram. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.15 | 11 | Errori di autenticazione. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.16 | 11 | Errori del database. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.17 | 11 | Risorse VPS insufficienti. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.18 | 11 | Aggiornamento disponibile. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.19 | 11 | Arresto di emergenza. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B
R11.20 | 11 | Le notifiche devono essere configurabili individualmente. | notifications/prefs.py | owner, runtime | #4 | parziale | da verificare | consegna parziale | B

## 12. Protezione contro i duplicati

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R12.01 | 12 | Il sistema deve impedire l'elaborazione ripetuta dello stesso messaggio. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.02 | 12 | I controlli devono considerare: | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.03 | 12 | ID della fonte. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.04 | 12 | ID del messaggio. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.05 | 12 | Timestamp. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.06 | 12 | Hash del contenuto. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.07 | 12 | Stato di elaborazione. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.08 | 12 | Messaggi inoltrati ripetutamente. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.09 | 12 | Riconnessioni Telegram. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.10 | 12 | Riavvii del servizio. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.11 | 12 | Lo stato deve essere persistente nel database. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E
R12.12 | 12 | In presenza di uno stato incerto, il sistema deve sospendere la richiesta interessata e notificare l'utente. | queue/intake.py | intake | #4 | parziale | da verificare | inoltri tra fonti | B/E

## 13. Gestione degli errori

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R13.01 | 13 | Il programma deve gestire: | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.02 | 13 | Timeout. | runtime.py | consult, flood | #4 | implementato | A sintetica | guasti e rete | B/E
R13.03 | 13 | Errori di rete. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.04 | 13 | Disconnessioni. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.05 | 13 | FloodWait Telegram. | runtime.py | consult, flood | #4 | implementato | A sintetica | guasti e rete | B/E
R13.06 | 13 | Sessioni scadute. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.07 | 13 | Autenticazione non valida. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.08 | 13 | Risposte incomplete. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.09 | 13 | Pulsanti non disponibili. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.10 | 13 | Modifiche ai menu PolyGun. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.11 | 13 | Messaggi inattesi. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.12 | 13 | Database non disponibile. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.13 | 13 | Disco insufficiente. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.14 | 13 | Memoria insufficiente. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.15 | 13 | Arresti improvvisi. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.16 | 13 | I tentativi di riconnessione devono rispettare i limiti Telegram. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E
R13.17 | 13 | Non devono essere effettuati tentativi illimitati o aggressivi. | runtime.py | consult, flood | #4 | parziale | da verificare | guasti e rete | B/E

## 14. Database persistente

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R14.01 | 14 | Il database iniziale sarà SQLite. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.02 | 14 | Informazioni conservate | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.03 | 14 | Configurazione generale. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.04 | 14 | Fonti autorizzate. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.05 | 14 | Messaggi ricevuti. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.06 | 14 | Informazioni estratte. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.07 | 14 | Risposte PolyGun. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.08 | 14 | Mercati consultati. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.09 | 14 | Stati delle richieste. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.10 | 14 | Eventi diagnostici. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.11 | 14 | Errori. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.12 | 14 | Notifiche. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.13 | 14 | Identificativi dei duplicati. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.14 | 14 | Versione del programma. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.15 | 14 | Storico delle modifiche alle impostazioni. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.16 | 14 | Requisiti | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.17 | 14 | Persistenza dopo il riavvio. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.18 | 14 | Transazioni coerenti. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.19 | 14 | Backup. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.20 | 14 | Ripristino. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.21 | 14 | Migrazioni dello schema. | database/store.py | migration, archive | #4 | implementato | A sintetica | retention e volume | E
R14.22 | 14 | Controlli di integrità. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.23 | 14 | Protezione dei dati sensibili. | database/store.py | migration, archive | #4 | parziale | da verificare | retention e volume | E
R14.24 | 14 | Politiche configurabili di conservazione. | database/store.py | migration, archive | #4 | aperto | da verificare | retention e volume | E

## 15. Sicurezza e autenticazione

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R15.01 | 15 | La sicurezza rappresenta un requisito fondamentale. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.02 | 15 | Credenziali richieste | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.03 | 15 | Telegram API ID. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.04 | 15 | Telegram API Hash. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.05 | 15 | Sessione Telethon. | telegram/wiring.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.06 | 15 | Token del bot gestionale. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.07 | 15 | ID Telegram del proprietario. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.08 | 15 | Protezioni obbligatorie | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.09 | 15 | Nessuna credenziale nel repository. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.10 | 15 | Nessuna credenziale nei log. | core/logging_setup.py | log | #4 | parziale | da verificare | audit e 2FA | B
R15.11 | 15 | File di configurazione protetti. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.12 | 15 | Permessi Linux restrittivi. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.13 | 15 | Accesso limitato al proprietario. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.14 | 15 | Sessione Telegram isolata. | telegram/wiring.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.15 | 15 | Autenticazione Telegram eseguita personalmente. | login.py | — | #4 | parziale | da verificare | audit e 2FA | B
R15.16 | 15 | Supporto alla verifica in due passaggi. | login.py | — | #4 | parziale | da verificare | audit e 2FA | B
R15.17 | 15 | Protezione del token del bot. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.18 | 15 | Esclusione dei segreti dai backup non cifrati. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.19 | 15 | Revoca e sostituzione delle credenziali. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.20 | 15 | Arresto controllato. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B
R15.21 | 15 | Il file di sessione Telethon deve essere considerato una credenziale sensibile equivalente a un accesso autenticato all'account Telegram. | security/access.py | log, owner | #4 | parziale | da verificare | audit e 2FA | B

## 16. Arresto di emergenza

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R16.01 | 16 | Il sistema deve prevedere un arresto globale accessibile dal bot gestionale. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.02 | 16 | L'arresto deve: | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.03 | 16 | Sospendere la ricezione operativa. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.04 | 16 | Interrompere l'elaborazione delle nuove richieste. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.05 | 16 | Conservare lo storico. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.06 | 16 | Registrare il motivo dell'arresto. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.07 | 16 | Segnalare eventuali richieste ancora pendenti. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E
R16.08 | 16 | Impedire riattivazioni non autorizzate. | core/service.py | restart | #4 | implementato | A sintetica | richieste in volo | B/E
R16.09 | 16 | L'arresto locale del servizio non implica automaticamente la cancellazione di eventuali ordini già presenti su PolyGun. | core/service.py | restart | #4 | parziale | da verificare | richieste in volo | B/E

## 17. Monitoraggio della VPS

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R17.01 | 17 | Il bot gestionale deve mostrare: | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.02 | 17 | Utilizzo CPU. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.03 | 17 | RAM totale. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.04 | 17 | RAM disponibile. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.05 | 17 | Spazio disco. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.06 | 17 | Uptime. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.07 | 17 | Stato del processo Python. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.08 | 17 | Stato della connessione Telegram. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.09 | 17 | Stato del database. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.10 | 17 | Ultimo messaggio ricevuto. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.11 | 17 | Ultima risposta PolyGun. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.12 | 17 | Numero di errori. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.13 | 17 | Versione installata. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E
R17.14 | 17 | Le soglie di allarme devono essere configurabili. | monitoring/host.py | system, thresholds | #4 | parziale | da verificare | allarmi H24 | E

## 18. Requisiti hardware indicativi

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R18.01 | 18 | CPU →  1 vCPU →  2 vCPU | README.md | — | #4 | documentato | lettura | carico | E
R18.02 | 18 | RAM →  1 GB →  2 GB | README.md | — | #4 | documentato | lettura | carico | E
R18.03 | 18 | Disco →  5 GB →  10–20 GB | README.md | — | #4 | documentato | lettura | carico | E
R18.04 | 18 | Sistema →  Linux →  Debian 12 / Ubuntu 24.04 | README.md | — | #4 | documentato | lettura | carico | E
R18.05 | 18 | Connessione →  Internet stabile →  Internet stabile H24 | README.md | — | #4 | documentato | lettura | carico | E
R18.06 | 18 | I requisiti definitivi saranno stabiliti dopo i test di carico. | README.md | — | #4 | documentato | lettura | carico | E

## 19. Stack tecnologico

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R19.01 | 19 | Linguaggio →  Python | pyproject.toml | runtime | #4 | parziale | da verificare | riproducibilità | E
R19.02 | 19 | Client Telegram →  Telethon | runtime.py | runtime | #4 | parziale | da verificare | riproducibilità | E
R19.03 | 19 | Bot gestionale →  Aiogram | management_bot/aiogram_bind.py | owner | #4 | parziale | da verificare | riproducibilità | E
R19.04 | 19 | Database →  SQLite | database/store.py | migration | #4 | parziale | da verificare | riproducibilità | E
R19.05 | 19 | Configurazione →  Variabili ambiente e file protetti | pyproject.toml | runtime | #4 | parziale | da verificare | riproducibilità | E
R19.06 | 19 | Logging →  Python Logging | core/logging_setup.py | log | #4 | parziale | da verificare | riproducibilità | E
R19.07 | 19 | Test →  Pytest | pyproject.toml | runtime | #4 | parziale | da verificare | riproducibilità | E
R19.08 | 19 | Servizio Linux →  systemd, se disponibile | deploy/polygun-bridge.service | — | #4 | parziale | da verificare | riproducibilità | E
R19.09 | 19 | Versionamento →  Git | pyproject.toml | runtime | #4 | parziale | da verificare | riproducibilità | E
R19.10 | 19 | Repository →  GitHub | pyproject.toml | runtime | #4 | parziale | da verificare | riproducibilità | E
R19.11 | 19 | CI →  GitHub Actions | .github/workflows/ci.yml | suite | #4 | parziale | da verificare | riproducibilità | E
R19.12 | 19 | Hosting →  VPS Linux | pyproject.toml | runtime | #4 | parziale | da verificare | riproducibilità | E

## 20. Struttura prevista del repository

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R20.01 | 20 | "README.md" — Documentazione principale. | README.md | — | #4 | documentato | lettura | struttura adattata | D
R20.02 | 20 | "LICENSE" — Condizioni di licenza. | LICENSE | — | #4 | documentato | lettura | struttura adattata | D
R20.03 | 20 | "CHANGELOG.md" — Storico delle versioni. | CHANGELOG.md | — | #4 | documentato | lettura | struttura adattata | D
R20.04 | 20 | "SECURITY.md" — Politiche di sicurezza. | SECURITY.md | — | #1 | documentato | lettura | struttura adattata | D
R20.05 | 20 | "requirements.txt" — Dipendenze Python. | requirements.txt | — | #4 | documentato | lettura | struttura adattata | D
R20.06 | 20 | "pyproject.toml" — Configurazione progetto. | pyproject.toml | — | #4 | documentato | lettura | struttura adattata | D
R20.07 | 20 | ".env.example" — Configurazione di esempio senza segreti. | .env.example | — | #4 | documentato | lettura | struttura adattata | D
R20.08 | 20 | ".gitignore" — Esclusioni Git. | .gitignore | — | #1 | documentato | lettura | struttura adattata | D
R20.09 | 20 | "src/" — Codice sorgente. | src/polygun_bridge/ | — | #4 | documentato | lettura | struttura adattata | D
R20.10 | 20 | "src/core/" — Componenti principali. | src/polygun_bridge/core/ | — | #4 | documentato | lettura | struttura adattata | D
R20.11 | 20 | "src/telegram/" — Connessione Telegram. | src/polygun_bridge/telegram/ | — | #4 | documentato | lettura | struttura adattata | D
R20.12 | 20 | "src/sources/" — Gestione delle fonti. | src/polygun_bridge/sources/ | — | #4 | documentato | lettura | struttura adattata | D
R20.13 | 20 | "src/parsers/" — Interpretazione dei messaggi. | src/polygun_bridge/parsers/ | — | #4 | documentato | lettura | struttura adattata | D
R20.14 | 20 | "src/polygun/" — Interfaccia informativa PolyGun. | src/polygun_bridge/polygun/ | — | #4 | documentato | lettura | struttura adattata | D
R20.15 | 20 | "src/management_bot/" — Bot gestionale. | src/polygun_bridge/management_bot/ | — | #4 | documentato | lettura | struttura adattata | D
R20.16 | 20 | "src/database/" — Database e migrazioni. | src/polygun_bridge/database/ | — | #4 | documentato | lettura | struttura adattata | D
R20.17 | 20 | "src/security/" — Protezioni. | src/polygun_bridge/security/ | — | #4 | documentato | lettura | struttura adattata | D
R20.18 | 20 | "src/notifications/" — Notifiche. | src/polygun_bridge/notifications/ | — | #4 | documentato | lettura | struttura adattata | D
R20.19 | 20 | "src/monitoring/" — Diagnostica. | src/polygun_bridge/monitoring/ | — | #4 | documentato | lettura | struttura adattata | D
R20.20 | 20 | "tests/" — Test automatici. | tests/ | — | #4 | documentato | lettura | struttura adattata | D
R20.21 | 20 | "scripts/" — Installazione e manutenzione. | scripts/ | — | #4 | documentato | lettura | struttura adattata | D
R20.22 | 20 | "deploy/" — Configurazioni di distribuzione. | deploy/ | — | #4 | documentato | lettura | struttura adattata | D
R20.23 | 20 | "docs/" — Documentazione tecnica. | docs/ | — | #4 | documentato | lettura | struttura adattata | D
R20.24 | 20 | ".github/workflows/" — Continuous Integration. | .github/workflows/ | — | #4 | documentato | lettura | struttura adattata | D

## 21. Installazione prevista

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R21.01 | 21 | La procedura di installazione dovrà comprendere: | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.02 | 21 | Verifica del sistema operativo. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.03 | 21 | Verifica delle risorse disponibili. | scripts/install.sh | scripts | #4 | aperto | da verificare | systemd reale | B/E
R21.04 | 21 | Creazione dell'ambiente Python isolato. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.05 | 21 | Installazione delle dipendenze. | scripts/install.sh | scripts | #4 | parziale | container | systemd reale | B/E
R21.06 | 21 | Configurazione protetta delle credenziali. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.07 | 21 | Autenticazione personale Telegram. | login.py | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.08 | 21 | Configurazione del bot gestionale. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.09 | 21 | Inizializzazione del database. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.10 | 21 | Verifica della connessione. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.11 | 21 | Collaudo della messaggistica. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.12 | 21 | Configurazione del servizio H24. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.13 | 21 | Verifica del riavvio. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E
R21.14 | 21 | Generazione del rapporto di installazione. | scripts/install.sh | scripts | #4 | aperto | da verificare | systemd reale | B/E
R21.15 | 21 | L'installer non deve modificare servizi estranei al progetto. | scripts/install.sh | scripts | #4 | parziale | da verificare | systemd reale | B/E

## 22. Backup e ripristino

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R22.01 | 22 | Il sistema deve supportare: | security/archive.py | archive, config | #4 | parziale | da verificare | timer e rotazione | E
R22.02 | 22 | Backup manuali. | security/archive.py | archive, config | #4 | implementato | A sintetica | timer e rotazione | E
R22.03 | 22 | Backup programmabili. | scripts/backup.sh | archive, config | #4 | parziale | da verificare | timer e rotazione | E
R22.04 | 22 | Backup della configurazione. | security/archive.py | archive, config | #4 | implementato | A sintetica | timer e rotazione | E
R22.05 | 22 | Backup del database. | security/archive.py | archive, config | #4 | implementato | A sintetica | timer e rotazione | E
R22.06 | 22 | Verifica dell'integrità. | security/archive.py | archive, config | #4 | parziale | da verificare | timer e rotazione | E
R22.07 | 22 | Ripristino controllato. | security/archive.py | archive, config | #4 | implementato | A sintetica | timer e rotazione | E
R22.08 | 22 | Conservazione configurabile. | scripts/backup.sh | archive, config | #4 | parziale | da verificare | timer e rotazione | E
R22.09 | 22 | Protezione dei dati sensibili. | security/archive.py | archive, config | #4 | parziale | da verificare | timer e rotazione | E
R22.10 | 22 | Il ripristino non deve riattivare automaticamente richieste precedentemente sospese o incerte. | security/archive.py | archive, config | #4 | parziale | da verificare | timer e rotazione | E

## 23. Aggiornamenti

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R23.01 | 23 | Gli aggiornamenti devono prevedere: | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.02 | 23 | Verifica della versione. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.03 | 23 | Backup preventivo. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.04 | 23 | Controllo delle dipendenze. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.05 | 23 | Verifica dell'integrità. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.06 | 23 | Migrazione del database. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.07 | 23 | Arresto controllato. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.08 | 23 | Installazione. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.09 | 23 | Riavvio. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.10 | 23 | Test di funzionamento. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.11 | 23 | Rollback in caso di errore. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E
R23.12 | 23 | Nessun aggiornamento deve compromettere la sessione Telegram o lo storico. | core/updates.py | update | #4 | parziale | da verificare | guasti dopo avvio | E

## 24. Strategia di collaudo

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R24.01 | 24 | Fase A — Test offline | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.02 | 24 | Interpretazione dei messaggi. | queue/intake.py | intake | #4 | parziale | da verificare | fasi B–E | B–E
R24.03 | 24 | Validazione dei dati. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.04 | 24 | Risposte simulate. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.05 | 24 | Pulsanti informativi simulati. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.06 | 24 | Gestione duplicati. | queue/intake.py | intake | #4 | parziale | da verificare | fasi B–E | B–E
R24.07 | 24 | Timeout. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.08 | 24 | Errori. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.09 | 24 | Persistenza. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.10 | 24 | Riavvio. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.11 | 24 | Backup e ripristino. | security/archive.py | archive | #4 | parziale | da verificare | fasi B–E | B–E
R24.12 | 24 | Fase B — Telegram autentico | runtime.py | runtime | #4 | aperto | da verificare | fasi B–E | B–E
R24.13 | 24 | Autenticazione. | tests/test_bridge.py | runtime | #4 | aperto | da verificare | fasi B–E | B–E
R24.14 | 24 | Ricezione da gruppi. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.15 | 24 | Ricezione da canali. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.16 | 24 | Ricezione da bot. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.17 | 24 | Ricezione da chat private. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.18 | 24 | Sincronizzazione con il telefono. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.19 | 24 | Gestione del bot personale. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.20 | 24 | Fase C — PolyGun autentico | polygun/live.py | menu | #4 | aperto | da verificare | fasi B–E | B–E
R24.21 | 24 | Riconoscimento dei link. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.22 | 24 | Consultazione degli eventi. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.23 | 24 | Lettura dei mercati. | polygun/live.py | consult | #4 | parziale | da verificare | fasi B–E | B–E
R24.24 | 24 | Lettura dei prezzi. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.25 | 24 | Lettura della liquidità. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.26 | 24 | Consultazione del saldo. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.27 | 24 | Consultazione del portafoglio. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.28 | 24 | Consultazione degli ordini. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.29 | 24 | Riconoscimento delle risposte inattese. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.30 | 24 | Fase D — Verifica operativa personale | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.31 | 24 | Le eventuali operazioni con fondi reali saranno effettuate e confermate personalmente dall'utente. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.32 | 24 | Non è prevista la realizzazione di un motore PAPER completo, poiché PolyGun non offre attualmente una modalità PAPER nativa conosciuta. | polygun/live.py | menu | #4 | parziale | da verificare | fasi B–E | B–E
R24.33 | 24 | Fase E — Stabilità H24 | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.34 | 24 | Monitoraggio delle risorse. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.35 | 24 | Verifica delle disconnessioni. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.36 | 24 | Verifica delle riconnessioni. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.37 | 24 | Controllo dei duplicati. | queue/intake.py | intake | #4 | parziale | da verificare | fasi B–E | B–E
R24.38 | 24 | Persistenza del database. | database/store.py | migration | #4 | parziale | da verificare | fasi B–E | B–E
R24.39 | 24 | Riavvio controllato. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E
R24.40 | 24 | Rapporto finale. | tests/test_bridge.py | runtime | #4 | parziale | da verificare | fasi B–E | B–E

## 25. Roadmap di sviluppo

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R25.01 | 25 | V0.1 — Fondamenta | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.02 | 25 | Repository privato. | docs/ROADMAP.md | runtime | #4 | aperto | pubblico | decisione titolare | D
R25.03 | 25 | Architettura Python. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.04 | 25 | Configurazione ambiente. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.05 | 25 | Database SQLite. | database/store.py | migration | #4 | parziale | da verificare | milestone aperte | B–E
R25.06 | 25 | Logging. | core/logging_setup.py | log | #4 | parziale | da verificare | milestone aperte | B–E
R25.07 | 25 | Sicurezza di base. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.08 | 25 | CI automatizzata. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.09 | 25 | V0.2 — Telegram | runtime.py | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.10 | 25 | Integrazione Telethon. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.11 | 25 | Autenticazione protetta. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.12 | 25 | Gestione delle fonti. | sources/registry.py | intake | #4 | parziale | da verificare | milestone aperte | B–E
R25.13 | 25 | Ricezione dei messaggi. | queue/intake.py | intake | #4 | parziale | da verificare | milestone aperte | B–E
R25.14 | 25 | Interpretazione dei messaggi. | queue/intake.py | intake | #4 | parziale | da verificare | milestone aperte | B–E
R25.15 | 25 | Protezione duplicati. | queue/intake.py | intake | #4 | parziale | da verificare | milestone aperte | B–E
R25.16 | 25 | V0.3 — PolyGun | polygun/live.py | menu | #4 | parziale | da verificare | milestone aperte | B–E
R25.17 | 25 | Consultazione dei mercati. | polygun/live.py | consult | #4 | parziale | da verificare | milestone aperte | B–E
R25.18 | 25 | Lettura delle risposte. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.19 | 25 | Riconoscimento dei menu informativi. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.20 | 25 | Consultazione saldo. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.21 | 25 | Consultazione portafoglio. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.22 | 25 | Consultazione ordini. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.23 | 25 | Gestione degli errori. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.24 | 25 | V0.4 — Bot gestionale | management_bot/commands.py | owner | #4 | parziale | da verificare | milestone aperte | B–E
R25.25 | 25 | Integrazione Aiogram. | management_bot/aiogram_bind.py | owner | #4 | parziale | da verificare | milestone aperte | B–E
R25.26 | 25 | Menu principale. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.27 | 25 | Gestione fonti. | sources/registry.py | intake | #4 | parziale | da verificare | milestone aperte | B–E
R25.28 | 25 | Impostazioni. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.29 | 25 | Notifiche. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.30 | 25 | Storico. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.31 | 25 | Diagnostica. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.32 | 25 | Arresto di emergenza. | core/service.py | restart | #4 | parziale | da verificare | milestone aperte | B–E
R25.33 | 25 | V0.5 — Installazione e manutenzione | scripts/install.sh | scripts | #4 | parziale | da verificare | milestone aperte | B–E
R25.34 | 25 | Installer Linux. | scripts/install.sh | scripts | #4 | parziale | da verificare | milestone aperte | B–E
R25.35 | 25 | Avvio automatico. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.36 | 25 | Backup. | security/archive.py | archive | #4 | parziale | da verificare | milestone aperte | B–E
R25.37 | 25 | Ripristino. | security/archive.py | archive | #4 | parziale | da verificare | milestone aperte | B–E
R25.38 | 25 | Aggiornamenti. | scripts/update.sh | update | #4 | parziale | da verificare | milestone aperte | B–E
R25.39 | 25 | Rollback. | core/updates.py | update | #4 | parziale | da verificare | milestone aperte | B–E
R25.40 | 25 | V1.0 — Prima versione stabile | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.41 | 25 | Test automatici completati. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.42 | 25 | Collaudo Telegram autentico. | runtime.py | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.43 | 25 | Collaudo informativo PolyGun. | polygun/live.py | menu | #4 | parziale | da verificare | milestone aperte | B–E
R25.44 | 25 | Verifica sicurezza. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.45 | 25 | Test H24. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.46 | 25 | Documentazione completa. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E
R25.47 | 25 | Certificazione delle funzionalità effettivamente verificate. | docs/ROADMAP.md | runtime | #4 | parziale | da verificare | milestone aperte | B–E

## 26. Autorizzazioni e conformità

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R26.01 | 26 | Il supporto PolyGun ha comunicato che le interazioni programmatiche tramite Telegram sono consentite, subordinatamente alle condizioni di Telegram. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.02 | 26 | La conferma ricevuta riguarda l'utilizzo di client come Telethon e le interazioni automatizzate con il bot. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.03 | 26 | La documentazione delle autorizzazioni deve essere conservata privatamente. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.04 | 26 | Restano da verificare: | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.05 | 26 | Condizioni applicabili di Telegram. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.06 | 26 | Condizioni applicabili di Polymarket. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.07 | 26 | Eventuali limitazioni territoriali. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.08 | 26 | Requisiti normativi. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.09 | 26 | Requisiti legali e condizioni degli altri servizi per una futura distribuzione commerciale. | README.md | — | — | documentato | lettura | verifica legale privata | D
R26.10 | 26 | Il supporto PolyGun ha dichiarato di non porre restrizioni al modello di distribuzione indipendente self-hosted descritto, inclusa la vendita di licenze. Tale risposta non equivale a una licenza formale, né a un'autorizzazione da parte di Telegram, Polymarket o autorità competenti. | README.md | — | — | documentato | lettura | verifica legale privata | D

## 27. Modello di distribuzione

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R27.01 | 27 | POLYGUN-BRIDGE nasce come software personale e privato. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.02 | 27 | Non è previsto inizialmente: | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.03 | 27 | Un servizio SaaS. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.04 | 27 | Un'infrastruttura multiutente. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.05 | 27 | Un sistema di abbonamenti. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.06 | 27 | La custodia di fondi di terzi. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.07 | 27 | La gestione delle credenziali di altri utenti. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.08 | 27 | Un sito web commerciale. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.09 | 27 | Un'eventuale distribuzione futura potrà avvenire mediante licenza software self-hosted. Il supporto PolyGun non ha indicato restrizioni per tale modello; restano da verificare gli altri requisiti contrattuali e legali applicabili. La priorità attuale resta lo sviluppo e il collaudo per uso personale. | README.md | — | — | documentato | lettura | limiti di licenza | D
R27.10 | 27 | Ogni eventuale installazione sarà indipendente e gestita dal rispettivo proprietario. | README.md | — | — | documentato | lettura | limiti di licenza | D

## 28. Documentazione ufficiale di riferimento

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R28.01 | 28 | PolyGun: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.02 | 28 | https://polygun.gitbook.io/polygun-docs | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.03 | 28 | Indice completo: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.04 | 28 | https://polygun.gitbook.io/polygun-docs/llms.txt | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.05 | 28 | Buying Positions: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.06 | 28 | https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/trading-on-the-bot/buying-positions | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.07 | 28 | Trading Mode: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.08 | 28 | https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/settings/trading-mode | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.09 | 28 | Telethon: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.10 | 28 | https://docs.telethon.dev/ | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.11 | 28 | Telegram API: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.12 | 28 | https://core.telegram.org/api | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.13 | 28 | Telegram Bot API: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.14 | 28 | https://core.telegram.org/bots/api | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.15 | 28 | Aiogram: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.16 | 28 | https://docs.aiogram.dev/ | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.17 | 28 | Polymarket: | README.md | — | — | documentato | lettura | revisioni esterne | D
R28.18 | 28 | https://polymarket.com/ | README.md | — | — | documentato | lettura | revisioni esterne | D

## 29. Licenza e proprietà intellettuale

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R29.01 | 29 | Copyright © 2026 POLYGUN-BRIDGE. | LICENSE | — | — | documentato | lettura | licenze terze | D
R29.02 | 29 | Tutti i diritti riservati. | LICENSE | — | — | documentato | lettura | licenze terze | D
R29.03 | 29 | Il codice sorgente è inizialmente destinato all'utilizzo privato del proprietario del progetto. | LICENSE | — | — | documentato | lettura | licenze terze | D
R29.04 | 29 | Nessuna autorizzazione alla redistribuzione, alla rivendita o alla pubblicazione del codice viene concessa implicitamente. | LICENSE | — | — | documentato | lettura | licenze terze | D
R29.05 | 29 | Le condizioni di una futura licenza commerciale saranno definite separatamente. | LICENSE | — | — | documentato | lettura | licenze terze | D
R29.06 | 29 | Le dipendenze di terze parti mantengono le rispettive licenze. | LICENSE | — | — | documentato | lettura | licenze terze | D

## 30. Disclaimer

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
R30.01 | 30 | POLYGUN-BRIDGE è un progetto indipendente. | README.md | — | — | documentato | lettura | responsabilità personale | D
R30.02 | 30 | Non è un prodotto ufficiale di PolyGun, Telegram o Polymarket e non implica affiliazione, partnership o approvazione commerciale da parte di tali servizi. | README.md | — | — | documentato | lettura | responsabilità personale | D
R30.03 | 30 | Il software non custodisce fondi e non fornisce consulenza finanziaria. | README.md | — | — | documentato | lettura | responsabilità personale | D
R30.04 | 30 | L'utilizzatore è responsabile delle proprie credenziali, delle proprie decisioni e del rispetto delle condizioni applicabili. | README.md | — | — | documentato | lettura | responsabilità personale | D
R30.05 | 30 | Le funzionalità descritte rappresentano obiettivi progettuali fino al completamento dei relativi test. | README.md | — | — | documentato | lettura | responsabilità personale | D

## Estensione universale · issue #7

Le righe U aggiornano le sezioni originali senza sostituire i requisiti precedenti. Test in tests/test_universal.py salvo indicazioni diverse.

ID | Mandato § | Requisito | File | Test | PR | Implementazione | Verifica | Limite | Residuo
---|---|---|---|---|---|---|---|---|---
U01 | 2,5 | Registro e contratti indipendenti | providers/base.py, providers/registry.py | isolation | #8 | implementato | sintetica | processo comune | E
U02 | 3 | Identità, versioni, evidenze, limitazioni e stato | providers/base.py | version_and_kind | #8 | implementato | sintetica | date autentiche assenti | C
U03 | 3 | Fonti autorizzate e alias JSON | parsers/messages.py | custom_source | #8 | parziale | sintetica | alias URL | B
U04 | 3 | Eventi, mercati ed esiti | models.py | schema, precision | #8 | modelli | sintetica | dati reali mancanti | C
U05 | 3 | Importi originali, precisione, commissioni e slippage | models.py, mapping.py | precision, floor | #8 | modelli | sintetica | costi effettivi | D
U06 | 3 | Saldi, posizioni, ordini, PnL e storico | models.py | account | #8 | modelli | sintetica | estrazione reale | C
U07 | 3 | Menu, errori e risposte mancanti | mapping.py, polygun/live.py | menu_changes, isolation | #8 | parziale | sintetica | modifiche reali | C
U08 | 4 | Cinque stati e quattro origini delle prove | providers/base.py | guards | #8 | implementato | parziale | nessuna prova autentica | C
U09 | 5 | PolyCopy inattivo | providers/polycopy.py | guards | #8 | disattivato | sintetica | supporto in attesa | C
U10 | 6 | Configurazione, account e audit | runtime.py, database/v3.py | owner_binding, restore | #8 | parziale | sintetica | un titolare per installazione | B
U11 | 7 | Menu dinamico e gestione provider | management_bot/aiogram_bind.py | guards, test_bridge.py | #8 | parziale | sintetica | manutenzione locale | B
U12 | 8 | UUID, separazione e deduplicazione | mapping.py, database/v3.py | scopes, dedup_queue | #8 | implementato | sintetica | DB locale | E
U13 | 8 | Migrazione, backup e ripristino in pausa | security/archive.py | restore, restore_v2 | #8 | implementato | sintetica | VM da provare | E
U14 | 9 | Timeout, arresto individuale e globale | providers/registry.py | isolation, stop_inflight, guards | #8 | parziale | sintetica | sessione comune | B/E
U15 | 10–14 | Guida di estensione e continuità | docs/PROVIDER_INTEGRATION_GUIDE.md | test_universal.py | #8 | documentato | sintetica | revisione indipendente | E
U16 | 3 | Dimensioni della selezione per #20 | models.py | issue20_dimensions, bad_line | #8 | modello | sintetica | mapping autentico assente | B/C
U17 | 7,9 | Visibilità e riconnessione Aiogram | management_bot/aiogram_bind.py | aiogram_reconnect_and_keyboard | #8 | collegato | sintetica | nessuna sessione autentica | B
U18 | 8,9 | Revoca e correlazione per provider | providers/registry.py | test_runtime_safety.py test_scoped_polygun_read | #8 | collegato | sintetica | callback reali assenti | C
U19 | 8 | Recupero manuale e storico dei tentativi | database/v4.py, providers/registry.py | test_provider_recovery.py | #22 | collegato | sintetica | singola istanza | B/E
U20 | 9 | Riattivazione, cancellazione e chiusura isolata | providers/registry.py, providers/polygun.py | test_provider_recovery.py | #22 | collegato | sintetica | cancellazione cooperativa | B/E

## Integrazione operativa · sostitutiva della #10

ID | README | Requisito | File | Test | PR | Implementazione | Verifica | Limite | Residuo
---|---|---|---|---|---|---|---|---|---
L01 | 4,7 | Ricezione e consultazione privata | runtime.py, providers/registry.py | test_runtime_to_private_dispatcher | sost. #10 | collegato | sintetica | rete simulata | B/C
L02 | 7,10 | Estrazione, modifiche e aggregati | polygun/response.py, polygun/navigation.py | test_edited_dashboard, test_visible_no_click | sost. #10 | parziale | sintetica | nessun callback autorizzato, dettagli singoli assenti | C
L03 | 13 | Attesa persistente e riavvio | polygun/wait.py | test_lookup_flood_restart | sost. #10 | collegato | sintetica | riconnessione manuale dopo attesa | B
L04 | 11 | Preferenze e invio | notifications/delivery.py | test_notifications, test_notification_retry_persistent | sost. #10 | collegato | sintetica | nessuna garanzia di consegna | B
L05 | 21 | Installazione e backup | scripts/install.sh, scripts/backup.sh | linux-offline.sh | sost. #10 | implementato | container offline | systemctl simulato | E
L06 | 23 | Riavvio e recupero | scripts/activate.py | test_activation | sost. #10 | collegato | simulazione | finestra prima del polling | E
L07 | 7 | Separare prezzi e selezione | models.py, polygun/response.py | test_price_not_selection | sost. #10 | parziale | sintetica | risoluzione autentica pendente | C
L08 | 7,10 | Validità temporale letture passive | polygun/freshness.py, providers/polygun.py | test_age_boundary, test_visible_invalid_times, test_recent_balance_dispatcher | #23 | collegato | sintetica | età del messaggio, aggiornamento alla fonte non garantito | C
L09 | 7,10 | Correlazione distinta da attribuzione economica | polygun/response.py, models.py, mapping.py, providers/registry.py | test_only_telegram_correlation, test_quote_has_no_target_and_cannot_be_saved | #23 | blocco attivo | sintetica | risoluzione autentica pendente | C

## Catalogo inline · issue #11

ID | README | Requisito | File | Test | PR | Implementazione | Verifica | Limite | Residuo
---|---|---|---|---|---|---|---|---|---
I01 | 4,7 | Osservazione tastiere e revisioni | providers/screens.py, runtime.py | test_dashboard_and_changes, test_catalog_scopes | sost. #12 | collegata | sintetica | solo schermate ricevute | B/C
I02 | 7,15 | Blocco permanente e default chiuso | security/inline.py | test_forbidden, test_unapproved | sost. #12 | implementato | sintetica | riconoscimento linguistico parziale | revisione
I03 | 7,14 | Storico, coordinate, associazioni | database/v5.py, providers/screens.py | test_multiple_and_secrets, test_edited_dashboard | sost. #12 | implementato | sintetica | correlazione necessaria | C
I04 | 7,10 | Paginazione privata e viste dinamiche | management_bot/aiogram_bind.py | test_local_pagination, test_extra_read_view | sost. #12 | collegata | dispatcher locale | navigazione provider bloccata senza vincoli | B
I05 | 13 | Riattivazione e attesa per peer | providers/registry.py | test_reconnect, test_flood_reopen | sost. #12 | collegata | sintetica | trasporto comune | B/E
I06 | 21,22 | Aggiornamento schema e ripristino | database/store.py, security/archive.py | test_upgrade_v4, test_catalog_restore | sost. #12 | implementato | SQLite locale | systemd reale | E
I07 | 7,15 | Impronte HMAC separate dalle autorizzazioni | security/observations.py, security/inline.py, providers/screens.py | test_scoped_tags_not_authority, test_private_values_leave_no_content_tag | #24 | collegata | sintetica | filtro euristico | C
I08 | 14,21 | Persistenza chiave e ritiro impronte precedenti | database/v5.py, security/archive.py | test_tag_survives_restart, test_snapshot_separate_key, test_retire_old_catalog | #24 | collegata | SQLite locale | chiave custodita separatamente | E

## Cronologia e recupero · sostitutiva della #17

ID | Sezione | Requisito | Sorgente | Test | PR | Implementazione | Collegamento | Verifica locale | Collaudo autentico residuo
---|---|---|---|---|---|---|---|---|---
M01 | 7 | Catalogo dinamico | providers/screens.py | test_observe | #24 | osservazione passiva | eventi Telethon | sintetica | tastiere reali
M02 | 7 | Menu e sottomenu | providers/history.py | test_revision_browser | sost. #17 | relazioni osservate | gestionale | SQLite | gerarchie reali
M03 | 7 | Modifiche | providers/history.py | test_revision_browser | sost. #17 | confronto coordinate | eventi e gestionale | sintetica | edit reali
M04 | 7 | URL e callback | security/inline.py | test_multiple_and_secrets | #24 | tipo e impronta ove consentita | catalogo | sintetica | varianti reali
M05 | 7 | Persistenza | database/v5.py | test_observe | #24 | SQLite | runtime | locale | riavvio H24
M06 | 7 | Revisioni | providers/screens.py | test_revision_browser | sost. #17 | mapping e revisioni | gestionale | SQLite | aggiornamenti reali
M07 | 7 | Sconosciuti | providers/history.py | test_revision_browser | sost. #17 | oscurati nel bot | gestionale | sintetica | controlli inattesi
M08 | 15 | Esclusioni | security/inline.py, polygun/live.py | test_forbidden, test_unsafe_context | #24, sost. #17 | blocco predefinito e guardia URL | lettore | sintetica | sola revisione passiva, nessuna prova di prelievo o esportazione
M09 | 7 | Navigazione | management_bot/aiogram_bind.py | test_local_history_callback | sost. #17 | locale, callback remoti non approvati | dispatcher | Aiogram offline | evidenze provider mancanti
M10 | 10 | Capacità e menu | management_bot/commands.py | test_revision_browser | sost. #17 | evidenze e comandi abilitati | gestionale | sintetica | chat privata reale
M11 | 13 | Riattivazione | providers/registry.py | test_on_during_flood, test_reconnect | sost. #17 | connessione e attesa | gestionale | sintetica | sessione reale
M12 | 13 | Guasti transitori | providers/registry.py | test_retry_cycle, test_restart_backoff_no_replay | sost. #17 | tentativi distanziati | monitor | sintetica | interruzioni H24
M13 | 11,14 | Notifiche differite | notifications/delivery.py | test_notification_retry, test_uncertain_notification | sost. #17 | rinvio dopo 429 | monitor | Aiogram simulato | consegna effettiva
M14 | 7 | Ambiguità | providers/screens.py | test_scoped_association, test_ambiguous_menu | sost. #17 | associazione univoca | lettore | sintetica | risposte reali
M15 | 21,22 | Manuali e prove | docs/OPERATIONS.md, scripts/install.sh | test_activation | sost. #17 | procedure aggiornate | installer | Debian 12 e Ubuntu 24.04 in container | systemd reale e H24
M16 | 1–30 | Corrispondenza delle sezioni | README.md, docs/REQUIREMENTS_MATRIX.md | test_readme_sections_match_matrix | sost. #17 | controllo strutturale | pytest | 535 voci testuali | audit funzionale ancora necessario
M17 | 6–8 | Separazione segnali e schermate | models.py, providers/history.py | test_history_scope_and_hidden_text, test_compact_has_no_structured_selection | sost. #17 | nessuna inferenza | SQLite | sintetica | risoluzione autentica pendente
M18 | 13 | Classificazione errori, riattivazione e rilascio delle risorse | providers/recovery.py, providers/registry.py | test_recover_transport, test_stop_nonrecoverable, test_failed_release_recovery | #25 | collegato | monitor | sintetica | interruzioni autentiche H24
M19 | 13,14 | Persistenza dei limiti obbligatori | providers/recovery.py, polygun/wait.py | test_mandatory_wait_survives_restart, test_retry_after_during_connection_cycle, test_legacy_and_peer_wait | #25 | collegato | SQLite v5 | sintetica | limiti effettivi Telegram

## Aggiornamento issue #20 · prevale sulle associazioni storiche per queste funzioni

ID | § | Requisito o vincolo | File | Test area | PR | Implementazione | Verifica | Impedimenti o limiti | Residuo
---|---|---|---|---|---|---|---|---|---
S01 | 5,10 | Profili per fonte e priorità | management_bot/commands.py, signals/contract.py | test_settings, test_bad_settings, test_conflict | issue #20 | collegata | sintetica | alias espliciti | B
S02 | 6 | Formati e URL localizzati | parsers/signals.py, parsers/messages.py | test_standard, test_natural, test_bad, test_url_alias_and_scope | issue #20 | collegata | sintetica | frasi controllate | B
S03 | 6,8,9 | Dizionario e Decimal | signals/contract.py, parsers/signals.py | test_vocabulary, test_numbers | issue #20 | locale | sintetica | nessuna equivalenza automatica | B/C
S04 | 7,8 | Identità, isolamento e vincoli | signals/resolution.py, providers/polygun.py | test_mismatch, test_scoped_review, test_compact_is_not_a_default_market | issue #20 | risolutore collegato | sintetica | mapping PolyGun vuoto | C
S05 | 10,12,14 | Riepilogo, duplicati e modifiche | queue/intake.py, runtime.py, signals/resolution.py | test_runtime_to_private_dispatcher, test_edit_before_original, test_persistence | issue #20 | collegata | offline | solo aggiornamenti ricevuti | B
S06 | 6,14,22 | Scadenze e ripristino v5 | providers/registry.py, polygun/live.py, queue/intake.py | test_restored, test_time, test_expiry_after_receipt | issue #20 | collegata | sintetica | nessun nuovo schema | B/E

## Estensione gestionale della issue #20 · PR #26

La [matrice dedicata](ISSUE_20_MATRIX.md) dettaglia i requisiti S01–S20, A01–A13, B01–B14, D01–D14, E01–E04 e UI01–UI16 con file, prove e limiti. I codici sono locali a quella matrice. Le righe R01–R30 del README restano invariate. Il pannello, i profili passivi e le regole guidate sono verificabili offline. Restano aperti la verifica indipendente e il collaudo autentico.
