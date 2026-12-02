# music-sync

Una cartella di primo livello = una playlist di Apple Music.

## Avvio

1. Nel file `.env` accanto a questo README scrivi `ROOT=/percorso/della/musica`.
2. Doppio clic su `Sincronizza.command`.
3. Leggi il riepilogo e rispondi `s` per applicare.

La prima volta macOS chiede il permesso di controllare Music
(Impostazioni di Sistema → Privacy e sicurezza → Automazione).

## Regole

- Comandano le cartelle: le modifiche fatte a mano in una playlist gestita vengono annullate.
- I file nelle sottocartelle finiscono nella playlist della cartella principale.
- Un file cancellato esce dalla playlist e, se importato da qui, anche dalla libreria.
- I tuoi file non vengono mai cancellati o modificati.
- Le playlist non create da qui non vengono toccate (se hanno lo stesso nome, la cartella è saltata).
- FLAC e brani fuori dalle cartelle vengono segnalati e saltati.
- Il registro è in `~/Library/Application Support/music-sync/state.json`: non cancellarlo,
  altrimenti le playlist già create risultano "non tue" e vengono saltate.

Test: `python3 -m unittest discover`
