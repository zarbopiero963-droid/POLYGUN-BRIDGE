# Gestire il bridge da Telegram

Aprire la chat privata del bot gestionale e inviare `/menu`. Il bot richiede una sessione Telethon già autenticata dal proprietario e il token gestionale configurato localmente. Non inviare segreti, OTP, chiavi o messaggi personali come esempi. Gli input di prova passano attraverso Telegram. Il bridge non li archivia come messaggi, regole o consultazioni. Gli unici valori salvati sono le opzioni e le associazioni scelte.

## Motore e impostazioni

- **Avvia** avvia il motore preservando la pausa. **Pausa** sospende la ricezione e annulla le consultazioni attive. **Riprendi** avvia e rimuove la pausa se il blocco di emergenza non è inserito.
- **Stop controllato** richiede conferma, ferma la ricezione e lascia aperto il gestionale. **Stop emergenza** agisce subito e sospende le richieste. I comandi storici /stop e /emergency restano arresti di emergenza. Sbloccare da Settings e poi premere Riprendi. Nessuna azione modifica ordini esterni.
- **Settings** permette di scegliere il provider per impostare timeout complessivo di consultazione da 1 a 120 secondi e riconnessione automatica dopo insuccesso. Il pulsante indica lo stato corrente. Disattivarla non annulla il collegamento iniziale. Il limite complessivo non allunga i timeout interni dell'adattatore. Le attese obbligatorie prevalgono sulla riattivazione manuale.
- **Notifiche** modifica gli interruttori globali. **Stato sistema** e **Diagnostica** mostrano risorse e stato locale. RAM e disco minimi si impostano in MB. Lingua cambia i pulsanti principali e le azioni comuni fra italiano e inglese. Descrizioni, diagnostica e parte delle etichette tecniche restano in italiano o nel lessico del protocollo.
- **Backup e ripristino** mostra l'ultima esecuzione registrata dal timer. **Prova ripristino** usa una chiave effimera e una copia cifrata temporanea del database. Verifica schema, integrità e pausa della copia, poi la elimina. Non sostituisce un backup permanente. **Aggiornamenti e rollback** mostra release e archivi. Ripristino del database attivo, installazione di release e interventi root restano locali secondo [manuale operativo](OPERATIONS.md). Il bot non riceve la chiave degli archivi.
- Una sola tastiera del pannello è corrente. I pulsanti amministrativi sono monouso e scadono dopo cinque minuti. Per annullare una bozza usare Menu. In caso di errore o riavvio riaprire /menu. Gli esempi non vengono reinviati. Confermare il riavvio del gestionale solo se l'unità systemd è stata installata.

## Fonte e parser senza JSON

