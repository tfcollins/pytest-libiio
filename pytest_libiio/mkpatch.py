import logging
from typing import Any

import iio

from ._compat import is_libiio_v1

logger = logging.getLogger(__name__)

coverage_tracker = None

_IS_V1 = is_libiio_v1()

_CAttr: Any = None
_DAttr: Any = None
_Attr: Any = None
_d_get_id: Any = getattr(iio, "_d_get_id", None)
_d_get_name: Any = getattr(iio, "_d_get_name", None)
_orig_chan_read: Any = None
_orig_chan_write: Any = None
_orig_dev_read: Any = None
_orig_dev_write: Any = None
_orig_attr_read: Any = None
_orig_attr_write: Any = None


def _get_tracker():
    """Return the active coverage tracker, raising if not set."""
    if coverage_tracker is None:
        raise RuntimeError(
            "Coverage tracker is not set. Call set_coverage_tracker first."
        )
    return coverage_tracker


def _record_attr_v1(attr_obj):
    """Record an attribute access on libiio v1 if a coverage tracker is active."""
    tracker = coverage_tracker
    if tracker is None:
        return

    attr_name = attr_obj.name
    parent = getattr(attr_obj, "_parent", None)
    ig = getattr(tracker, "ignore", None)

    channel_cls = getattr(iio, "Channel", ())
    device_cls = tuple(
        c for c in (getattr(iio, "Device", None), getattr(iio, "Trigger", None)) if c
    )
    context_cls = getattr(iio, "Context", ())

    if channel_cls and isinstance(parent, channel_cls):
        channel_name = parent.id
        inout = "output" if parent.output else "input"
        device = getattr(parent, "device", None)
        device_name = device.name if device is not None else None
        if (
            device_name
            and channel_name
            and not (
                ig and ig.attr_ignored(device_name, channel_name, attr_name, inout)
            )
        ):
            ch_map = (
                tracker.channel_attr_reads_writes.get(device_name, {})
                .get(inout, {})
                .get(channel_name, {})
            )
            if attr_name in ch_map:
                ch_map[attr_name] += 1
        logger.debug(
            f"Accessing attribute: {attr_name}, Channel: {channel_name}, Device: {device_name}"
        )
    elif device_cls and isinstance(parent, device_cls):
        device_name = parent.name
        if device_name and not (
            ig and ig.attr_ignored(device_name, None, attr_name, None)
        ):
            dev_map = tracker.device_attr_reads_writes.get(device_name, {})
            track_debug = getattr(tracker, "track_debug_props", False)
            dbg_map = (
                tracker.debug_attr_reads_writes.get(device_name, {})
                if track_debug
                else {}
            )
            in_dev = attr_name in dev_map
            in_dbg = attr_name in dbg_map
            if in_dev and in_dbg:
                debug_attrs = getattr(parent, "debug_attrs", None)
                if (
                    isinstance(debug_attrs, dict)
                    and debug_attrs.get(attr_name) == attr_obj
                ):
                    dbg_map[attr_name] += 1
                else:
                    dev_map[attr_name] += 1
            elif in_dev:
                dev_map[attr_name] += 1
            elif in_dbg:
                dbg_map[attr_name] += 1
        logger.debug(
            f"Accessing attribute: {attr_name}, Channel: None, Device: {device_name}"
        )
    elif context_cls and isinstance(parent, context_cls):
        if (
            getattr(tracker, "track_context_props", False)
            and attr_name in tracker.context_attr_reads_writes
        ):
            tracker.context_attr_reads_writes[attr_name] += 1
        logger.debug(f"Accessing context attribute: {attr_name}")


def _read_v1(self):
    """MP Read method to capture attribute reads on libiio v1."""
    _record_attr_v1(self)
    return _orig_attr_read(self)


def _write_v1(self, value):
    """MP Write method to capture attribute writes on libiio v1."""
    _record_attr_v1(self)
    return _orig_attr_write(self, value)


