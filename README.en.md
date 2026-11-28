# Bitwarden Export Reader

**[Version française](README.md)**

A small app to **open and read a password-protected Bitwarden export** on your own computer, without any Internet connection.

It is useful, for example, if you keep a backup of your passwords and can no longer get into Bitwarden: open the file, type its password, and find your logins, cards, notes, two-step login codes and so on.

- Nothing to install: a single file to double-click (Windows).
- 100% offline: the app never uses the Internet.
- It never changes your file.

> This app is independent. It is not made or endorsed by Bitwarden.

---

## 1. Create the export in Bitwarden

If you already have your `.json` file, skip to step 2.

1. Open Bitwarden. In the web vault, the **Export** page is in the **Tools** or **Settings** menu, depending on the version.
2. File format: **.json (Encrypted)**.
3. Export type: **Password protected**. Choose a password for the file and write it down somewhere safe: without it, nobody can open the file, not even you.
4. Save the file.

If you choose the other type, "Account restricted", only Bitwarden itself, signed in to your account, can open the file. This app cannot read it.

## 2. Download the app (Windows)

1. Go to the **[releases page](../../releases/latest)**.
2. Under "Assets", click the file ending with **`-windows.exe`** to download it.

### "Windows protected your PC"

The first time, Windows may show a blue SmartScreen screen. It appears for apps that Microsoft does not know yet. It does not mean that the file is dangerous.

1. Click **More info**.
2. Click **Run anyway**.

Windows only asks once.

## 3. Use the app

1. Double-click the downloaded file. The window opens after a few seconds.
2. Click **Choose the file…** and select your `.json` export. You can also drag the file onto the window.
3. Type the **file password**, the one chosen when you exported, then click **Open**.
4. Your items are listed by type: logins, notes, cards, identities…
   - Type a few letters in **Search** to find an item. Capital letters and accents do not matter.
   - The **Folder** menu shows only the items of one folder, or your favorites.
   - Click an item to see what it contains.
5. Sensitive information (passwords, card numbers, codes…) is hidden behind dots.
   - **Show** displays it on screen.
   - **Copy** puts it in the clipboard so you can paste it elsewhere, without showing it.
6. The **current code** for two-step login (TOTP) is shown and changes every 30 seconds. It is computed on your computer: if the computer's clock is wrong, the code will be wrong too.
7. Rarely needed information (previous passwords, dates, passkeys…) is under **More details**.
8. When you are done, click **Close the file** or close the window.

The language (English or French) follows your computer's settings. You can change it at the bottom right.

### Save as readable file

The **Save as readable file…** button creates a readable copy of the export, without a password. This copy can be imported back into Bitwarden.

**Warning:** this new file contains **all your passwords in readable form**. Anyone who finds it can read them. Only save it if you really need it, keep it somewhere safe (for example an encrypted USB key) and delete it afterwards. The app reminds you of this before saving.

### The clipboard

What you copy is **automatically removed from the clipboard after 30 seconds**, and also when you close the file or the app. If you copied something else in the meantime, the app leaves it alone. On Windows, what the app copies does not go into the clipboard history (Windows key + V) and is not synced to your other devices.

Limits to know about:

- During those 30 seconds, any program on the computer can read the clipboard.
- Some clipboard manager programs may keep their own copy.
- If the app closes abruptly (crash, power cut), the clipboard is not cleared.

## What an export does not contain

A Bitwarden export never contains:

- **attachments** (files attached to your items);
- items in the **trash**;
- **Sends**;
- your account settings (master password, two-step login…).

An export of your personal vault does not contain the items of your organizations (family, company). Each organization must be exported separately.

## Common error messages

| Message | What to do |
|---|---|
| Wrong password | Use the password chosen **when the file was exported**. It may not be your Bitwarden master password. |
| This export is locked with your Bitwarden account key | The export was made with the "Account restricted" type. Export again and choose "Password protected". |
| This file is not a Bitwarden export | Check that you chose the `.json` file created by Bitwarden. |
| This is a .zip export | Open the .zip (double-click), then choose the `data.json` file inside. |
| The file is damaged | The file was changed or badly copied. Use another copy or export again. |

## Check that the app does not use the Internet

**The simplest way:** turn off the Internet (airplane mode, or unplug the cable). Start the app, open your file and use it normally: everything works, because nothing goes through the Internet.

**While the app is open (Windows):**

1. Open the Start menu, type **Resource Monitor**, and open it.
2. Go to the **Network** tab.
3. `BitwardenExportReader.exe` never appears under "Processes with Network Activity".

**For technical people:**

- The source code is public and uses no network module. An automatic test checks this: [`tests/test_no_network.py`](tests/test_no_network.py).
- When the executable is built, the parts of Qt able to use the network are removed, and [`packaging/check_bundle.py`](packaging/check_bundle.py) checks the result.
- The app does not check for updates and sends no statistics.

## Check the downloaded file (optional)

Each release publishes a `SHA256SUMS.txt` file. To check that the file has not been tampered with, open PowerShell in the file's folder and type:

```powershell
Get-FileHash .\BitwardenExportReader-*-windows.exe
```

On Linux, in a terminal: `sha256sum BitwardenExportReader-*-linux-x86_64.zip`.

The result must match the value in `SHA256SUMS.txt` and on the release page.

## Security and privacy

- Decryption happens entirely on your computer, in memory. No readable copy is written to disk unless you use "Save as readable file".
- The app keeps no log and remembers nothing after it closes, not even the chosen language.
- Encryption follows Bitwarden's official source code. Both ways of protecting the password are supported: PBKDF2-SHA256 and Argon2id.
- Technical limit: Python cannot guarantee that data is wiped from memory. It goes away when the app closes. Close the app when you are done.

## Linux

1. On the **[releases page](../../releases/latest)**, download the file ending with **`-linux-x86_64.zip`**.
2. Extract it, then follow the `README.txt` file inside. In short: in a terminal opened in the extracted folder, type `sh install.sh`.
3. The app appears in the applications menu. To remove it: `sh install.sh --uninstall`.

The archive contains everything needed, including its own Python, and installs without Internet or an administrator password. Keep it next to your export: you can reinstall the app even offline.

### From the source code

With Python 3.11 or newer. Installing downloads the libraries, so it needs Internet:

```bash
git clone https://github.com/smenes/bitwarden-export-reader.git
cd bitwarden-export-reader
sh packaging/linux/install-linux.sh
```

## Add a language

Each language is a plain text file, and no programming is needed. See [Add a language](CONTRIBUTING.md#add-a-language).

## License

[MIT](LICENSE). Bitwarden is a trademark of Bitwarden Inc. This project is not affiliated with or endorsed by Bitwarden.

The Windows executable and the Linux archive contain other free software (Python, Qt and more), each under its own license. To read them: in the app, click **About** at the bottom right, then **View licenses**. They are also in the `LICENSES.txt` file of the Linux archive.
