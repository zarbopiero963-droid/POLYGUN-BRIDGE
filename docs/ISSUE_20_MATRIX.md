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
| A13 | Cronologia, consultazioni e schermate | management_bot/console.py, providers/history.py | two_profiles_and_polygun, history_pages_and_removals | pagine da dieci richieste |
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
| D04 | Capacità e mapping versionato | providers/configurable.py | passive_capabilities, two_profiles_and_polygun | quattro capacità e schemi multilinea |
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

## Accettazione dell'interfaccia ufficiale

Percorsi del pannello relativi a `management_bot/`. Le prove usano tastiere Aiogram vere e traffico sintetico. Android, grafica del client e comunicazione reale richiedono il proprietario.

| ID | Schermata o requisito | File | Test | Limite |
|---|---|---|---|---|
| UI01 | Dashboard italiana 7 × 2, emoji, ordine e 14 destinazioni | layout.py, panels.py | official_layout | stile del client |
| UI02 | Stato, provider connessi, fonti attive e segnali registrati | panels.py | official_layout, controls | contatori locali |
| UI03 | Settings verticale, valori, limiti, annullamento e conferme | console.py, panels.py | official_layout, settings, settings_persist | sicurezza obbligatoria |
| UI04 | Fonti, creazione sospesa, identità, ripresa, annullamento | wizard.py, editor.py | navigation_recovery, editor | bozza privata di 300 s |
| UI05 | Elenco, stato, modifica, associazioni, sospensione e rimozione | wizard.py, editor.py | editor, two_profiles_and_polygun | eliminazione logica |
| UI06 | Parser, esempio, colonne, alias, campi, filtri, prova e anteprima | editor.py, wizard.py | columns_and_roundtrip, editor | senza invio remoto |
| UI07 | Riutilizzo, differenze, pubblicazione e ripristino | wizard.py, ../sources/profiles.py, ../queue/intake.py | shared_library | revisione condivisa attiva |
| UI08 | Provider, identità, tipo, mapping, test, riepilogo, abilitazione | console.py, panels.py | two_profiles_and_polygun, provider_probe_and_pause | solo profili passivi dal bot |
| UI09 | Formati dichiarativi multilinea, ambiguità e ripristino versionato | ../providers/configurable.py, panels.py | mapping_restore, multiline_closed | grammatica nel manuale |
| UI10 | Catalogo oscurato, schermate, variazioni e navigazione | panels.py, ../providers/history.py | two_profiles_and_polygun, history_pages_and_removals | nessuna nuova autorizzazione remota |
| UI11 | Cronologia, filtri, ID, pagine precedenti e successive | panels.py | full_history, distinct_adapters_end_to_end | comandi storici sintetici invariati |
| UI12 | Notifiche, categorie, test locale, attese e diagnostica | console.py | settings, navigation_recovery | invio autentico pendente |
| UI13 | Stato, risorse, connessioni, attese e aggiornamento UTC | panels.py | navigation_recovery, provider_probe_and_pause | istantanea su richiesta |
| UI14 | Backup, elenco, copia sospesa, prova temporanea ed esito | panels.py, ../security/snapshots.py | service_snapshot, columns_and_roundtrip | attivazione live locale |
| UI15 | Release, candidato, diagnostica, conferma controlli aggiornamento e rollback | panels.py | navigation_recovery, tests/linux-offline.sh | nessuna shell dal bot |
| UI16 | Indietro, home, scadenza, autenticazione, edit, fallback, emergenza e attese | aiogram_bind.py, console.py | controls, telegram_dispatch, panel_delivery, emergency_while_limited | verifica Telegram Android pendente |

### Disposizione italiana e criteri di riferimento

#### Menu principale (righe esatte, da sinistra a destra)
Intestazione: 🤖 POLYGUN-BRIDGE. Stato reale (attivo/in pausa/fermo/emergenza), provider connessi, fonti attive, segnali ricevuti; indicare dati indisponibili senza inventarli.
| Sinistra | Destra |
|---|---|
| ▶️ Avvia | ⏸️ Pausa |
| 🔄 Riprendi | 🛑 Stop |
| 🚨 Stop emergenza | ⚙️ Settings |
| 📡 Fonti Telegram | 🧩 Parser |
| 🔌 Provider | 📋 Cronologia |
| 🔔 Notifiche | 📊 Stato sistema |
| 💾 Backup | 🔄 Aggiornamenti |

#### Settings (una riga per pulsante)
⏱️ Timeout; 🔄 Riconnessione; 🔔 Notifiche; 🛡️ Sicurezza; 💾 Backup e ripristino; 🌐 Lingua; 🔍 Diagnostica; 📦 Aggiornamenti; ⬅️ Menu principale.
Ogni sottosezione mostra valori correnti, unità, limiti, modifica guidata, conferma e annullamento. Non esporre segreti. Aggiornamenti/rollback soltanto attraverso meccanismi amministrativi esistenti, autorizzati e verificati; nessuna esecuzione shell arbitraria.

