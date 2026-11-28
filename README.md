# Lecteur d'export Bitwarden

**[English version](README.en.md)**

Une petite application pour **ouvrir et lire un export Bitwarden protégé par mot de passe**, directement sur votre ordinateur, sans connexion Internet.

Elle sert par exemple si vous gardez une copie de secours de vos mots de passe et que vous n'avez plus accès à Bitwarden : vous ouvrez le fichier, tapez son mot de passe et retrouvez vos identifiants, cartes, notes, codes de connexion en deux étapes, etc.

- Rien à installer : un seul fichier à double-cliquer (Windows).
- 100 % hors ligne : l'app n'utilise jamais Internet.
- Elle ne modifie jamais votre fichier.

> Cette app est indépendante. Elle n'est ni créée ni approuvée par Bitwarden.

---

## 1. Préparer l'export dans Bitwarden

Si vous avez déjà votre fichier `.json`, passez à l'étape 2.

1. Ouvrez Bitwarden. Dans le coffre web, la page **Export** se trouve dans le menu **Outils** ou **Paramètres**, selon la version.
2. Format de fichier : **.json (Encrypted)**.
3. Type d'exportation : **Protégé par mot de passe**. Choisissez un mot de passe pour le fichier et notez-le en lieu sûr : sans lui, personne ne pourra ouvrir le fichier, pas même vous.
4. Enregistrez le fichier.

Si vous choisissez l'autre type, « Restreint à ce compte », le fichier ne peut être ouvert que par Bitwarden lui-même, connecté à votre compte. Cette app ne peut pas le lire.

## 2. Télécharger l'app (Windows)

1. Allez sur la page des **[versions publiées](../../releases/latest)**.
2. Sous « Assets », cliquez sur le fichier qui se termine par **`-windows.exe`** pour le télécharger.

### Message « Windows a protégé votre ordinateur »

Au premier lancement, Windows peut afficher un écran bleu nommé SmartScreen. Ce message apparaît pour les applications qui ne sont pas encore connues de Microsoft. Il ne veut pas dire que le fichier est dangereux.

1. Cliquez sur **Informations complémentaires**.
2. Cliquez sur **Exécuter quand même**.

Windows ne pose la question qu'une fois.

## 3. Utiliser l'app

1. Double-cliquez sur le fichier téléchargé. La fenêtre s'ouvre après quelques secondes.
2. Cliquez sur **Choisir le fichier…** et sélectionnez votre export `.json`. Vous pouvez aussi faire glisser le fichier sur la fenêtre.
3. Tapez le **mot de passe du fichier**, celui choisi au moment de l'export, puis cliquez sur **Ouvrir**.
4. La liste de vos éléments s'affiche, rangée par type : identifiants, notes, cartes, identités…
   - Tapez quelques lettres dans **Rechercher** pour retrouver un élément. Les majuscules et les accents ne comptent pas.
   - Le menu **Dossier** n'affiche que les éléments d'un dossier ou vos favoris.
   - Cliquez sur un élément pour voir son contenu.
5. Les informations sensibles (mots de passe, numéros de carte, codes…) sont cachées par des points.
   - **Afficher** les montre à l'écran.
   - **Copier** les met dans le presse-papiers pour les coller ailleurs, sans les afficher.
6. Le **code actuel** de connexion en deux étapes (TOTP) s'affiche et change toutes les 30 secondes. Il est calculé sur votre ordinateur : si l'horloge de l'ordinateur n'est pas à l'heure, le code sera faux.
7. Les informations rares (anciens mots de passe, dates, passkeys…) sont rangées sous **Plus de détails**.
8. Quand vous avez terminé, cliquez sur **Fermer le fichier** ou fermez la fenêtre.

La langue (français ou anglais) est choisie selon votre ordinateur. Vous pouvez la changer en bas à droite.

### Enregistrer en clair

Le bouton **Enregistrer en clair…** crée une copie lisible de l'export, sans mot de passe. Cette copie peut être réimportée dans Bitwarden.

**Attention :** ce nouveau fichier contient **tous vos mots de passe en clair**. Toute personne qui le trouve peut les lire. Ne l'enregistrez que si vous en avez vraiment besoin, gardez-le en lieu sûr (par exemple sur une clé USB chiffrée) et supprimez-le ensuite. L'app vous le rappelle avant d'enregistrer.

### Le presse-papiers

Ce que vous copiez est **effacé automatiquement du presse-papiers après 30 secondes**, et aussi quand vous fermez le fichier ou l'app. Si vous avez copié autre chose entre-temps, l'app n'y touche pas. Sous Windows, ce que l'app copie n'entre pas dans l'historique du presse-papiers (touches Windows + V) et n'est pas synchronisé avec vos autres appareils.

Limites à connaître :

- Pendant ces 30 secondes, n'importe quel programme de l'ordinateur peut lire le presse-papiers.
- Certains logiciels de gestion du presse-papiers peuvent garder leur propre copie.
- Si l'app se ferme brutalement (panne, coupure de courant), l'effacement n'a pas lieu.

## Ce que l'export ne contient pas

