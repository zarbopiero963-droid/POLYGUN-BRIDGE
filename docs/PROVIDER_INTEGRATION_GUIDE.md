# Aggiungere un provider

1. Raccogliere documentazione, autorizzazioni e limitazioni. Conservare privatamente le conversazioni. Lasciare non verificate le funzioni prive di riscontri.
2. Creare providers/nome.py secondo [il contratto](PROVIDER_INTERFACE.md). Separare identificativi, variabili locali e credenziali usando un prefisso dedicato. Definire config_keys e una versione iniziale di mapping.
3. Tradurre solo i campi documentati. Implementare le verifiche di identità e i controlli sui menu. Non dedurre comandi o pulsanti da altri provider.
4. Registrare la classe nel dizionario FACTORIES di providers/__init__.py. Per le funzioni già previste non servono modifiche al runtime, allo schema, ad Aiogram o all'installer. Nuove categorie di dati richiedono revisione del contratto.
5. Usare Synthetic in tests/test_universal.py come esempio di prova offline. Eseguire python -m pytest su Python 3.12. Verificare errori, timeout, collisioni, revoca, credenziali assenti e ripristino. Incrementare mapping a ogni modifica del manifest.
6. Richiedere revisione indipendente. Solo dopo le verifiche concordate aggiungere il nome a BRIDGE_PROVIDERS nel file locale. Controllare /connections e /providers select ID. Disattivare con /providers off ID.

PolyCopy rimane escluso dalla lista delle factory. Nessun endpoint o controllo Telegram è stato ipotizzato.
