**LabScan** — logiciel d'imagerie pour microscope de laboratoire, hors ligne, en français et en anglais.
*Microscopy imaging software for the lab, offline, in French and English.*

### Ce que fait LabScan
- **Caméra en direct** : toute caméra de microscope USB reconnue comme webcam. Capture, figer, accéléré, pédale.
- **Formule leucocytaire** : touches 1–5 (0 = indéterminée), un clic par leucocyte, objectif 100 ou 200 cellules, rapport avec pourcentages et valeurs absolues, *« validé par »* l'opérateur.
- **Spermogramme** (manuel OMS, 6e édition 2021) : concentration en cellule de comptage, mobilité au clavier sur l'image en direct (PR / NP / IM), vitalité (éosine-nigrosine), morphologie (critères stricts). Deux réplicats par paramètre avec contrôle de concordance, résultats à côté des limites inférieures de référence OMS 2021, rapport « validé par ». Une valeur sous une limite n'est pas un diagnostic.
- **CASA (mobilité automatique)** : clip de 1 à 3 s depuis la caméra, un fichier vidéo ou un clip synthétique ; détection des têtes, suivi des trajectoires, VCL, VSL, VAP, LIN, STR, WOB, ALH, BCF ; classement PR / NP / IM avec des seuils réglables (pas des valeurs OMS) ; vérification et correction par le technicien avant ajout au réplicat.
- **Détection automatique des spermatozoïdes** sur les champs de concentration, vitalité et morphologie, et **échantillons synthétiques** avec vérité terrain pour contrôler les algorithmes.
- **Détection automatique des leucocytes** : chaque champ capturé est analysé, chaque leucocyte candidat est entouré ; 1–5 ou 0 classe celui en surbrillance, Tab ignore une fausse détection. Rien n'est compté sans la touche du technicien.
- **Emplacement pour classifieur** (hors ligne) : « Installer un modèle… » charge un wbc.onnx avec son wbc.json, vérifié par sha256. Le modèle affiche une « suggestion · à valider » ; la touche du technicien décide toujours. Aucun modèle entraîné n'est fourni dans cette version.
- **Linux** : le .deb garde le bac à sable Chromium complet sur Ubuntu 24.04+ ; l'AppImage n'y plante plus, elle démarre sans bac à sable et affiche un avertissement recommandant le .deb.
- Mesures étalonnées (longueur, aire, périmètre, angle), comptage cellulaire, cellule de Neubauer (viabilité), confluence, transfection, panorama, profondeur de champ étendue, multicanal, rapports.
- Journal d'apprentissage local : chaque champ et chaque cellule étiquetée restent sur le PC du laboratoire. Export uniquement avec le consentement écrit du laboratoire (loi 18-07), sans code dossier.

> **Aide au comptage — pas un dispositif de diagnostic.** Les résultats sont comptés et validés par le technicien.

### Installation
| Système | Fichier |
|---|---|
| Windows 10/11 | `LabScan-…-win-x64.exe` — lancez-le, choisissez le dossier. Pas besoin de droits administrateur. |
| Ubuntu / Debian / Mint | `LabScan-…-linux-amd64.deb` — `sudo apt install ./LabScan-*.deb` |
| Tout Linux | `LabScan-…-linux-x86_64.AppImage` — `chmod +x`, puis lancez-le. Sur **Ubuntu 24.04 ou plus récent**, installez d'abord FUSE 2 : `sudo apt install libfuse2t64` (Ubuntu plus ancien : `libfuse2`) ; le système y bloque aussi le bac à sable Chromium des AppImage : LabScan démarre sans lui et l'indique. **Préférez le .deb** sur ces versions. |

Les installateurs ne sont **pas encore signés**. Windows peut afficher « éditeur inconnu » : cliquez **Informations complémentaires → Exécuter quand même**. Vérifiez le fichier téléchargé avec les sommes SHA256 ci-dessous (`certutil -hashfile <fichier> SHA256` sous Windows, `sha256sum <fichier>` sous Linux).

---

**English.** Live USB camera, white cell differential with per-cell labels and a validated report, calibrated measurements, cell counting, Neubauer viability, confluency, transfection, panorama, EDF, multichannel and reports, fully offline. *Counting assistance, not a diagnostic device.* Installers are unsigned: on Windows click **More info → Run anyway**, and check the file against the SHA256 sums below.
