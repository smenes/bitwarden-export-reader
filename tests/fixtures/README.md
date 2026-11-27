# Fichiers de test (FAUSSES données uniquement)

**Règle absolue : aucun vrai coffre ici.** Tous les fichiers s'appellent `*.fake.json`. Toutes les valeurs sont inventées et contiennent « FAKE ». Le test `test_fixtures_are_fake.py` le vérifie. Un vrai export échoue au test : il ne s'ouvre pas avec les mots de passe publics de [`fixture_passwords.py`](../fixture_passwords.py).

| Dossier | Contenu |
|---|---|
| `source/all-types.fake.json` | Export **non chiffré**, écrit à la main. Il contient les 8 types d'éléments et tous leurs champs. La clé SSH et la passkey ont été générées pour l'occasion et ne servent nulle part. |
| `synthetic/` | Cas limites produits par [`make_synthetic_fixtures.py`](../make_synthetic_fixtures.py) : PBKDF2, Argon2id, organisation, éléments inconnus, fichier altéré, format futur, paramètres hors bornes, export restreint au compte, coffre vide. |
| `real/` | Exports produits **par Bitwarden lui-même** à partir d'un compte de test. Ce sont eux qui prouvent que l'app lit les vrais fichiers. |

## Créer les fichiers de `real/`

À faire une fois, puis à chaque changement de format chez Bitwarden.

1. Crée un **compte Bitwarden gratuit réservé aux tests**, avec une adresse qui ne sert qu'à ça. N'utilise **jamais** ton vrai compte.
2. Dans le coffre web : *Importer des données* (menu *Outils* ou *Paramètres* selon la version). Choisis le format « Bitwarden (json) », puis le fichier `source/all-types.fake.json`.
3. Page *Export*. Format de fichier : `.json (Encrypted)`, type d'exportation : « Protégé par mot de passe ». Mot de passe : `fausses-donnees-pbkdf2`. Enregistre sous `real/bitwarden-pbkdf2.fake.json`.
4. *Paramètres → Sécurité → Clés* : change l'algorithme KDF du **compte** pour Argon2id. Un export utilise toujours le KDF du compte, d'où cette étape. Refais l'export avec le mot de passe `fausses-donnees-argon2id` et enregistre sous `real/bitwarden-argon2id.fake.json`.
5. Facultatif : crée une organisation gratuite de test et importe-y le même fichier. Exporte-la avec le mot de passe `fausses-donnees-organisation` sous `real/bitwarden-organization.fake.json`.
6. Lance `pytest`. Les tests vérifient que chaque fichier s'ouvre et ne contient que des données FAKE.

Si Bitwarden laisse tomber certains champs à l'import, par exemple les types récents encore désactivés, l'export réel fait foi. Ces types restent couverts par `synthetic/`.
