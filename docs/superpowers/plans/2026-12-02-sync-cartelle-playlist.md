# Sync cartelle -> playlist Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Un doppio clic allinea le playlist di Apple Music alle cartelle di primo livello.

**Architecture:** Lo scanner fotografa le cartelle, una funzione pura confronta la foto col registro e con Music e produce le azioni, un esecutore le applica tramite un adattatore AppleScript. Il confronto e l'esecutore si testano con un Music finto.

**Tech Stack:** Python 3 (solo libreria standard, `unittest`), `osascript`.

**Spec:** `docs/superpowers/specs/2026-12-02-sync-cartelle-playlist-design.md`

## Global Constraints

- Nessuna dipendenza esterna (via `dotenv` e `watchdog`); `ROOT` letta da `.env` o dall'ambiente.
- Mai cancellare o modificare file sotto `ROOT`.
- Mai toccare playlist non presenti nel registro; mai togliere dalla libreria tracce con `imported: false`.
- Estensioni: `.mp3 .m4a .aac .wav .aiff`; `.flac` segnalato e saltato.
- Registro: `~/Library/Application Support/music-sync/state.json`.
- AppleScript: valori passati con `on run argv`, mai interpolati nel testo.
- I test non toccano mai la libreria reale.
- Messaggi all'utente in italiano.

## Review Focus

1. `ROOT` mancante, disco scollegato o cartella vuota: si interrompe, non rimuove nulla (Task 1).
2. File solo su iCloud (`.nome.ext.icloud`): il brano resta com'è e viene segnalato (Task 1, 2).
3. Sync interrotto a metà: il registro riflette le azioni riuscite, il rilancio non duplica (Task 3).
4. Nomi con virgolette, apostrofi, accenti (NFD/NFC): nessun errore né playlist doppie (Task 2, 4).
5. Playlist o brano del registro cancellati a mano in Music: vengono ricreati (Task 2).

---

### Task 1: Scanner

**Files:** Modify `scanner.py`; Create `tests/test_scanner.py`, `tests/__init__.py`

**Interfaces — Produces:**
`FileInfo(size: int, mtime_ns: int)`;
`Scan(playlists: dict[str, dict[str, FileInfo]], skipped: list[str], offline: set[str])` (chiavi: percorsi assoluti; nomi in NFC);
`scan_library(root: str) -> Scan`, solleva `LibraryError` se la radice manca o non contiene alcuna cartella.

- [ ] Test: `test_nested_files_belong_to_top_folder`, `test_loose_and_flac_are_skipped`, `test_hidden_files_ignored` (`._a.mp3` assente), `test_icloud_placeholder_is_offline` (`Rock/.a.mp3.icloud` → `offline` contiene `<root>/Rock/a.mp3`), `test_missing_or_empty_root_raises`, `test_empty_folder_is_empty_playlist`.
- [ ] `python3 -m unittest tests.test_scanner -v` → FAIL.
- [ ] Implementare (ricorsivo, ignora i nascosti).
- [ ] Stesso comando → PASS. Commit `feat: recursive library scanner`.

### Task 2: Registro e pianificatore

**Files:** Create `state.py`, `planner.py`, `tests/test_planner.py`

**Interfaces — Consumes:** `Scan`, `FileInfo`.
**Produces:**
`State(playlists: dict[str, str], tracks: dict[str, Track])`, `Track(id: str, size: int, mtime_ns: int, imported: bool)`, `load(path: Path) -> State` (assente → vuoto; corrotto → errore, mai vuoto), `save(state, path)` atomico;
`Snapshot(playlists: dict[str, tuple[str, set[str]]], library: set[str])` (id playlist → (nome, id tracce));
`Action(kind: str, playlist: str = "", path: str = "", track_id: str = "", old_path: str = "")`;
`make_plan(scan, state, snap) -> tuple[list[Action], list[str]]` (azioni, avvisi).
Kind, in quest'ordine: `delete_track`, `create_playlist`, `import`, `move`, `add`, `remove`, `delete_playlist`.

