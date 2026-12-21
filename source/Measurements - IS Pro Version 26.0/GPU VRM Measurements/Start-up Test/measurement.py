"""Start-up Test measurement plug-in.

Powers the DUT with an NI-DCPower SMU and captures its start-up with an NI oscilloscope
(VOUT, PWM, ENABLE, VOUT READY and up to four more channels).

Cursor times are estimated at the configured low and high thresholds. The reported
V1 and V2 are the selected acquired samples; delta V = V2 - V1 and delta t = t2 - t1.
"""

import logging
import math
import pathlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from typing import Iterator

import click
import grpc
import ni_measurement_plugin_sdk_service as nims
import nidcpower
import niscope
from ni.protobuf.types.xydata_pb2 import DoubleXYData

from _helpers import (
    CHANNEL_ROLES,
    HORIZONTAL_DIVISIONS,
    ROLE_NAMES,
    ChannelSettings,
    Coupling,
    SignalRole,
    assign_display_lanes,
    configure_logging,
    configure_scope,
    cursor_xy,
    discover_power_supplies,
    discover_scopes,
    fetch_waveforms,
    find_cursors,
    results_table,
    stack_display_waveforms,
    to_display_xy,
    update_resource_dropdowns,
    verbosity_option,
)

_logger = logging.getLogger(__name__)

script_or_exe = sys.executable if getattr(sys, "frozen", False) else __file__
service_directory = pathlib.Path(script_or_exe).resolve().parent
UI_FILE = service_directory / "Start-up Test.measui"
measurement_service = nims.MeasurementService(
    service_config_path=service_directory / "Start-up Test.serviceconfig",
    ui_file_paths=[UI_FILE],
)

# Filled at start-up from NI MAX. The resource dropdowns select an index into these lists.
_SCOPE_RESOURCES: list[str] = []
_SMU_RESOURCES: list[str] = []
_RESOURCES_FOUND = threading.Event()  # Set when the instrument search has finished.

_SMU_START_DELAY = 0.5  # Seconds the scope is armed before the SMU output starts.
_TRIGGER_TIMEOUT = 30.0  # Seconds.
_MAX_DISPLAY_POINTS = 10000

# Scope input offset of each channel in divisions, same as the previous Startup measurement.
_VERTICAL_POSITIONS = {
    SignalRole.VOUT: 0.318,
    SignalRole.PWM: -1.189,
    SignalRole.ENABLE: 1.559,
    SignalRole.VOUT_READY: -3.228,
}

# measure() argument prefix of each channel tab, in CHANNEL_ROLES order.
_PREFIXES = ("vout", "pwm", "enable", "vout_ready", "channel4", "channel5", "channel6", "channel7")


def _channel_settings(name: str, scope_channel: str, volts_per_division: float):
    """Register the seven settings of one channel tab, in the order of measure()'s arguments."""
    for setting, data_type, default in (
        (f"{name} label", nims.DataType.String, name.upper()),
        (f"{name} scope channel", nims.DataType.String, scope_channel),
        (f"{name} volts per division (V per div)", nims.DataType.Double, volts_per_division),
        (f"{name} display lane", nims.DataType.Int32, 0),
        (f"{name} probe attenuation", nims.DataType.Double, 10.0),
        (f"{name} input impedance (ohm)", nims.DataType.Double, 1.0e6),
    ):
        measurement_service.configuration(setting, data_type, default)
    measurement_service.configuration(f"{name} coupling", nims.DataType.Enum, Coupling.DC, enum_type=Coupling)
    return lambda function: function


def _outputs():
    """Register the outputs, in the order measure() returns them."""
    measurement_service.output("Status", nims.DataType.String)
    measurement_service.output("Results table", nims.DataType.String2DArray)
    for role in CHANNEL_ROLES:
        measurement_service.output(f"{ROLE_NAMES[role]} waveform", nims.DataType.DoubleXYData)
    measurement_service.output("Cursor C1", nims.DataType.DoubleXYData)
    measurement_service.output("Cursor C2", nims.DataType.DoubleXYData)
    for slot in range(len(CHANNEL_ROLES)):
        measurement_service.output(f"Channel {slot} display name", nims.DataType.String)
    measurement_service.output("Time axis limits", nims.DataType.DoubleXYData)
    return lambda function: function


