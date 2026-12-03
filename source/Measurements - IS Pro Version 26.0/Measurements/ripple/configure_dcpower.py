"""Configure and measure the Ripple source and load channels."""

from collections.abc import Sequence
from typing import TypeVar

import nidcpower
from ni_measurement_plugin_sdk_service.session_management import TypedSessionInformation

SessionT = TypeVar("SessionT")


def resolve_pin(
    infos: Sequence[TypedSessionInformation[SessionT]], pin: str
) -> tuple[SessionT, str, str]:
    """Resolve a pin to its unique driver session, device and channel."""
    matches = [
        (info, mapping.channel)
        for info in infos
        for mapping in info.channel_mappings
        if mapping.pin_or_relay_name == pin
    ]
    if len(matches) != 1:
        raise ValueError(f"Pin {pin!r} must map to exactly one instrument channel.")
    info, channel = matches[0]
    device, _, _ = channel.rpartition("/")
    return info.session, device or info.resource_name, channel


def configure_source(
    session: nidcpower.Session,
    channel_name: str,
    voltage_level: float,
    current_limit: float,
    dut_setup_time: float | None = None,
    aperture_time: float | None = None,
) -> None:
    """Configure the source, preserving the original single-point settings."""
    channel = session.channels[channel_name]
    channel.sense = nidcpower.Sense.REMOTE
    channel.source_mode = nidcpower.SourceMode.SINGLE_POINT
    channel.output_function = nidcpower.OutputFunction.DC_VOLTAGE
    channel.voltage_level_autorange = nidcpower.AutoZero.ON.value
    channel.current_limit_autorange = nidcpower.AutoZero.ON.value
    channel.voltage_level = voltage_level
    channel.current_limit = current_limit
    if dut_setup_time is not None and aperture_time is not None:
        channel.source_delay = dut_setup_time
        channel.aperture_time = aperture_time
        channel.measure_when = nidcpower.MeasureWhen.ON_DEMAND
    channel.commit()


def configure_load(
    session: nidcpower.Session,
    channel_name: str,
    current_level: float,
    voltage_limit_range: float,
    dut_setup_time: float,
    aperture_time: float,
) -> None:
    """Configure the load using the original single-point settings."""
    channel = session.channels[channel_name]
    channel.sense = nidcpower.Sense.REMOTE
    channel.source_mode = nidcpower.SourceMode.SINGLE_POINT
    channel.output_function = nidcpower.OutputFunction.DC_CURRENT
    channel.current_level_autorange = nidcpower.AutoZero.ON.value
    channel.current_level = current_level
    channel.voltage_limit_range = voltage_limit_range
    channel.source_delay = dut_setup_time
    channel.aperture_time = aperture_time
    channel.measure_when = nidcpower.MeasureWhen.ON_DEMAND
    channel.commit()


def measure_dcpower(session: nidcpower.Session, channel_name: str) -> tuple[float, float]:
    """Measure voltage and current after the source-complete event."""
    channel = session.channels[channel_name]
    with channel.initiate():
        channel.wait_for_event(event_id=nidcpower.Event.SOURCE_COMPLETE, timeout=5)
        measurement = channel.measure_multiple()[0]
    return measurement.voltage, measurement.current


def reset_channel(session: nidcpower.Session, channel_name: str) -> None:
    """Disable and reset one channel."""
    channel = session.channels[channel_name]
    channel.output_enabled = False
    channel.reset()
