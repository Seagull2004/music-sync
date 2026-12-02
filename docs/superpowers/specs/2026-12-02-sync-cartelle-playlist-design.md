# Design: sync cartelle -> playlist di Apple Music

## Intento
La musica resta in cartelle locali organizzate dall'utente; Apple Music ne rispecchia
l'organizzazione come playlist, che cambiano nel tempo (file aggiunti e rimossi).

## Obiettivi
- Una cartella di primo livello = una playlist.
- Sync a pulsante: `Sincronizza.command` (doppio clic), riepilogo e conferma prima di applicare.
- Comandano le cartelle: le modifiche manuali alle playlist gestite vengono sovrascritte.
- Rilanciare il sync non crea doppioni.

## Non obiettivi
Playlist annidate, conversione FLAC, sync automatico, riportare modifiche da Music ai file.

## Comportamento
- File nuovo: entra nella playlist.
- File cancellato: esce dalla playlist; esce dalla libreria solo se importato dal tool
  e non presente in altre playlist.
- File spostato: cambia playlist senza doppioni.
- File sostituito (stesso nome): reimportato.
- Cartella nuova: nuova playlist. Cartella eliminata o rinominata: la vecchia playlist
  del tool viene rimossa (se rinominata ne nasce una nuova).
- File in sottocartelle: nella playlist della cartella di primo livello.
- Brani sciolti nella radice e FLAC: segnalati e saltati.

## Vincoli di sicurezza
- Mai cancellare file dell'utente.
- Mai toccare playlist non create dal tool; in caso di nome uguale, segnalare e saltare.
- Mai rimuovere dalla libreria brani presenti prima del tool.

## Approcci
1. Pulsante (scelto): l'utente decide quando; nessun processo da tenere attivo.
2. Watcher in background: automatico, ma parte anche a copie in corso.
3. Orari fissi: semplice, ma playlist indietro tra un giro e l'altro.

## Come
- Python, AppleScript via `osascript` (nomi e percorsi passati come argomenti).
- Registro locale dei brani importati e delle playlist create, valido anche se Music
  copia i file nella propria cartella.
- Rimuovere `reset.py` e `watcher.py`; aggiornare il README.

## Lasciato a chi implementa
Formato del registro, struttura dei moduli, test.