@measurement_service.register_measurement
# Measurement Config tab
@measurement_service.configuration("Nominal output voltage (V)", nims.DataType.Double, 0.88)
@measurement_service.configuration("Vout low threshold (percent)", nims.DataType.Double, 0.0)
@measurement_service.configuration("Vout high threshold (percent)", nims.DataType.Double, 100.0)
# Source Config tab
@measurement_service.configuration("SMU resource selection", nims.DataType.Int32, 0)
@measurement_service.configuration("SMU channel", nims.DataType.String, "0")
@measurement_service.configuration("SMU voltage level (V)", nims.DataType.Double, 12.0)
@measurement_service.configuration("SMU current limit (A)", nims.DataType.Double, 10.0)
# Scope Config tab
@measurement_service.configuration("Scope resource selection", nims.DataType.Int32, 0)
@measurement_service.configuration("Time per division (s per div)", nims.DataType.Double, 5.0e-3)
@measurement_service.configuration("Sample rate (S per s)", nims.DataType.Double, 1.0e7)
@measurement_service.configuration(
    "Trigger source", nims.DataType.Enum, SignalRole.VOUT, enum_type=SignalRole
)
@measurement_service.configuration("Trigger level (V)", nims.DataType.Double, 0.5)
@measurement_service.configuration("Number of channels", nims.DataType.Int32, 4)
# Channel tabs 0-7: name, scope channel, volts per division
@_channel_settings("Vout", "0", 0.625)
@_channel_settings("PWM", "1", 2.5)
@_channel_settings("Enable", "2", 2.5)
@_channel_settings("Vout Ready", "3", 2.5)
@_channel_settings("CHANNEL 4", "4", 0.5)
@_channel_settings("CHANNEL 5", "5", 0.5)
@_channel_settings("CHANNEL 6", "6", 0.5)
@_channel_settings("CHANNEL 7", "7", 0.5)
@_outputs()
def measure(
    nominal_output_voltage: float,
    low_threshold: float,
    high_threshold: float,
    smu_resource_selection: int,
    smu_channel: str,
    smu_voltage_level: float,
    smu_current_limit: float,
    scope_resource_selection: int,
    time_per_division: float,
    sample_rate: float,
    trigger_source: SignalRole,
    trigger_level: float,
    number_of_channels: int,
    vout_label: str, vout_scope_channel: str, vout_volts_per_division: float, vout_display_lane: int,
    vout_probe_attenuation: float, vout_input_impedance: float, vout_coupling: Coupling,
    pwm_label: str, pwm_scope_channel: str, pwm_volts_per_division: float, pwm_display_lane: int,
    pwm_probe_attenuation: float, pwm_input_impedance: float, pwm_coupling: Coupling,
    enable_label: str, enable_scope_channel: str, enable_volts_per_division: float, enable_display_lane: int,
    enable_probe_attenuation: float, enable_input_impedance: float, enable_coupling: Coupling,
    vout_ready_label: str, vout_ready_scope_channel: str, vout_ready_volts_per_division: float,
    vout_ready_display_lane: int, vout_ready_probe_attenuation: float, vout_ready_input_impedance: float,
    vout_ready_coupling: Coupling,
    channel4_label: str, channel4_scope_channel: str, channel4_volts_per_division: float,
    channel4_display_lane: int, channel4_probe_attenuation: float, channel4_input_impedance: float,
    channel4_coupling: Coupling,
    channel5_label: str, channel5_scope_channel: str, channel5_volts_per_division: float,
    channel5_display_lane: int, channel5_probe_attenuation: float, channel5_input_impedance: float,
    channel5_coupling: Coupling,
    channel6_label: str, channel6_scope_channel: str, channel6_volts_per_division: float,
    channel6_display_lane: int, channel6_probe_attenuation: float, channel6_input_impedance: float,
    channel6_coupling: Coupling,
    channel7_label: str, channel7_scope_channel: str, channel7_volts_per_division: float,
    channel7_display_lane: int, channel7_probe_attenuation: float, channel7_input_impedance: float,
    channel7_coupling: Coupling,
):
    """Power the DUT, capture its start-up and place cursors C1 and C2 on VOUT."""
    settings = locals()
    tabs = [
        ChannelSettings(
            role=role,
            label=settings[f"{p}_label"].strip(),
            channel=settings[f"{p}_scope_channel"].strip(),
            volts_per_division=settings[f"{p}_volts_per_division"],
            display_lane=settings[f"{p}_display_lane"],
            probe_attenuation=settings[f"{p}_probe_attenuation"],
            input_impedance=settings[f"{p}_input_impedance"],
            coupling=settings[f"{p}_coupling"],
            vertical_position=_VERTICAL_POSITIONS.get(role, 0.0),
        )
        for p, role in zip(_PREFIXES, CHANNEL_ROLES)
    ]
    display_names = tuple(tab.label for tab in tabs)

    if not (math.isfinite(nominal_output_voltage) and nominal_output_voltage > 0):
        raise ValueError("Nominal Output Voltage must be greater than 0 V.")
    if not low_threshold < high_threshold:
        raise ValueError("Low Threshold (%) must be lower than High Threshold (%).")
    if not 1 <= number_of_channels <= len(tabs):
        raise ValueError("Select Number Of Channels (1-8).")
    if not _RESOURCES_FOUND.is_set():
        yield _progress("Waiting for the instrument search to finish.", display_names)
        _RESOURCES_FOUND.wait()
    if not 0 <= scope_resource_selection < len(_SCOPE_RESOURCES):
        raise ValueError("Select an NI-SCOPE resource. If none is listed, check NI MAX and restart the service.")
    if not 0 <= smu_resource_selection < len(_SMU_RESOURCES):
        raise ValueError("Select an NI-DCPower resource. If none is listed, check NI MAX and restart the service.")
    if time_per_division <= 0 or sample_rate <= 0:
        raise ValueError("Time / Division and Sample Rate must be greater than 0.")

    # The first N channel tabs are displayed. VOUT and the trigger source are always acquired.
    displayed = tabs[:number_of_channels]
    acquired = displayed + [
        tab for tab in tabs[number_of_channels:] if tab.role in (SignalRole.VOUT, trigger_source)
    ]
    scope_channels = [tab.channel for tab in acquired]
    if len(set(scope_channels)) != len(scope_channels):
        raise ValueError(f"Each acquired signal needs its own scope channel (got {scope_channels}).")
    assign_display_lanes(displayed)
    trigger_channel = next(tab.channel for tab in tabs if tab.role == trigger_source)
    scope_resource = _SCOPE_RESOURCES[scope_resource_selection]
    smu_resource = _SMU_RESOURCES[smu_resource_selection]

    cancel = threading.Event()
    measurement_service.context.add_cancel_callback(cancel.set)

    yield _progress(f"Opening NI-DCPower resource {smu_resource}, channel {smu_channel}.", display_names)
    with _configured_supply(smu_resource, smu_channel, smu_voltage_level, smu_current_limit) as supply:
        yield _progress(f"Configuring NI-SCOPE resource {scope_resource}.", display_names)
        with niscope.Session(resource_name=scope_resource) as scope:
            configure_scope(scope, acquired, time_per_division, sample_rate, trigger_channel, trigger_level)
            with scope.initiate():
                yield _progress("Scope armed. Starting SMU output in 500 ms.", display_names)
                if cancel.wait(_SMU_START_DELAY):
                    _abort()
                with supply.initiate():
                    yield _progress("SMU output is ON; waiting for the scope trigger.", display_names)
                    _wait_for_acquisition(scope, cancel)
                    waveforms = fetch_waveforms(scope, acquired, timeout=5.0)
    # Leaving the blocks above turns the SMU output off and closes both instruments.

    result = find_cursors(waveforms[SignalRole.VOUT], nominal_output_voltage, low_threshold, high_threshold)
    y_min, y_max = stack_display_waveforms(displayed, waveforms)
    half_span = HORIZONTAL_DIVISIONS * time_per_division / 2
    time_range = (-half_span, half_span)
    traces = {
        tab.role: to_display_xy(waveforms[tab.role], tab, _MAX_DISPLAY_POINTS, time_range)
        for tab in displayed
    }
    return (
        "Start-up capture and analysis completed successfully.",
        results_table(result),
        *(traces.get(role, DoubleXYData()) for role in CHANNEL_ROLES),
        cursor_xy(result.t1, y_min, y_max, time_range),
        cursor_xy(result.t2, y_min, y_max, time_range),
        *display_names,
        # A transparent plot fixes the full ten-division span despite driver record rounding.
        DoubleXYData(x_data=[-half_span * 1e3, half_span * 1e3], y_data=[y_min, y_min]),
    )


