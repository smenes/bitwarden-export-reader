# Contribuer · Contributing

[Français](#ajouter-une-langue) · [English](#add-a-language)

---

## Ajouter une langue

Inutile de savoir programmer : chaque langue est **un seul fichier texte**. On n'a pas à toucher au code.

1. Sur GitHub, ouvrez le dossier [`src/bwreader/locales/`](src/bwreader/locales/).
2. Ouvrez [`en.json`](src/bwreader/locales/en.json) (l'anglais, la langue de référence) et copiez tout son contenu.
3. Créez un nouveau fichier dans le même dossier, nommé avec le code de votre langue : `de.json` pour l'allemand, `es.json` pour l'espagnol, `pt_BR.json` pour le portugais du Brésil… Collez-y le contenu.
4. Traduisez **seulement le texte à droite** de chaque ligne. Exemple :

   ```json
   "open.open_button": "Open",
   ```
   devient en allemand :
   ```json
   "open.open_button": "Öffnen",
   ```

5. Règles à respecter :
   - Ne modifiez pas le texte à gauche (la « clé »).
   - Gardez tels quels les mots entre accolades, comme `{name}`, `{count}` ou `{seconds}` : l'app les remplace par une valeur. Vous pouvez les déplacer dans la phrase.
   - `"language.name"` contient le nom de la langue, écrit dans cette langue (`"Deutsch"`, `"Español"`). Il apparaît dans le sélecteur de langue.
   - `"format.datetime"` donne le format des dates. Par exemple `%d.%m.%Y %H:%M` affiche `15.01.2026 10:30`.
   - Une ligne pas encore traduite peut être supprimée ou laissée vide : l'app affiche alors l'anglais.
   - Écrivez pour des personnes qui ne sont pas à l'aise avec l'informatique : des mots de tous les jours, sans jargon.
6. Proposez votre fichier avec une **pull request**. GitHub le propose automatiquement quand vous créez un fichier dans un dépôt qui ne vous appartient pas. Les tests automatiques vérifient que le fichier est valide.

Pour corriger une traduction existante, modifiez simplement le fichier de la langue et proposez une pull request.

Les mises à jour de l'app peuvent ajouter de nouvelles lignes dans `en.json`. Tant qu'elles ne sont pas traduites, ces textes s'affichent en anglais.

---

## Add a language

No programming needed: each language is **one text file**, and no code has to change.

1. On GitHub, open the folder [`src/bwreader/locales/`](src/bwreader/locales/).
2. Open [`en.json`](src/bwreader/locales/en.json) (English, the reference language) and copy all of its content.
3. Create a new file in the same folder, named after your language code: `de.json` for German, `es.json` for Spanish, `pt_BR.json` for Brazilian Portuguese… Paste the content into it.
4. Translate **only the text on the right** of each line. For example:

   ```json
   "open.open_button": "Open",
   ```
   becomes, in German:
   ```json
   "open.open_button": "Öffnen",
   ```

5. Rules:
   - Do not change the text on the left (the "key").
   - Keep words in braces such as `{name}`, `{count}` or `{seconds}` exactly as they are: the app replaces them with a value. You may move them within the sentence.
   - `"language.name"` is the name of the language, written in that language (`"Deutsch"`, `"Español"`). It appears in the language selector.
   - `"format.datetime"` sets how dates look. For example `%d.%m.%Y %H:%M` shows `15.01.2026 10:30`.
   - A line you have not translated yet can be removed or left empty: the app then shows English.
   - Write for people who are not comfortable with computers: everyday words, no jargon.
6. Submit your file as a **pull request**. GitHub offers this automatically when you create a file in a repository that is not yours. Automatic tests check that the file is valid.

To fix an existing translation, edit that language's file and open a pull request.

App updates may add new lines to `en.json`. Until they are translated, those texts appear in English.

---

## Développement · Development

```bash
python -m venv .venv
.venv/bin/pip install --require-hashes -r requirements.txt -r requirements-dev.txt
.venv/bin/pip install --no-deps -e .      # makes "python -m bwreader" work
git config core.hooksPath scripts/hooks   # refuse any Bitwarden export in a commit
.venv/bin/pytest
.venv/bin/python -m bwreader
```

- **Never** use a real vault for testing: see [`tests/fixtures/README.md`](tests/fixtures/README.md).
- `BWREADER_DEBUG=1` prints error tracebacks to the terminal (never to a file).
- Code style: `ruff check src tests packaging` and `ruff format src tests packaging`.
- Supporting a new Bitwarden field: add it to [`schema.py`](src/bwreader/schema.py) and add its label to the locale files.

### Build the standalone program · Construire le programme autonome

```bash
.venv/bin/pyinstaller --clean --noconfirm packaging/bwreader.spec
.venv/bin/python packaging/check_bundle.py dist/BitwardenExportReader*   # nothing network-related
.venv/bin/python packaging/linux/make_zip.py dist/BitwardenExportReader v0.0.0 dist/   # Linux .zip
```

This writes the program and `LICENSES.txt` to `dist/`. [`packaging/third_party_licenses.py`](packaging/third_party_licenses.py) lists everything bundled with its license, and the build **stops** if a bundled library has no license it can identify. [`packaging/licenses/`](packaging/licenses) holds the license texts that the Python wheels do not ship (Qt's LGPL-3.0, ICU).

**Using another version of Qt** (as the LGPL allows): install the version of PySide6-Essentials you want in the virtual environment (for example `.venv/bin/pip install --no-deps PySide6-Essentials==<version> shiboken6==<version>`, or your own build of it), then build again with the command above.