#### Fonti Telegram (una riga per pulsante)
➕ Crea nuova fonte; 📋 Elenco fonti; ✏️ Modifica fonte; 🧩 Configura parser; 🧪 Test messaggio; ⏸️ Sospendi fonte; 🗑️ Elimina fonte; ⬅️ Menu principale.
Procedura guidata: nome → canale/gruppo e verifica identità/accesso → lingua → formato → filtri e regole → associazione parser → provider/account → validità e deduplicazione → notifiche → riepilogo → conferma. Parametri economici solo informativi. Consentire modifica singola, annullamento e ripresa controllata della procedura; nessuna attivazione implicita. Elenco con nome, stato, provider e paginazione. Dettaglio con modifica, test, abilita/sospendi, elimina con conferma.

#### Parser (una riga per pulsante)
➕ Crea parser; 📋 Elenco parser; ✏️ Modifica regole; 📝 Messaggio di esempio; 🧩 Associa campi; 🧪 Test parser; 👁️ Anteprima risultato; 💾 Salva versione; 🕘 Cronologia versioni; ↩️ Ripristina versione; ⬅️ Menu principale.
Wizard: nome → formato → esempio → campi e alias dichiarativi → filtri → anteprima normalizzata → esito e motivazioni → salvataggio esplicito → associazione fonte. Test senza effetti remoti, nessun JSON obbligatorio, nessun codice arbitrario. Mostrare versione attiva, differenze e conferma ripristino.

#### Provider (una riga per pulsante)
➕ Aggiungi provider; 📋 Elenco provider; ⚙️ Configura adapter; 🧩 Configura mapping; 🔘 Catalogo pulsanti; 🔗 Associa fonte Telegram; 🧪 Test connessione; 🟢 Abilita provider; ⏸️ Disabilita provider; 🔍 Diagnostica; ⬅️ Menu principale.
Wizard: nome → identità verificata → tipo adapter → capacità informative → mapping dichiarato e versionato → test informativo → riepilogo. Provider non verificati restano disabilitati; nessun callback remoto sconosciuto autorizzato; nessun ordine automatico. Catalogo e cronologia consultabili, con dati sensibili oscurati.

#### Altri sottomenu
- Cronologia: segnali, esiti/rifiuti, consultazioni, schermate e modifiche; dettaglio per ID, filtri e paginazione.
- Notifiche: stato, categorie, abilita/disabilita, test locale, attese e diagnostica.
- Stato sistema: runtime, risorse, connessioni, attese obbligatorie, ultimo aggiornamento, aggiorna.
- Backup: stato, crea backup, elenco, ripristina con conferma, esito; usare protezioni e percorsi esistenti.
- Aggiornamenti: versione corrente, disponibilità verificata, diagnostica, aggiornamento/rollback controllati con conferma e indicazione delle limitazioni reali.

#### Navigazione, stato e sicurezza
Tutti i sottomenu hanno ⬅️ Indietro e 🏠 Menu principale (il pulsante di ritorno diretto può coincidere con Menu principale); liste con ◀️ Precedente / Successiva ▶️ e pagina corrente. Preferire modifica del messaggio e tastiera esistenti; fallback controllato se Telegram non consente edit. Rispondere alle callback, evitare duplicati, rispettare limiti Telegram e FloodWait. Stato e conferme derivati dal runtime, non da etichette statiche. Avvia/Pausa/Riprendi/Stop idempotenti; stop emergenza immediato per nuove attività, riattivazione esplicita, nessun reinvio incerto. Conferma per eliminazione, ripristino, aggiornamento e operazioni distruttive; annullamento senza modifiche. Sessioni wizard isolate per proprietario/chat, scadenza, protezione callback obsolete o contraffatte, controllo autorizzazione a ogni passo. Input errato: motivazione comprensibile e possibilità di correggere. Nessuna esposizione di credenziali, wallet, callback grezzi o dati sensibili. Nessuna operazione finanziaria automatica.

#### Criteri UI di accettazione
Verificare tastiere effettivamente generate, righe/etichette, routing di ogni pulsante, navigazione avanti/indietro, aggiornamento dinamico, paginazione, wizard completi senza JSON manuale, annullamento, conferme, autorizzazione, persistenza, riavvio e gestione errori. Nessun pulsante decorativo o funzionalità dichiarata operativa senza implementazione. Test offline con Aiogram e successivo collaudo autentico su Telegram Android, distinguendo prove sintetiche da autentiche. Documentare schermate, flussi, file e test nella matrice della issue #20. Preservare requisiti precedenti, CI verde e revisione indipendente prima del merge.
