"""Entry point used by PyInstaller to build the standalone executable."""

import sys

from bwreader.__main__ import main

sys.exit(main())
