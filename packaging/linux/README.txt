Bitwarden Export Reader - Linux
===============================

Version: @VERSION@

This folder contains everything needed to install the app, even without
Internet. Keep it next to your Bitwarden export.

The app opens a "Password protected" Bitwarden export (.json) and shows
what it contains. It never uses the Internet.


INSTALL
-------

1. Extract the .zip archive (right-click the file, then "Extract Here").
2. Open a terminal. Type  sh  followed by a space, drag the install.sh file
   from the extracted folder into the terminal window, then press Enter.

   Or, in a terminal opened in the extracted folder:

       sh install.sh

3. The app appears in the applications menu: "Bitwarden Export Reader".

No administrator password is needed: it is installed for your account
only, in ~/.local/share/bwreader.


RUN WITHOUT INSTALLING
----------------------

In a terminal opened in the extracted folder:

    ./BitwardenExportReader


UNINSTALL
---------

    sh install.sh --uninstall


GOOD TO KNOW
------------

- The program contains its own Python: it does not depend on the Python
  version installed on the computer.
- It runs on 64-bit Intel or AMD computers (x86_64), with a common Linux
  desktop (GNOME, KDE, etc.).
- Starting takes a few seconds: the program unpacks itself each time.
- The full user guide is in the README.en.md file in this folder.


MIT License. The LICENSES.txt file contains it, along with the licenses
of the components included in the program (Python, Qt, etc.). This app is
independent: it is not made or endorsed by Bitwarden.