- [ ] Test, uno per riga:
  - cartella nuova → `create_playlist` + `import` per file;
  - secondo giro invariato → `[]`;
  - file cancellato, importato → `remove` + `delete_track`;
  - file cancellato, `imported=False` → solo `remove`;
  - traccia presente anche in una playlist non gestita → niente `delete_track`;
  - spostato (stesso nome, size, mtime_ns) → `move` + `add` + `remove`, nessun `import`;
  - sostituito (size o mtime diversi) → `delete_track` (se importato) poi `import`;
  - cartella eliminata → `delete_playlist`; rinominata → `create_playlist` + `move`, nessun `import`;
  - playlist omonima non nel registro → nessuna azione su di essa, un avviso;
  - brano aggiunto a mano in playlist gestita → `remove`, mai `delete_track`;
  - playlist o traccia del registro sparita da Music → ricreata / reimportata;
  - percorso in `offline` → nessuna azione;
  - nome NFD nel registro e NFC su disco → `[]`.
- [ ] `python3 -m unittest tests.test_planner -v` → FAIL, implementare, → PASS.
- [ ] Commit `feat: state and sync planner`.

### Task 3: Esecutore e comando

**Files:** Modify `sync.py`; Create `tests/test_sync.py`, `Sincronizza.command` (eseguibile)

**Interfaces — Consumes:** quanto sopra. Oggetto `music` con: `snapshot() -> Snapshot`, `create_playlist(name) -> str`, `delete_playlist(pid)`, `import_file(path) -> str`, `add(track_id, pid)`, `remove(track_id, pid)`, `delete_track(track_id)`.
**Produces:** `apply(actions, scan, state, snap, music, save) -> list[str]` (errori); `main() -> int`.

- `imported` è `True` solo se l'id restituito non era in `snap.library`.
- `save` dopo ogni azione riuscita. Un file che fallisce viene riportato e gli altri proseguono.
- `main`: scansione → piano → riepilogo (nomi delle playlist e dei file) → `Procedo? [s/N]` → applica. Senza azioni: `Tutto già allineato.`
- `Sincronizza.command`: `cd "$(dirname "$0")"`, `python3 sync.py`, attende Invio prima di chiudere.

- [ ] Test con Music finto: `test_preexisting_track_not_marked_imported`, `test_failure_keeps_successful_actions_and_rerun_has_no_duplicates`, `test_answer_no_changes_nothing`.
- [ ] `python3 -m unittest tests.test_sync -v` → FAIL, implementare, → PASS.
- [ ] Commit `feat: confirmed sync command`.

### Task 4: Adattatore Music, pulizia, README

**Files:** Modify `music.py`, `README.md`, `.gitignore`; Delete `reset.py`, `watcher.py`; Create `tests/test_music.py`

**Interfaces — Produces:** `Music(run=subprocess.run)` con i metodi del Task 3; id = `persistent ID`. Solo playlist utente normali (non smart, non cartelle). `remove` toglie dalla playlist, `delete_track` da `library playlist 1`.

- [ ] Test `test_values_are_passed_as_argv`: con nome `L'estate "2026"`, il valore è un argomento di `osascript` e non compare nel testo dello script.
- [ ] `python3 -m unittest discover -v` → FAIL, implementare, → PASS.
- [ ] README: configurare `ROOT`, doppio clic, regole di sync, permesso Automazione di macOS.
- [ ] Prova reale, solo con l'ok dell'utente: cartella temporanea `zz-test` con apostrofo nel nome e due file audio generati; sync, spostamento, cancellazione, rilancio; verificare in Music (sia con "Copia i file" attivo sia no, se l'utente vuole cambiare l'impostazione) e ripulire.
- [ ] Commit `feat: music adapter, remove reset and watcher`.