Un export Bitwarden ne contient jamais :

- les **pièces jointes** (fichiers joints à vos éléments) ;
- les éléments de la **corbeille** ;
- les **Sends** ;
- les réglages de votre compte (mot de passe principal, connexion en deux étapes…).

Un export de votre coffre personnel ne contient pas les éléments de vos organisations (famille, entreprise). Il faut exporter chaque organisation séparément.

## Messages d'erreur fréquents

| Message | Que faire |
|---|---|
| Mot de passe incorrect | Utilisez le mot de passe choisi **au moment de l'export**. Ce n'est pas forcément votre mot de passe principal Bitwarden. |
| Cet export est verrouillé avec la clé de votre compte | L'export a été fait avec le type « Restreint à ce compte ». Refaites l'export en choisissant « Protégé par mot de passe ». |
| Ce fichier n'est pas un export Bitwarden | Vérifiez que vous avez choisi le fichier `.json` créé par Bitwarden. |
| C'est un export .zip | Ouvrez le .zip (double-clic), puis choisissez le fichier `data.json` qu'il contient. |
| Le fichier est endommagé | Le fichier a été modifié ou mal copié. Utilisez une autre copie ou refaites l'export. |

## Vérifier que l'app n'utilise pas Internet

**La façon la plus simple :** coupez Internet (mode avion, ou débranchez le câble). Lancez l'app, ouvrez votre fichier et utilisez-la normalement : tout fonctionne, car rien ne passe par Internet.

**Pendant que l'app est ouverte (Windows) :**

1. Ouvrez le menu Démarrer, tapez **Moniteur de ressources**, puis ouvrez-le.
2. Allez dans l'onglet **Réseau**.
3. `BitwardenExportReader.exe` n'apparaît jamais dans « Processus avec activité réseau ».

**Pour les personnes techniques :**

- Le code source est public et ne contient aucun module réseau. Un test automatique le vérifie : [`tests/test_no_network.py`](tests/test_no_network.py).
- Lors de la construction de l'exécutable, les parties de Qt capables d'utiliser le réseau sont retirées, et [`packaging/check_bundle.py`](packaging/check_bundle.py) vérifie le résultat.
- L'app ne vérifie pas les mises à jour et n'envoie aucune statistique.

## Vérifier le fichier téléchargé (facultatif)

Chaque version publie un fichier `SHA256SUMS.txt`. Pour vérifier que le fichier n'a pas été modifié, ouvrez PowerShell dans le dossier du fichier et tapez :

```powershell
Get-FileHash .\BitwardenExportReader-*-windows.exe
```

Sous Linux, dans un terminal : `sha256sum BitwardenExportReader-*-linux-x86_64.zip`.

Le résultat doit être identique à la valeur indiquée dans `SHA256SUMS.txt` et sur la page de la version.

## Sécurité et confidentialité

- Le déchiffrement se fait entièrement sur votre ordinateur, en mémoire. Aucune copie en clair n'est écrite sur le disque, sauf si vous utilisez « Enregistrer en clair ».
- L'app ne tient aucun journal et ne garde rien après sa fermeture, pas même la langue choisie.
- Le chiffrement suit le code source officiel de Bitwarden. Les deux méthodes de protection du mot de passe sont prises en charge : PBKDF2-SHA256 et Argon2id.
- Limite technique : Python ne permet pas d'effacer de façon garantie les données de la mémoire. Elles disparaissent quand l'app se ferme. Fermez l'app quand vous avez terminé.

## Linux

1. Sur la page des **[versions publiées](../../releases/latest)**, téléchargez le fichier qui se termine par **`-linux-x86_64.zip`**.
2. Décompressez-le, puis suivez le fichier `LISEZMOI.txt` qu'il contient. En bref : dans un terminal ouvert dans le dossier décompressé, tapez `sh install.sh`.
3. L'app apparaît dans le menu des applications. Pour la retirer : `sh install.sh --uninstall`.

L'archive contient tout ce qu'il faut, y compris son propre Python, et s'installe sans Internet ni mot de passe administrateur. Gardez-la à côté de votre export : vous pourrez réinstaller l'app même hors ligne.

### Depuis le code source

Avec Python 3.11 ou plus récent. L'installation télécharge les bibliothèques, il faut donc Internet :

```bash
git clone https://github.com/smenes/bitwarden-export-reader.git
cd bitwarden-export-reader
sh packaging/linux/install-linux.sh
```

## Ajouter une langue

Chaque langue est un simple fichier texte, et il n'y a pas besoin de savoir programmer. Voir [Ajouter une langue](CONTRIBUTING.md#ajouter-une-langue).

## Licence

[MIT](LICENSE). Bitwarden est une marque de Bitwarden Inc. Ce projet n'est ni affilié à Bitwarden, ni approuvé par Bitwarden.

L'exe Windows et l'archive Linux contiennent d'autres logiciels libres (Python, Qt et d'autres), chacun sous sa propre licence. Pour les consulter : dans l'app, bouton **À propos** en bas à droite, puis **Voir les licences**. Ils sont aussi dans le fichier `LICENSES.txt` de l'archive Linux.