def _read(self):
    """MP Read method to capture attribute reads"""
    attr_name = self.name
    if hasattr(self, "_channel") and self._channel:
        name_raw = iio._c_get_id(self._channel)
        channel_name = name_raw.decode("ascii") if name_raw is not None else None
        output = iio._c_is_output(self._channel)
        dev_ptr = iio._channel_get_device(self._channel)
        name_raw = iio._d_get_name(dev_ptr)
        device_name = name_raw.decode("ascii") if name_raw is not None else None
    else:
        channel_name = None
        name_raw = _d_get_name(self._device)
        device_name = name_raw.decode("ascii") if name_raw is not None else None

    tracker = _get_tracker()
    ig = getattr(tracker, "ignore", None)
    if channel_name and device_name:
        inout = "output" if output else "input"
        if not (ig and ig.attr_ignored(device_name, channel_name, attr_name, inout)):
            tracker.channel_attr_reads_writes[device_name][inout][channel_name][
                attr_name
            ] += 1
    elif device_name:
        if not (ig and ig.attr_ignored(device_name, None, attr_name, None)):
            tracker.device_attr_reads_writes[device_name][attr_name] += 1
    else:
        tracker.context_attr_reads_writes[attr_name] += 1

    logger.debug(
        f"Reading attribute: {attr_name}, Channel: {channel_name}, Device: {device_name}"
    )
    if channel_name and device_name:
        return _orig_chan_read(self)
    elif device_name:
        return _orig_dev_read(self)
    else:
        raise ValueError("Context properties not supported yet")


def _write(self, value):
    """MP Write method to capture attribute writes"""
    attr_name = self.name
    if hasattr(self, "_channel") and self._channel:
        name_raw = iio._c_get_id(self._channel)
        channel_name = name_raw.decode("ascii") if name_raw is not None else None
        output = iio._c_is_output(self._channel)
        dev_ptr = iio._channel_get_device(self._channel)
        name_raw = iio._d_get_name(dev_ptr)
        device_name = name_raw.decode("ascii") if name_raw is not None else None
    else:
        channel_name = None
        name_raw = _d_get_name(self._device)
        device_name = name_raw.decode("ascii") if name_raw is not None else None

    tracker = _get_tracker()
    ig = getattr(tracker, "ignore", None)
    if channel_name and device_name:
        inout = "output" if output else "input"
        if not (ig and ig.attr_ignored(device_name, channel_name, attr_name, inout)):
            tracker.channel_attr_reads_writes[device_name][inout][channel_name][
                attr_name
            ] += 1
    elif device_name:
        if not (ig and ig.attr_ignored(device_name, None, attr_name, None)):
            tracker.device_attr_reads_writes[device_name][attr_name] += 1
    else:
        tracker.context_attr_reads_writes[attr_name] += 1

    logger.debug(
        f"Writing attribute: {attr_name}, Channel: {channel_name}, Device: {device_name}, Value: {value}"
    )
    if channel_name and device_name:
        _orig_chan_write(self, value)
    elif device_name:
        _orig_dev_write(self, value)
    else:
        raise ValueError("Context properties not supported yet")


if _IS_V1:
    _Attr = iio.Attr
    _orig_attr_read = _Attr._read
    _orig_attr_write = _Attr._write
    setattr(_Attr, "_read", _read_v1)  # noqa: B010
    setattr(_Attr, "_write", _write_v1)  # noqa: B010
else:
    _CAttr = iio.ChannelAttr
    _DAttr = iio.DeviceAttr
    _orig_chan_read = _CAttr._read
    _orig_chan_write = _CAttr._write
    _orig_dev_read = _DAttr._read
    _orig_dev_write = _DAttr._write

    # Monkey-patch ChannelAttr and DeviceAttr to capture reads/writes; setattr
    # is intentional to make the dynamic patching explicit to type checkers.
    setattr(_CAttr, "_read", _read)  # noqa: B010
    setattr(_CAttr, "_write", _write)  # noqa: B010
    setattr(_DAttr, "_read", _read)  # noqa: B010
    setattr(_DAttr, "_write", _write)  # noqa: B010


def set_coverage_tracker(tracker):
    """Set up the coverage tracker for iio attributes."""
    global coverage_tracker

    coverage_tracker = tracker


def reset_coverage_tracker():
    """Reset the coverage tracker."""
    global coverage_tracker
    coverage_tracker = None


def unset_monkey_patch():
    """Unset the monkey patch for iio attributes."""
    global coverage_tracker
    if coverage_tracker:
        coverage_tracker = None

    if _Attr is not None and _orig_attr_read is not None:
        setattr(_Attr, "_read", _orig_attr_read)  # noqa: B010
        setattr(_Attr, "_write", _orig_attr_write)  # noqa: B010
    if _CAttr is not None and _orig_chan_read is not None:
        setattr(_CAttr, "_read", _orig_chan_read)  # noqa: B010
        setattr(_CAttr, "_write", _orig_chan_write)  # noqa: B010
    if _DAttr is not None and _orig_dev_read is not None:
        setattr(_DAttr, "_read", _orig_dev_read)  # noqa: B010
        setattr(_DAttr, "_write", _orig_dev_write)  # noqa: B010


logger.debug("iio.py monkey patch applied")
