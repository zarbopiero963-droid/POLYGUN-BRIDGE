# Matrice della issue #20 ampliata · PR #26

[Specifica](https://github.com/zarbopiero963-droid/POLYGUN-BRIDGE/issues/20) · [Contratto](ISSUE_20_COMPATIBILITY.md) · [Manuale](TELEGRAM_PANEL.md)

Percorsi relativi a src/polygun_bridge. I nomi dei test sono ricercabili sotto tests con prefisso test_. Le verifiche sono offline. Una riga indica il perimetro del test, senza certificare dati economici o disponibilità sul provider reale.

## Segnali e dizionario

| ID | Requisito | Implementazione | Test | Limite o residuo |
|---|---|---|---|---|
| S01 | Formato standard strutturato | parsers/signals.py | standard | campi ammessi |
| S02 | Link e Over 2.5 YES | parsers/signals.py | compact_is_not_a_default_market | nessun mercato predefinito |
| S03 | JSON e chiavi personalizzate | parsers/signals.py | url_alias_and_scope, settings | oggetto piatto |
| S04 | Linguaggio naturale e alias | signals/contract.py | natural, conflict | italiano e inglese controllati |
| S05 | Link localizzati e rifiuto di URL impropri | parsers/messages.py | bad, url_alias_and_scope | esistenza pagina da verificare |
| S06 | Evento, mercato, selezione, partecipante | models.py, signals/resolution.py | mismatch, event_time_and_selection | confronto esatto |
| S07 | Periodo, linea e outcome distinti | parsers/signals.py | vocabulary, mismatch | nessuna deduzione dal NO |
| S08 | Moneyline, vittoria casa, ospite e pareggio | signals/contract.py | vocabulary, natural | solo vocabolario |
| S09 | Totali, BTTS, handicap, spread e risultato esatto | signals/contract.py | vocabulary, natural | regole di liquidazione da verificare |
| S10 | Tempi, quarti, periodi, inning e set | parsers/signals.py | vocabulary | nessuna equivalenza implicita |
| S11 | Tennis, basket, baseball, hockey, giocatori e mercati non sportivi | signals/contract.py | vocabulary | categorie estensibili |
| S12 | Importo, limite e ordine informativi | parsers/signals.py | standard, conflict | solo USD |
| S13 | Decimal e quote americane, decimali, probabilistiche | parsers/signals.py | numbers, bad | nessuna conversione |
| S14 | Incompleti, ambigui e conflitti | parsers/signals.py, signals/resolution.py | partial, bad, exact | rifiuto o sospensione |
| S15 | Scadenze e date anomale | runtime.py, parsers/signals.py | time, expiry_after_receipt | dipende dai timestamp disponibili |
| S16 | Duplicati, modifiche, riavvio | queue/intake.py | persistence, edit_before_original | modifiche ricevute |
| S17 | Risoluzione con catalogo attuale | signals/resolution.py | scoped_review, distinct_adapters_end_to_end | positivo solo sintetico |
| S18 | Rifiuto di mercato chiuso, scaduto, discordante o senza prove | signals/resolution.py | mismatch, compact_is_not_a_default_market | nessun mapping autentico abilitato |
| S19 | Riepilogo, conferma, motivazioni e storico | management_bot/console.py, signals/resolution.py | two_profiles_and_polygun, distinct_adapters_end_to_end | sola consultazione su richiesta |
| S20 | Separazione log, stato e dati riservati | queue/intake.py, security/inline.py | partial, history_scope_and_hidden_text | filtri euristici, SQLite privato |

## Pannello, fonti ed editor

| ID | Requisito | Implementazione | Test | Limite o residuo |
|---|---|---|---|---|
| A01 | Chat privata e proprietario | management_bot/aiogram_bind.py | telegram_dispatch, require_direct_private_sender | trasporto simulato |
| A02 | Tastiera locale, scadenze e conferme | management_bot/console.py | controls, telegram_dispatch | una sessione per processo |
| A03 | Avvia, pausa, riprendi | core/service.py | controls | Avvia conserva la pausa |
| A04 | Stop controllato, emergenza e sblocco | core/service.py, management_bot/console.py | controls, restart | gestione resta disponibile |
| A05 | Riavvio processo | management_bot/aiogram_bind.py, runtime.py | runtime | systemd reale da collaudare |
| A06 | Timeout per provider | providers/registry.py | settings_persist | 1–120 secondi |
| A07 | Riconnessione configurabile | providers/registry.py | settings_persist, flood | attese obbligatorie invariabili |
| A08 | Notifiche globali e per fonte | notifications/prefs.py, runtime.py | settings, runtime_to_private_dispatcher | consegna reale da verificare |
| A09 | Stato, risorse e diagnostica | management_bot/commands.py | settings | diagnostica locale |
| A10 | Backup e ripristino | security/archive.py | columns_and_roundtrip, restored | prova temporanea, sostituzione live locale |
| A11 | Aggiornamento e rollback | management_bot/console.py, scripts/update.sh | settings, tests/linux-offline.sh | stato nel bot, operazioni root locali |
| A12 | Lingua | management_bot/console.py | settings | pulsanti principali IT/EN, traduzione parziale |
| A13 | Cronologia, consultazioni e schermate | management_bot/console.py, providers/history.py | two_profiles_and_polygun, history_pages_and_removals | ultime 20 richieste |
| B01 | Creare, elencare, nominare e modificare | management_bot/editor.py | editor | ID immutabile |
| B02 | Verificare identità Telegram e autorizzazione gruppi/canali | providers/configurable.py | channel_identity, unavailable_source | verifica accessibilità della sessione |
| B03 | Testare, abilitare e sospendere | management_bot/editor.py | editor | fonte nuova sospesa |
| B04 | Eliminare con conferma | sources/registry.py, management_bot/editor.py | editor | rimozione logica |
| B05 | Formato, lingua e filtri | parsers/signals.py, management_bot/editor.py | editor | prefisso e sport esatti |
| B06 | Alias e associazione campi | management_bot/editor.py | editor | lessico chiuso |
| B07 | Esempio e regola dichiarativa a colonne | management_bot/editor.py, parsers/signals.py | columns_and_roundtrip | 3–18 colonne |
| B08 | Anteprima estratta e normalizzata | management_bot/editor.py | editor, columns_and_roundtrip | esempio escluso da coda e archivio |
| B09 | Prova errori e ambiguità | management_bot/editor.py | editor, bad | nessun codice eseguibile |
| B10 | Configurazione e precedenze indipendenti | signals/contract.py | settings, conflict, bad_settings | priorità esplicita |
| B11 | Importi, ordine, limiti, TTL e deduplicazione a pulsanti | management_bot/editor.py | editor | valori indicativi |
| B12 | Salva, modifica, versiona e ripristina | sources/profiles.py | editor, legacy_and_editor_restore | bozze non persistenti |
| B13 | Associazione provider/account | sources/profiles.py, providers/registry.py | two_profiles_and_polygun | singolo titolare autenticato |
| B14 | Persistenza e backup | sources/profiles.py, security/archive.py | two_profiles_and_polygun | SQLite v5 senza migrazioni |

## Adattatori e accettazione

| ID | Requisito | Implementazione | Test | Limite o residuo |
|---|---|---|---|---|
| D01 | Contratto comune e registro | providers/base.py, providers/registry.py | distinct_adapters_end_to_end | separazione parser e trasporto |
| D02 | Creazione da Telegram | providers/configurable.py, management_bot/console.py | two_profiles_and_polygun | profilo passivo |
| D03 | ID, username, mittente, provenienza e freschezza | providers/configurable.py, telegram/freshness.py | untrusted, denied | identità Telegram, non affidabilità commerciale |
| D04 | Capacità e mapping versionato | providers/configurable.py | passive_capabilities, two_profiles_and_polygun | quattro tipi di riga ammessi |
| D05 | Rifiuto di profili senza prova | providers/configurable.py | proof_binding, untrusted | prova locale associata alla versione |
| D06 | Selezione, attivazione, disattivazione e test | management_bot/console.py | two_profiles_and_polygun | profili creati sospesi |
| D07 | Catalogo HMAC isolato | providers/screens.py | catalog_scopes, scoped_tags_not_authority | pulsanti sconosciuti oscurati |
| D08 | Navigazione remota verificata | providers/navigation.py, security/inline.py | reviewed_navigation_fixture, no_automatic_navigation | autorizzazioni operative vuote |
| D09 | Correlazione e normalizzazione | providers/configurable.py, mapping.py | no_automatic_navigation, passive_capabilities | link esatto, nessuna attribuzione di prezzo |
| D10 | Timeout, FloodWait e riconnessione | providers/recovery.py, providers/registry.py | mandatory_wait_survives_restart, flood, recover_transport | collaudo H24 pendente |
| D11 | Isolamento e recupero | providers/registry.py | cleanup_failure_isolated, no_replay_uncertain | retry manuale |
| D12 | Due adattatori distinti e PolyGun | providers/__init__.py, providers/polygun.py | distinct_adapters_end_to_end, runtime_to_private_dispatcher | rete simulata |
| D13 | Due profili Telegram configurati indipendentemente | providers/configurable.py | two_profiles_and_polygun | risposte sintetiche |
| D14 | PolyCopy inattivo e operazioni vietate | providers/configurable.py, security/inline.py | denied, no_automatic_navigation | nessun ordine automatico |
| E01 | Regressioni 520 e 611, Python 3.12 | tests, .github/workflows/ci.yml | pytest, confronto ID | risultati nel rapporto PR |
| E02 | Debian 12, Ubuntu 24.04, aggiornamento e recupero | tests/linux-offline.sh | installazione offline | systemctl simulato |
| E03 | Protezione credenziali | .github/check_credentials.py, .github/workflows/protect.yml | Credential protection e Gitleaks | scansione automatica |
| E04 | Documentazione e revisione | README.md, docs/TELEGRAM_PANEL.md | revisione indipendente richiesta | nessun merge autorizzato |
