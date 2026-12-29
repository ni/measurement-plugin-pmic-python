"""Startup Rise Time Test measurement plug-in.

Powers the DUT with an NI-DCPower SMU and captures its start-up with an NI oscilloscope
(VOUT, PWM, ENABLE and VOUT READY).

Cursor times are estimated at the configured low and high thresholds. The reported
V1 and V2 are the selected acquired samples; delta V = V2 - V1 and delta t = t2 - t1.
"""

import logging
import math
import pathlib
import sys
import threading
import time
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
    fetch_waveforms,
    find_cursors,
    results_table,
    stack_display_waveforms,
    to_display_xy,
    verbosity_option,
)

_logger = logging.getLogger(__name__)

script_or_exe = sys.executable if getattr(sys, "frozen", False) else __file__
service_directory = pathlib.Path(script_or_exe).resolve().parent
UI_FILE = service_directory / "Startup Rise Time Test.measui"
measurement_service = nims.MeasurementService(
    service_config_path=service_directory / "Startup Rise Time Test.serviceconfig",
    ui_file_paths=[UI_FILE],
)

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
_PREFIXES = ("vout", "pwm", "enable", "vout_ready")


def _channel_settings(name: str, scope_channel: str, volts_per_division: float):
    """Register the seven settings of one channel tab, in the order of measure()'s arguments."""
    measurement_service.configuration(f"{name} label", nims.DataType.String, name.upper())
    measurement_service.configuration(
        f"{name} scope channel", nims.DataType.IOResource,
        f"NISCOPE1/{scope_channel}" if scope_channel else "",
        instrument_type=nims.session_management.INSTRUMENT_TYPE_NI_SCOPE,
    )
    for setting, data_type, default in (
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
@measurement_service.configuration(
    "SMU resource selection", nims.DataType.IOResource, "NISMU1",
    instrument_type=nims.session_management.INSTRUMENT_TYPE_NI_DCPOWER,
)
@measurement_service.configuration("SMU voltage level (V)", nims.DataType.Double, 12.0)
@measurement_service.configuration("SMU current limit (A)", nims.DataType.Double, 10.0)
# Scope Config tab
@measurement_service.configuration("Time per division (s per div)", nims.DataType.Double, 5.0e-3)
@measurement_service.configuration("Sample rate (S per s)", nims.DataType.Double, 1.0e7)
@measurement_service.configuration(
    "Trigger source", nims.DataType.Enum, SignalRole.VOUT, enum_type=SignalRole
)
@measurement_service.configuration("Trigger level (V)", nims.DataType.Double, 0.5)
@measurement_service.configuration("Number of channels", nims.DataType.Int32, 4)
# Channel tabs 0-3: name, scope channel, volts per division
@_channel_settings("Vout", "0", 0.625)
@_channel_settings("PWM", "1", 2.5)
@_channel_settings("Enable", "2", 2.5)
@_channel_settings("Vout Ready", "3", 2.5)
@_outputs()
def measure(
    nominal_output_voltage: float,
    low_threshold: float,
    high_threshold: float,
    smu_resource_selection: str,
    smu_voltage_level: float,
    smu_current_limit: float,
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
    if not (math.isfinite(nominal_output_voltage) and nominal_output_voltage > 0):
        raise ValueError("Nominal Output Voltage must be greater than 0 V.")
    if not low_threshold < high_threshold:
        raise ValueError("Low Threshold (%) must be lower than High Threshold (%).")
    if not 1 <= number_of_channels <= len(tabs):
        raise ValueError("Select Number Of Channels (1-4).")
    smu_resource_selection = smu_resource_selection.strip()
    if not smu_resource_selection:
        raise ValueError("Select an NI-DCPower resource.")
    if time_per_division <= 0 or sample_rate <= 0:
        raise ValueError("Time / Division and Sample Rate must be greater than 0.")

    display_names = tuple(
        tab.label if index < number_of_channels else "" for index, tab in enumerate(tabs)
    )
    # The first N channel tabs are displayed. VOUT and the trigger source are always acquired.
    displayed = tabs[:number_of_channels]
    acquired = displayed + [
        tab for tab in tabs[number_of_channels:] if tab.role in (SignalRole.VOUT, trigger_source)
    ]
    scope_resources = [tab.channel for tab in acquired]
    if any(not resource for resource in scope_resources):
        raise ValueError("Select an NI-SCOPE resource for each acquired signal.")
    if len(set(scope_resources)) != len(scope_resources):
        raise ValueError(f"Each acquired signal needs its own scope channel (got {scope_resources}).")
    assign_display_lanes(displayed)
    cancel = threading.Event()
    measurement_service.context.add_cancel_callback(cancel.set)

    yield _progress("Reserving the selected SMU and oscilloscope.", display_names)
    with measurement_service.context.reserve_sessions([smu_resource_selection, *scope_resources]) as reservation:
        with (
            reservation.initialize_nidcpower_sessions(),
            reservation.initialize_niscope_sessions(),
        ):
            smu_connection = reservation.get_nidcpower_connection(smu_resource_selection)
            if not smu_connection.channel_name:
                raise ValueError("Select an NI-DCPower resource that maps to one supply channel.")
            connections = [
                reservation.get_niscope_connection(resource) for resource in scope_resources
            ]
            scope = connections[0].session
            if any(connection.session is not scope for connection in connections):
                raise ValueError("All acquired channels must use the same oscilloscope as Vout.")
            if any(not connection.channel_name for connection in connections):
                raise ValueError("Each acquired signal must map to a scope channel.")
            scope_channels = [connection.channel_name for connection in connections]
            if len(set(scope_channels)) != len(scope_channels):
                raise ValueError("Each acquired signal must map to a different scope channel.")
            for tab, channel in zip(acquired, scope_channels):
                tab.channel = channel
            trigger_channel = next(tab.channel for tab in acquired if tab.role == trigger_source)
            supply = smu_connection.session
            yield _progress(f"Configuring NI-SCOPE resource {scope_resources[0]}.", display_names)
            with _configured_supply(supply, smu_connection.channel_name, smu_voltage_level, smu_current_limit):
                configure_scope(scope, acquired, time_per_division, sample_rate, trigger_channel, trigger_level)
                with scope.initiate():
                    yield _progress("Scope armed. Starting SMU output in 500 ms.", display_names)
                    if cancel.wait(_SMU_START_DELAY):
                        _abort()
                    with supply.channels[smu_connection.channel_name].initiate():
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
    session: nidcpower.Session, channel_name: str, voltage_level: float, current_limit: float
) -> Iterator[None]:
    """Configure the SMU as a DC voltage source; its output is always turned off on exit."""
    if current_limit <= 0:
        raise ValueError("SMU current limit must be greater than 0 A.")
    channel = session.channels[channel_name]
    try:
        channel.reset()
        channel.output_function = nidcpower.OutputFunction.DC_VOLTAGE
        channel.voltage_level_autorange = True
        channel.current_limit_autorange = True
        channel.current_limit = current_limit
        channel.voltage_level = voltage_level
        channel.source_delay = 110e-9
        channel.output_enabled = True
        yield
    finally:
        channel.reset()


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


@click.command
@verbosity_option
def main(verbosity: int) -> None:
    """Host the Startup Rise Time Test service."""
    configure_logging(verbosity)
    with measurement_service.host_service():
        _logger.info("Measurement service is running.")
        input("Press enter to close the measurement service.\n")


if __name__ == "__main__":
    main()
