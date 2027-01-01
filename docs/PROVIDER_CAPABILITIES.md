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
| PolyGun | Saldo, portafoglio, ordini | NON VERIFICATA | Menu documentato e prove di selezione sintetiche. Nessuna lettura strutturata certificata |
| PolyGun | Commissioni e slippage | Informazione economica | [Supporto](https://github.com/zarbopiero963-droid/POLYGUN-BRIDGE/issues/3), calcoli teorici sintetici |
| PolyCopy | Tutte le consultazioni | NON VERIFICATA | Nessuna factory registrata. In attesa delle risposte del supporto |

Solo `/markets URL` e `/markets ID` sono abilitabili con la connessione. Il registro dei callback autentici resta vuoto e i pulsanti che richiedono un clic verificato restano nascosti. Nessun collaudo autentico svolto. La voce PolyCopy è solo descrittiva.
