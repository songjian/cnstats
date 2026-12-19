from importlib.metadata import PackageNotFoundError, version

from .aliases import ALIASES, list_aliases, resolve_alias
from .common import (
    API_BASE_URL,
    DB_CODES,
    CNStatsError,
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
    "ALIASES",
    "API_BASE_URL",
    "DB_CODES",
    "CNStatsError",
    "__version__",
    "clear_tree_cache",
    "close_sessions",
    "easyquery",
    "get_indicators",
    "get_reg",
    "get_session",
    "get_tree",
    "list_aliases",
    "normalize_dates",
    "normalize_regcode",
    "query_es_data",
    "query_indicators",
    "query_tree",
    "resolve_alias",
    "search",
    "stats",
]
