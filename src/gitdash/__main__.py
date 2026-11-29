"""支持 ``python -m gitdash`` 直接运行。"""

import sys

from gitdash.cli import main

if __name__ == "__main__":
    sys.exit(main())
