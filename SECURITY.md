# Sicurezza di POLYGUN-BRIDGE

## Ambito

Il repository è pubblico. Le funzioni nel README sono requisiti di progetto. I controlli
di questa PR riguardano il repository. Autenticazione, isolamento dei processi, backup
operativi, connettività e servizio H24 richiedono verifiche separate. Non usare dati
reali o fondi durante lo sviluppo e i test. Le operazioni finanziarie restano personali.
Prelievi, esportazione o rivelazione di chiavi private e frasi di recupero sono esclusi.
Non richiedere, acquisire, archiviare o trasmettere tali chiavi o frasi.

## Dati riservati

- Proteggere API ID e hash Telegram, token del bot, numero telefonico, OTP, password
  2FA, codici di recupero e identificativi privati. Una sessione Telethon, anche in
  forma di stringa, può consentire l'accesso all'account. Proteggere anche journal,
  WAL e SHM, database, log, esportazioni, configurazioni e backup.
- Non inviarli in chat, segnalazioni, PR, commit, screenshot, output CI, cache,
  artefatti, cronologia della shell o argomenti della riga di comando. Evitare anche
  messaggi privati e informazioni di portafoglio nei log. Usare dati sintetici.
- Inserire i segreti solo sulla macchina di destinazione con input locale protetto.
  Separare account e provider. Non conservare OTP o password di accesso temporanee.
  Tenere le credenziali fuori dal checkout, ad esempio in `/etc/polygun-bridge/`,
  e lo stato in `/var/lib/polygun-bridge/`. Impostare `umask 077`, directory 0700,
  file 0600 o più restrittivi e proprietario adeguato. Usare un utente di servizio
  dedicato senza privilegi. Processi con lo stesso UID possono leggere gli stessi file.
- Negare l'accesso in assenza di identità verificata. Limitare il gestionale alla
  chat privata del proprietario. Verificare ID numerici, fonti e autorizzazioni.
  Un'etichetta o un pulsante osservato non autorizza alcuna azione.
- Usare solo backup con cifratura autenticata, chiave custodita separatamente e accessi
  limitati. Non pubblicare neppure gli archivi cifrati. Escludere le sessioni dai backup
  ordinari. Verificare integrità e permessi in ambiente isolato prima del ripristino.

## Prima della pubblicazione

Controllare localmente `git status --short`, `git diff --cached --stat` e il contenuto
da pubblicare. Verificare i percorsi con `git check-ignore -v --no-index PERCORSO`.
L'unica eccezione prevista per gli esempi di ambiente è `/.env.example` con valori
vuoti. Eseguire `python3.12 .github/check_credentials.py` e Gitleaks come nel
[workflow](.github/workflows/protect.yml) su una copia con cronologia completa.
La CI non richiede credenziali Telegram. Non usare `git add -f` per dati riservati.

Le regole Git sono sensibili alle maiuscole su Linux e non proteggono file già
tracciati, nomi arbitrari o segreti inseriti in file consentiti. I rilevatori possono
omettere formati sconosciuti. Un controllo verde non certifica l'assenza assoluta
di segreti. La CI interviene dopo il push, quindi effettuare i controlli locali prima.

## Segnalazioni e risposta agli incidenti

Segnalare privatamente al proprietario il componente, lo SHA e l'impatto con prove
minime oscurate. Usare la segnalazione privata GitHub se abilitata o un canale privato
già verificato. Non aprire issue pubbliche con dati sensibili. Se manca un canale
privato, richiedere soltanto un contatto sicuro.

1. Sospendere il servizio interessato e considerare compromesso ogni segreto esposto.
   Revocare i token tramite BotFather, terminare le sessioni Telegram interessate
   dai dispositivi autorizzati e cambiare le password coinvolte. Per API hash e
   credenziali non revocabili direttamente seguire le istruzioni del supporto ufficiale.
2. Verificare accessi, dispositivi, log, cache, artefatti e backup. Se è esposta una
   chiave di backup, sostituirla e rigenerare gli archivi protetti. Un archivio già
   copiato con la sua chiave resta compromesso.
3. Rimuovere i dati dall'indice e coordinare con il proprietario l'eventuale bonifica
   della cronologia e delle copie pubbliche. Una cancellazione o un nuovo ignore
   non revocano un segreto. Non riscrivere la cronologia senza autorizzazione.
4. Ripetere le scansioni, verificare gli accessi e riprendere il servizio soltanto
   dopo aver contenuto l'incidente. Documentare l'esito senza riportare i valori.
