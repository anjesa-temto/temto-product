# TEMPTObot (separat)

Dieser Ordner ist 1:1 aus dem TemptoBot/Customer-Dashboard Patch übernommen.
Er ist **nicht automatisch** in den SaaS-Docker-Stack integriert, weil:
- Ports/Start-Kommandos/Dependencies projektspezifisch sind
- wir keine Annahmen treffen wollen, die euer Phase-5 System brechen

## So startest du ihn separat (lokal)
Bitte nutze die mitgelieferten Start-Skripte/README im `temptobot/` Ordner.

Wenn du willst, integriere ich ihn als eigenen Docker-Service in `docker-compose.yml`
(benötigt: welcher Port, welches Startkommando, ob DB/Redis genutzt wird).
