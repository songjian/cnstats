from importlib.metadata import PackageNotFoundError, version

from .common import CNStatsError, easyquery
from .regcode import get_reg
from .stats import stats
from .zbcode import get_tree

try:
    __version__ = version("cn-stats")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = [
    "CNStatsError",
    "__version__",
    "easyquery",
    "get_reg",
    "get_tree",
    "stats",
]
