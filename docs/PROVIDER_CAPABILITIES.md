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
| PolyGun | Mercati | PARZIALMENTE SUPPORTATA | [Guida ufficiale](https://polygun.gitbook.io/polygun-docs/llms.txt) e prove sintetiche di apertura. Nessun prezzo assegnato alla selezione. Liste passive di soli link recenti |
| PolyGun | Saldo e riepiloghi di portafoglio e ordini | PARZIALMENTE SUPPORTATA con lettura visibile locale | Solo ultimo messaggio del bot, test sintetici. Singoli ordini e posizioni non verificati |
| PolyGun | Commissioni e slippage | Informazione economica | [Supporto](https://github.com/zarbopiero963-droid/POLYGUN-BRIDGE/issues/3), calcoli teorici sintetici |
| PolyCopy | Tutte le consultazioni | NON VERIFICATA | Nessuna factory registrata. In attesa delle risposte del supporto |

Per impostazione predefinita solo `/markets URL` e `/markets ID` sono abilitabili con la connessione. Il registro dei callback autentici resta vuoto e i pulsanti che richiedono un clic verificato restano nascosti. Nessun collaudo autentico svolto. La voce PolyCopy è solo descrittiva.

Con POLYGUN_VISIBLE_READS=1 il gestionale espone anche i comandi senza argomento. Consultare il manuale operativo per i limiti di questa modalità.

Il filtro di età si applica a tutte le letture passive, con le soglie descritte nel [manuale operativo](OPERATIONS.md#età-del-messaggio-visibile).

Il catalogo passivo è collegato a PolyGun. PolyCopy resta disabilitato. Le categorie informative e di navigazione descrivono i controlli osservati senza abilitarli. Nessuna schermata autentica è stata collaudata nel runtime di questa revisione.
