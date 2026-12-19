from importlib.metadata import PackageNotFoundError, version

from .common import (
    API_BASE_URL,
    CNStatsError,
    DB_CODES,
    clear_tree_cache,
    close_sessions,
    easyquery,
    get_session,
    query_es_data,
    query_indicators,
    query_tree,
)
from .regcode import get_reg, normalize_regcode
from .stats import normalize_dates, stats
from .zbcode import get_indicators, get_tree, search

try:
    __version__ = version("cn-stats")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = [
    "API_BASE_URL",
    "CNStatsError",
    "DB_CODES",
    "__version__",
    "clear_tree_cache",
    "close_sessions",
    "easyquery",
    "get_indicators",
    "get_reg",
    "get_session",
    "get_tree",
    "normalize_dates",
    "normalize_regcode",
    "query_es_data",
    "query_indicators",
    "query_tree",
    "search",
    "stats",
]