def _progress(status: str, display_names: tuple[str, ...]) -> tuple:
    """Outputs shown while the measurement runs: only the status and the legend names."""
    empty = DoubleXYData()
    return (status, results_table(None), *([empty] * len(CHANNEL_ROLES)), empty, empty, *display_names, empty)


@contextmanager
def _configured_supply(
    resource_name: str, channel_name: str, voltage_level: float, current_limit: float
) -> Iterator[nidcpower.Session]:
    """Configure the SMU as a DC voltage source; its output is always turned off on exit."""
    if current_limit <= 0:
        raise ValueError("SMU current limit must be greater than 0 A.")
    channel_name = channel_name.strip()
    with nidcpower.Session(resource_name=f"{resource_name}/{channel_name}", reset=True) as session:
        try:
            channel = session.channels[channel_name]
            channel.output_function = nidcpower.OutputFunction.DC_VOLTAGE
            channel.voltage_level_autorange = True
            channel.current_limit_autorange = True
            channel.current_limit = current_limit
            channel.voltage_level = voltage_level
            channel.source_delay = 110e-9
            channel.output_enabled = True
            yield session
        finally:
            session.disable()


def _wait_for_acquisition(scope: niscope.Session, cancel: threading.Event) -> None:
    """Wait until the scope has triggered and finished its record."""
    deadline = time.monotonic() + _TRIGGER_TIMEOUT
    while scope.acquisition_status() != niscope.AcquisitionStatus.COMPLETE:
        if cancel.is_set():
            _abort()
        if time.monotonic() > deadline:
            raise TimeoutError(
                f"No trigger within {_TRIGGER_TIMEOUT:g} s. Check the DUT, Trigger Source and Trigger Level."
            )
        time.sleep(0.01)


