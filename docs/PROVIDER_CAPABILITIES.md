# Registro delle capacità

| Stato | Regola gestionale |
|---|---|
| SUPPORTATA | Visibile con evidenza, provider connesso e servizio operativo |
| NON SUPPORTATA | Esclusa |
| PARZIALMENTE SUPPORTATA | Visibile solo per la parte implementata |
| NON VERIFICATA | Esclusa |
| TEMPORANEAMENTE NON DISPONIBILE | Esclusa fino a ripristino |

Una capacità ha evidenze separate per documentazione ufficiale, comunicazione del supporto, test sintetico e collaudo autentico. Le date non disponibili restano nulle. Stato della connessione e capacità dichiarata sono distinti.

| Provider | Funzione | Stato | Evidenza e limiti |
|---|---|---|---|
| PolyGun | Mercati | PARZIALMENTE SUPPORTATA | [Guida ufficiale](https://polygun.gitbook.io/polygun-docs/llms.txt) e prove sintetiche di apertura |
| PolyGun | Saldo, portafoglio, ordini | PARZIALMENTE SUPPORTATA | Menu documentato e prove di selezione sintetiche. Nessuna lettura strutturata certificata |
| PolyGun | Commissioni e slippage | Informazione economica | [Supporto](https://github.com/zarbopiero963-droid/POLYGUN-BRIDGE/issues/3), calcoli teorici sintetici |
| PolyCopy | Tutte le consultazioni | NON VERIFICATA | Nessuna factory registrata. In attesa delle risposte del supporto |

La mappatura 3 legge link, prezzi, liquidità, volume, saldo, valori aggregati del portafoglio e capitale impegnato negli ordini limite. I dettagli delle singole posizioni e degli ordini richiedono formati verificati. Nessun collaudo autentico svolto. La voce PolyCopy è solo descrittiva.

Il catalogo inline opera passivamente. Le viste aggiuntive sono dichiarate da ogni adattatore. Le azioni della tastiera del provider sono bloccate in assenza di vincoli verificati. La paginazione del catalogo gestionale agisce esclusivamente sul database locale.
