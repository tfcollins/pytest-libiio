"""Runtime compatibility helpers for libiio v0.x and v1.x."""

import iio


def is_libiio_v1() -> bool:
    """Return True if the installed libiio Python bindings are v1.x or newer."""
    version = getattr(iio, "version", None)
    if isinstance(version, tuple) and len(version) >= 1:
        try:
            return int(version[0]) >= 1
        except (TypeError, ValueError):
            pass
    return hasattr(iio, "Attr") and not hasattr(iio, "ChannelAttr")