1. **Fonti Telegram → Nuova fonte**. Inviare l'ID numerico Telegram con il segno corretto, già accessibile alla sessione. Vengono controllati ID, tipo, stato della chat e conflitti con gli ID riservati. Il bot non entra in gruppi e non chiede privilegi. Dare un nome e confermare la creazione in stato sospeso. Test identità ripete il controllo. L'ID resta immutabile. Per cambiarlo creare una nuova fonte.
2. **Editor parser**. Scegliere formato e lingua. Il filtro sport esige il campo sport corrispondente. Il prefisso, per esempio #go, richiede uno spazio prima del corpo. Per togliere il filtro scrivere un trattino. In **Associa campo** digitare un nome locale come pick e scegliere selection. In **Alias selezione** digitare sopra e scegliere over. Un trattino azzera la relativa mappa.
3. Per un formato a colonne scegliere **Crea da esempio**, poi un separatore tra barra verticale, virgola, punto e virgola o punto mediano. Inserire per esempio `https://polymarket.com/event/demo | Over 2.5 | YES`. Assegnare nell'ordine url, selection, outcome. Ripetere l'esempio per verificare l'estrazione. Ogni colonna richiede un nome distinto, da 3 a 18 campi. Non sono ammessi escape, espressioni regolari o codice forniti dall'utente.
4. **Prova esempio** restituisce campi estratti, normalizzati e stato. Un errore non crea richieste. Il risultato unverified_market è atteso in assenza di evidenze economiche. Vedere [contratto, formati ed errori](ISSUE_20_COMPATIBILITY.md). Impostare anche validità, deduplicazione, precedenza, importo indicativo, limite e ordine. **Avvisi** filtra le notifiche dei messaggi di questa fonte prima delle preferenze globali.
5. **Provider/account** associa il profilo selezionato al solo account del proprietario autenticato. Nessun vincolo permette la scelta manuale del provider. L'associazione all'ingresso e quella attuale devono consentire entrambe la lettura. Non è possibile spostare un vecchio segnale vincolato su un altro provider.
6. **Salva → Conferma** pubblica la revisione. **Versioni** apre le precedenti, anche quella antecedente alla prima modifica. Ripristinare selezionando la versione, controllando l'anteprima e salvando una nuova revisione. Le bozze sono volatili. Le configurazioni salvate restano in SQLite v5 e nel backup cifrato.
7. **Abilita** ripete il controllo Telegram. Disabilita sospende la fonte. Elimina richiede conferma ed effettua una rimozione logica conservando storico e duplicati. Ricreare lo stesso ID ripristina la fonte sospesa con le configurazioni precedenti.

## Provider

1. Da **Provider → Nuovo provider** indicare identificativo locale minuscolo, username e ID numerico del bot già conosciuto. Prima della conferma verificare questi dati sui canali ufficiali. L'identità Telegram non certifica l'affidabilità commerciale.
2. Scegliere una capacità e inserire l'etichetta di una riga informativa osservata. L'adattatore verifica con Telethon che l'ultimo messaggio ricevuto direttamente da quell'ID corrisponda esattamente al formato scelto. Occorre un messaggio di massimo 60 secondi, senza inoltro o intermediario. Un edit non rinnova la data. Il profilo nasce disabilitato. Le regole seguenti descrivono esclusivamente la grammatica locale, senza attribuirla a provider reali.

| Capacità | Unica riga ammessa | Significato informativo |
|---|---|---|
| markets | Etichetta seguita da due punti, spazio e URL Polymarket | Elenco con un link |
| balance | Etichetta seguita da due punti, spazio e numero USD | Saldo osservato |
| portfolio | Stessa forma con etichetta distinta | Valore aggregato posizioni |
| orders | Stessa forma con etichetta distinta | Importo bloccato |

3. Abilitare, selezionare e usare i test disponibili. Per estendere il mapping disabilitare il profilo e scegliere **Nuova versione mapping**. Ogni nuova capacità o sostituzione richiede una nuova osservazione. Catalogo e Capacità mostrano solo il provider selezionato. Il catalogo memorizza le impronte HMAC e oscura i pulsanti sconosciuti. Non autorizza azioni. La navigazione remota richiede una rotta revisionata e una seconda autorizzazione esatta del callback. Entrambi i registri sono vuoti.
4. In **Cronologia** scegliere una richiesta. **Consulta link** richiede conferma e ricontrolla fonte, provider e scadenza. PolyGun può ricevere il solo URL. Il profilo passivo non invia messaggi e richiede lo stesso URL nella riga visibile. Nessun dato del segnale genera un ordine. Il riepilogo è distinto dalla consultazione. Una lettura incerta richiede la verifica della chat e il recupero manuale /retry ID_CONSULTAZIONE.
5. PolyGun resta un adattatore dedicato configurato localmente per le credenziali. PolyCopy resta disabilitato. Un formato osservato prova la struttura di una riga. Non prova prezzi, regole o corrispondenze economiche. Le interfacce che richiedono altri protocolli, formati multilinea o nuovi callback richiedono un adattatore revisionato. Nessun pulsante Telegram permette di superare questo limite.
