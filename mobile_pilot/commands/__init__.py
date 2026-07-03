"""移动调试相关子命令 (package-private modules)。

每个子模块负责一组相关命令; ``cli.py`` 会按需 import 并注册。
"""

from . import doctor  # noqa: F401
from . import device  # noqa: F401
from . import session_cmds  # noqa: F401
from . import interact  # noqa: F401
from . import app  # noqa: F401
from . import shell  # noqa: F401
from . import inspector  # noqa: F401
