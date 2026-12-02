# music-sync

Tieni la musica nelle tue cartelle: Apple Music ne crea le playlist.

```
Musica/                 Apple Music
  Rock/          →      playlist «Rock»
    a.mp3
    Live/b.mp3          (anche b finisce in «Rock»)
  Chill/         →      playlist «Chill»
```

Una cartella di primo livello = una playlist.

## La prima volta

1. Crea un file di nome `.env` nella cartella di music-sync, con dentro la riga
   `ROOT=/percorso/della/tua/musica`
2. Fai doppio clic su `Sincronizza.command`.
3. macOS chiede il permesso di controllare Music: accetta. Se hai rifiutato, riattivalo in
   Impostazioni di Sistema → Privacy e sicurezza → Automazione.

Serve Python 3. Non c'è altro da installare.

Se hai già playlist con lo stesso nome delle cartelle (anche create dalla versione
precedente di questo tool), vengono saltate: rinominale o eliminale in Music.

## Ogni volta che cambi qualcosa

1. Aggiungi, togli o sposta i file nelle cartelle.
2. Doppio clic su `Sincronizza.command`.
3. Leggi l'elenco di cosa cambierà.
4. Scrivi `s` e Invio per applicare. Solo Invio per annullare.

Non parte niente da solo: finché non premi, Music non cambia.

## Cosa succede

| Nelle cartelle | In Apple Music |
|---|---|
| Aggiungi un file | Entra nella playlist |
| Cancelli un file | Esce dalla playlist; dalla libreria solo se l'aveva importato il tool e non è in altre tue playlist |
| Sposti un file in un'altra cartella (stesso nome) | Passa all'altra playlist |
| Sostituisci un file (stesso nome) | Viene reimportato |
| Crei una cartella | Nuova playlist |
| Elimini una cartella | La sua playlist viene rimossa |
| Rinomini una cartella | La vecchia playlist sparisce, ne nasce una col nome nuovo |

## Da sapere

- **Comandano le cartelle.** Se modifichi a mano in Music una playlist creata dal tool,
  al sync successivo torna come la cartella.
- I tuoi file non vengono mai cancellati o modificati.
- Le playlist che non ha creato il tool non vengono toccate.
- Formati: mp3, m4a, aac, wav, aiff. I FLAC vengono segnalati e saltati.
- I brani sciolti fuori dalle cartelle vengono ignorati.
- Il tool ricorda cosa ha fatto in `~/Library/Application Support/music-sync/state.json`.
  Non cancellarlo, o non riconoscerà più le sue playlist.

## Stato del progetto

Provato finora solo con un Apple Music simulato. Al primo uso conviene partire da una
cartella di prova con pochi brani. Da verificare in particolare: i file spostati quando
Music non copia i file nella propria libreria.

Test: `python3 -m unittest discover`
