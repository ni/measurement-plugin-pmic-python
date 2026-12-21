"""Helper types and functions for the Start-up Test measurement."""

import logging
import math
import os
import pathlib
import time
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from enum import Enum
from typing import Callable, TypeVar

import click
import niscope
import numpy as np
from ni.protobuf.types import array_pb2
from ni.protobuf.types.xydata_pb2 import DoubleXYData

_logger = logging.getLogger(__name__)

# The scope screen has 10 horizontal and 8 vertical divisions.
HORIZONTAL_DIVISIONS = 10
VERTICAL_DIVISIONS = 8


class SignalRole(Enum):
    """Signals captured by the scope; also the choices of the Trigger Source control."""

    ENABLE = 0
    VOUT = 1
    VOUT_READY = 2
    PWM = 3
    CHANNEL4 = 4
    CHANNEL5 = 5
    CHANNEL6 = 6
    CHANNEL7 = 7


class Coupling(Enum):
    """Scope input coupling."""

    DC = 0
    AC = 1


# Channel tabs 0-7 in the UI, in this order.
CHANNEL_ROLES = (
    SignalRole.VOUT, SignalRole.PWM, SignalRole.ENABLE, SignalRole.VOUT_READY,
    SignalRole.CHANNEL4, SignalRole.CHANNEL5, SignalRole.CHANNEL6, SignalRole.CHANNEL7,
)

# Names used in the UI setting names, e.g. "Vout scope channel" or "PWM waveform".
ROLE_NAMES = {
    SignalRole.VOUT: "Vout",
    SignalRole.PWM: "PWM",
    SignalRole.ENABLE: "Enable",
    SignalRole.VOUT_READY: "Vout Ready",
    SignalRole.CHANNEL4: "CHANNEL 4",
    SignalRole.CHANNEL5: "CHANNEL 5",
    SignalRole.CHANNEL6: "CHANNEL 6",
    SignalRole.CHANNEL7: "CHANNEL 7",
}

_VERTICAL_COUPLING = {Coupling.DC: niscope.VerticalCoupling.DC, Coupling.AC: niscope.VerticalCoupling.AC}


@dataclass
class ChannelSettings:
    """Settings of one channel tab."""

    role: SignalRole
    label: str
    channel: str
    volts_per_division: float
    display_lane: int
    probe_attenuation: float
    input_impedance: float
    coupling: Coupling
    vertical_position: float = 0.0  # Divisions; sets the scope's input offset.
    display_position: float = 0.0  # Divisions; set by stack_display_waveforms.


@dataclass
class Waveform:
    """One captured channel. Time is relative to the scope trigger."""

    time: np.ndarray  # Seconds
    samples: np.ndarray  # Volts


@dataclass
class StartupResult:
    """Cursor times and their selected acquired VOUT samples."""

    t1: float
    t2: float
    v1: float
    v2: float

    @property
    def delta_v(self) -> float:
        return self.v2 - self.v1

    @property
    def delta_t(self) -> float:
        return self.t2 - self.t1


def configure_scope(
    session: niscope.Session,
    channels: list[ChannelSettings],
    time_per_division: float,
    sample_rate: float,
    trigger_channel: str,
    trigger_level: float,
) -> None:
    """Set up the scope channels, record length and a rising-edge trigger."""
    session.channels[""].channel_enabled = False
    for c in channels:
        channel = session.channels[c.channel]
        channel.configure_vertical(
            range=VERTICAL_DIVISIONS * c.volts_per_division,
            coupling=_VERTICAL_COUPLING[c.coupling],
            offset=-c.vertical_position * c.volts_per_division,
            probe_attenuation=c.probe_attenuation,
            enabled=True,
        )
        channel.configure_chan_characteristics(input_impedance=c.input_impedance, max_input_frequency=20.0e6)

    record_time = HORIZONTAL_DIVISIONS * time_per_division
    session.configure_horizontal_timing(
        min_sample_rate=sample_rate,
        min_num_pts=max(2, math.ceil(record_time * sample_rate)),
        ref_position=50.0,  # Trigger in the middle of the record.
        num_records=1,
        enforce_realtime=True,
    )
    session.configure_trigger_edge(
        trigger_source=trigger_channel,
        level=trigger_level,
        trigger_coupling=niscope.TriggerCoupling.DC,
        slope=niscope.TriggerSlope.POSITIVE,
    )
    _logger.info("Scope configured: %.4g S/s, %d points",
                 session.horz_sample_rate, session.horz_record_length)


def fetch_waveforms(
    session: niscope.Session, channels: list[ChannelSettings], timeout: float
) -> dict[SignalRole, Waveform]:
    """Read the captured record of every acquired channel."""
    waveforms = {}
    for c in channels:
        info = session.channels[c.channel].fetch(num_samples=None, timeout=timeout)[0]
        samples = np.asarray(info.samples, dtype=np.float64)
        time = info.relative_initial_x + info.x_increment * np.arange(samples.size)
        waveforms[c.role] = Waveform(time, samples)
    return waveforms