def _abort() -> None:
    measurement_service.context.abort(grpc.StatusCode.CANCELLED, "Measurement cancelled.")


def _find(kind: str, discover) -> list[str]:
    """Run an instrument search; a failed search leaves the dropdown empty instead of stopping."""
    try:
        return discover()
    except Exception as error:
        _logger.error("%s discovery failed: %s", kind, error)
        return []


def _find_instruments() -> None:
    """Search NI MAX for scopes and SMUs at the same time, then fill the resource dropdowns."""
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            smus = pool.submit(_find, "NI-DCPower", discover_power_supplies)
            scopes = pool.submit(_find, "NI-SCOPE", discover_scopes)
            _SMU_RESOURCES[:] = smus.result()
            smu_names = {name.casefold() for name in _SMU_RESOURCES}
            _SCOPE_RESOURCES[:] = [name for name in scopes.result() if name.casefold() not in smu_names]
        _logger.info("NI-SCOPE resources: %s, NI-DCPower resources: %s", _SCOPE_RESOURCES, _SMU_RESOURCES)
        update_resource_dropdowns(UI_FILE, _SCOPE_RESOURCES, _SMU_RESOURCES)
        _logger.info("Instrument search finished. If the panel was already open, reopen it to refresh the dropdowns.")
    except Exception:
        _logger.exception("Updating the resource dropdowns failed.")
    finally:
        _RESOURCES_FOUND.set()


@click.command
@verbosity_option
def main(verbosity: int) -> None:
    """Host the Start-up Test service."""
    configure_logging(verbosity)
    # Register first so InstrumentStudio connects at once; the slow instrument search runs meanwhile.
    with measurement_service.host_service():
        threading.Thread(target=_find_instruments, daemon=True).start()
        _logger.info("Measurement service is running. Searching for instruments in the background...")
        input("Press enter to close the measurement service.\n")


if __name__ == "__main__":
    main()
