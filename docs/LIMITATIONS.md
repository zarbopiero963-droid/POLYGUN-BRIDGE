# Limiti della base offline

Il ramo originario non conteneva i test, il parser e il router citati nei resoconti
iniziali. La suite riproducibile è in tests/test_offline_base.py e
tests/test_offline_interfaces.py. I risultati storici su Python 3.10 non costituiscono
una certificazione. Il workflow applicativo installa il progetto su CPython 3.12.

* Il ciclo offline mantiene la pausa e l'arresto di emergenza. Il login Telethon,
  la ricezione, il polling Aiogram e le consultazioni reali restano fuori ambito.
* Il trasporto di prova e il ricevitore in memoria sono confinati ai test.
* Il parser verifica URL, formato, valori e ambiguità comuni. Non certifica formati
  reali, condizioni economiche o interpretazione di messaggi arbitrari.
* Le modifiche ai contratti di identità e permessi della PR 16 sono separate.
* Il ripristino richiede una chiave esterna e usa una destinazione nuova.
  Restano da verificare ripristino operativo, riavvio systemd, continuità H24 e carico.
* La policy della PR 1 richiede assegnazioni vuote anche nelle versioni storiche
  di .env.example. La scansione completa è un requisito di integrazione.