def _crossing_time(time: np.ndarray, samples: np.ndarray, i: int, level: float) -> float:
    """Time where the straight line between samples i and i + 1 passes level."""
    y0, y1 = samples[i], samples[i + 1]
    fraction = 0.0 if y1 == y0 else (level - y0) / (y1 - y0)
    return float(time[i] + fraction * (time[i + 1] - time[i]))


def find_cursors(
    vout: Waveform, nominal_voltage: float, low_percent: float, high_percent: float
) -> StartupResult:
    """Find cursor times and the acquired samples selected for each cursor.

    Cursor times are interpolated at the threshold crossings; the reported voltages
    are the selected acquired samples, which may be at slightly different times.
    If a threshold is not reached, the corresponding fallback sample is reported.
    """
    t, v = vout.time, vout.samples
    v1 = nominal_voltage * low_percent / 100.0
    v2 = nominal_voltage * high_percent / 100.0

    reached = np.flatnonzero(v >= v2)
    if reached.size:
        i2 = int(reached[0])
        t2 = float(t[0]) if i2 == 0 else _crossing_time(t, v, i2 - 1, v2)
    else:
        i2 = int(np.argmax(v))
        t2 = float(t[i2])

    at_or_below = np.flatnonzero(v[:i2 + 1] <= v1)
    if at_or_below.size and at_or_below[-1] < i2:
        i1 = int(at_or_below[-1])
        t1 = _crossing_time(t, v, i1, v1)
    else:
        i1 = int(np.argmin(v[:i2 + 1]))
        t1 = float(t[i1])

    return StartupResult(t1=t1, t2=t2, v1=float(v[i1]), v2=float(v[i2]))


def assign_display_lanes(channels: list[ChannelSettings]) -> None:
    """Give channels set to Automatic (lane 0) the first free lanes, in tab order."""
    taken = set()
    for c in channels:
        if c.display_lane:
            if c.display_lane in taken:
                raise ValueError(f"Display lane {c.display_lane} is selected more than once.")
            taken.add(c.display_lane)
    free = (lane for lane in range(1, 9) if lane not in taken)
    for c in channels:
        if not c.display_lane:
            c.display_lane = next(free)


def stack_display_waveforms(
    channels: list[ChannelSettings], waveforms: dict[SignalRole, Waveform]
) -> tuple[float, float]:
    """Shift each trace into its own lane so traces don't overlap; return the y range."""
    extents = []
    for c in channels:
        samples = waveforms[c.role].samples / c.volts_per_division
        extents.append((c, float(samples.min()), float(samples.max())))
    spacing = max(high - low for _, low, high in extents) + 1.0
    lanes = [c.display_lane for c, _, _ in extents]
    center = (min(lanes) + max(lanes)) / 2
    bottom, top = -VERTICAL_DIVISIONS / 2, VERTICAL_DIVISIONS / 2
    for c, low, high in extents:
        c.display_position = (center - c.display_lane) * spacing - (low + high) / 2
        bottom = min(bottom, low + c.display_position - 0.5)
        top = max(top, high + c.display_position + 0.5)
    return bottom, top


