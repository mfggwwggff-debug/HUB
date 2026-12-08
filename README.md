# Hub maison

Tableau de bord mural pour iPad (testé pour un iPad 7e génération en paysage, et en portrait). Une seule page web, publiée par GitHub Pages.

- **Écrans** : Accueil, Maison (scènes via Raccourcis), Transports, Info trafic, Plans, Météo, Actu, Galerie, Rotation et capteurs, Réglages.
- **Veille** : illustration, plan schématique du réseau avec les bus en temps réel, ou tes photos ; mode nuit en rouge ; écran noir quand la pièce est dans le noir (caméra).
- **Deux thèmes** : Verre givré et Studio, chacun en clair ou sombre (ou selon l'heure).

## D'où viennent les données

| Donnée | Source |
| --- | --- |
| Horaires, lignes, logos, plans, info trafic | Publiés par l'appli horaires `mfggwwggff-HorairesBUS` (même compte GitHub Pages). Le hub charge aussi son moteur (`build/engine.js`, `build/rt.js`). |
| Temps réel | Flux GTFS-RT du réseau (transport.data.gouv.fr), relu toutes les 30 s |
| Météo | Open-Meteo |
| Actu | `actu.json`, relevé toutes les 30 min par la tâche GitHub *Actu (flux RSS)* à partir de `feeds.json` |
| Scènes | Raccourcis Apple (`shortcuts://`), qui pilotent HomeKit |

Les réglages et les photos de veille restent dans le navigateur de l'iPad.

## Installer sur l'iPad

1. Ouvrir l'adresse GitHub Pages du dépôt dans Safari, puis **Partager → Sur l'écran d'accueil**.
2. Lancer le hub depuis son icône, toucher l'écran pour démarrer (son, voix, écran allumé).
3. Réglages de l'iPad : **Luminosité et affichage → Verrouillage auto → Jamais**, et **Accessibilité → Accès guidé** pour bloquer l'iPad sur le hub.
4. Dans **Rotation et capteurs**, activer la caméra frontale si on veut la détection de présence et de lumière.

## Raccourcis à créer (app Raccourcis)

Un raccourci par ligne du réglage *Scènes*, avec **exactement** le même nom. Par défaut : `Bonjour !`, `Chill`, `Bonsoir !`, `Tout éteindre` et `Sleep` (action « Contrôler la maison » → la scène voulue).

**Coucher** : la scène dont le raccourci porte le nom du réglage *Raccourci du coucher* (`Sleep` par défaut) lance la séquence de nuit : « Bonne nuit » à voix haute, le raccourci, une lune animée 10 s, l'heure en rouge 2 min, puis écran noir jusqu'à la fin du mode nuit (6 h 30). Les capteurs et les rappels ne réveillent pas l'écran pendant ce temps ; un toucher l'annule. Au matin, le hub revient sur l'heure rouge.

La clim (PortaSplit) reviendra avec Home Assistant.

## Tester sur un ordinateur

Ajouter `?simu=2026-12-08T08:05` à l'adresse pour simuler une heure (temps réel coupé) et `&go=1` pour passer l'écran de démarrage.