def _decimate_min_max(time: np.ndarray, samples: np.ndarray, max_points: int):
    """Reduce points for the graph, keeping each bucket's minimum and maximum (PWM pulses)."""
    n = samples.size
    if n <= max_points:
        return time, samples
    bucket = math.ceil(n / (max_points // 2))
    buckets = n // bucket
    segments = samples[: buckets * bucket].reshape(buckets, bucket)
    base = np.arange(buckets) * bucket
    index = np.unique(np.concatenate([
        base + segments.argmin(axis=1), base + segments.argmax(axis=1), np.arange(buckets * bucket, n),
    ]))
    return time[index], samples[index]


def to_display_xy(
    waveform: Waveform, settings: ChannelSettings, max_points: int, time_range: tuple[float, float]
) -> DoubleXYData:
    """Graph the selected time window in ms, without changing the acquired waveform."""
    visible = (waveform.time >= time_range[0]) & (waveform.time <= time_range[1])
    t, y = _decimate_min_max(waveform.time[visible], waveform.samples[visible], max_points)
    y = y / settings.volts_per_division + settings.display_position
    return DoubleXYData(x_data=(t * 1e3).tolist(), y_data=y.tolist())


def cursor_xy(
    time_s: float, y_min: float, y_max: float, time_range: tuple[float, float]
) -> DoubleXYData:
    """Draw a vertical cursor only when its time lies within the displayed window."""
    if not time_range[0] <= time_s <= time_range[1]:
        return DoubleXYData()
    x = time_s * 1e3
    return DoubleXYData(x_data=[x, x], y_data=[y_max, y_min])


def format_si(value: float, unit: str) -> str:
    """Format with an SI prefix, e.g. 0.0011906 s -> '1.1906 ms'."""
    if not math.isfinite(value):
        return "--"
    if value == 0:
        return f"0 {unit}"
    prefixes = [(1e9, "G"), (1e6, "M"), (1e3, "k"), (1.0, ""), (1e-3, "m"), (1e-6, "u"), (1e-9, "n")]
    scale, prefix = next(((s, p) for s, p in prefixes if abs(value) >= s), prefixes[-1])
    return f"{value / scale:.5g} {prefix}{unit}"


def results_table(result: StartupResult | None) -> array_pb2.String2DArray:
    """Rows of the Results table: V1, V2, delta V, t1, t2, delta t."""
    nan = math.nan
    r = result or StartupResult(nan, nan, nan, nan)
    rows = [
        ["Measurement", "Value"],
        ["V1", format_si(r.v1, "V")],
        ["V2", format_si(r.v2, "V")],
        ["delta V", format_si(r.delta_v, "V")],
        ["t1", format_si(r.t1, "s")],
        ["t2", format_si(r.t2, "s")],
        ["delta t", format_si(r.delta_t, "s")],
    ]
    return array_pb2.String2DArray(rows=len(rows), columns=2, data=[cell for row in rows for cell in row])


def _discover(expert_filter: Callable[[str], bool]) -> list[str]:
    """Resource names found by the NI MAX discovery experts that pass expert_filter."""
    import nisyscfg

    with nisyscfg.Session(timeout=10) as session:
        experts = [e.expert_name for e in session.get_system_experts() if expert_filter(e.expert_name.lower())]
        if not experts:
            return []
        resources = session.find_hardware(expert_names=",".join(experts))
        try:
            return sorted({resource.name for resource in resources if resource.name})
        finally:
            resources.close()


def discover_scopes() -> list[str]:
    """NI-SCOPE resource names listed in NI MAX."""
    return _discover(lambda name: "scope" in name)


def discover_power_supplies() -> list[str]:
    """NI-DCPower resource names listed in NI MAX."""
    return _discover(lambda name: name.startswith("nidcpower"))


_UI_NAMESPACES = {
    "": "http://www.ni.com/PlatformFramework",
    "core": "http://www.ni.com/ConfigurationBasedSoftware.Core",
    "lv": "http://www.ni.com/Controls.LabVIEW.Design",
    "panel": "http://www.ni.com/PanelCommon",
    "sd": "http://www.ni.com/InstrumentFramework/ScreenDocument",
}


def update_resource_dropdowns(ui_path: pathlib.Path, scopes: list[str], smus: list[str]) -> None:
    """Write the found instruments into the Scope and SMU resource dropdowns of the UI file."""
    for prefix, namespace in _UI_NAMESPACES.items():
        ET.register_namespace(prefix, namespace)
    tree = ET.parse(ui_path)
    for setting, resources, empty_text in (
        ("Scope resource selection", scopes, "No NI-SCOPE resources found"),
        ("SMU resource selection", smus, "No NI-DCPower resources found"),
    ):
        dropdown = next(node for node in tree.iter()
                        if node.get("Channel", "").endswith(f"/Configuration/{setting}"))
        for item in [item for item in dropdown if item.tag.endswith("}RingSelectorInfo")]:
            dropdown.remove(item)
        for index, name in enumerate(resources or [empty_text]):
            ET.SubElement(dropdown, f"{{{_UI_NAMESPACES['lv']}}}RingSelectorInfo", {
                "Id": uuid.uuid4().hex, "DisplayValue": f"[string]{name}", "Value": f"[int]{index}",
                "ValueType": "[Type]Int32", "IsEnabled": f"[bool]{bool(resources)}",
            })
        if int(dropdown.get("Value", "[int]0").removeprefix("[int]")) >= max(1, len(resources)):
            dropdown.set("Value", "[int]0")
    tree.getroot().attrib.pop("Checksum", None)
    ET.indent(tree, space="\t")
    # Write a temporary file and swap it in, so InstrumentStudio never reads a half-written UI.
    temporary = pathlib.Path(ui_path).with_name(pathlib.Path(ui_path).name + ".tmp")
    tree.write(temporary, encoding="utf-8", xml_declaration=True)
    for attempt in range(10):
        try:
            os.replace(temporary, ui_path)
            return
        except PermissionError:  # InstrumentStudio is reading the file; try again shortly.
            if attempt == 9:
                temporary.unlink(missing_ok=True)
                raise
            time.sleep(0.2)


def configure_logging(verbosity: int) -> None:
    """Configure logging for this process."""
    level = logging.DEBUG if verbosity > 1 else logging.INFO if verbosity == 1 else logging.WARNING
    logging.basicConfig(format="%(asctime)s %(levelname)s: %(message)s", level=level)


F = TypeVar("F", bound=Callable)


def verbosity_option(func: F) -> F:
    """Decorator for --verbose command line option."""
    return click.option(
        "-v", "--verbose", "verbosity", count=True,
        help="Enable verbose logging. Repeat to increase verbosity.",
    )(func)
