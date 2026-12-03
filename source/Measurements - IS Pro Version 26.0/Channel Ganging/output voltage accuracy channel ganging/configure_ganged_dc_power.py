"""NI-DCPower channel ganging helpers for the Output Voltage Accuracy Channel Ganging measurement.

A ganged group is one master and zero or more slave pins, each resolved to one NI-DCPower
channel. Series ganging divides voltage settings by the number of channels and sums the measured
voltages. Parallel ganging divides current settings and averages the measured voltages.

The sessions are opened and closed by the Measurement Plug-In SDK; nothing here closes a session.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum

import hightime
import nidcpower
from ni_measurement_plugin_sdk_service.session_management import SessionInformation

_logger = logging.getLogger(__name__)

SEQUENCE_TIMEOUT = hightime.timedelta(seconds=10)
FETCH_TIMEOUT = hightime.timedelta(seconds=1)
PXI_4132_MODEL = "NI PXI-4132"


class ShutdownError(RuntimeError):
    """One or more channels could not be fully shut down.

    Every cleanup operation is still attempted on every channel before this is raised.
    """

    def __init__(self, failures: list[str]) -> None:
        """Summarize the failed operations, one entry per channel and operation."""
        super().__init__(
            "Failed to shut down NI-DCPower channels; outputs may still be energized: "
            + "; ".join(failures)
        )
        self.failures = failures


class SystemConfiguration(Enum):
    """How the channels of a ganged group are combined."""

    SERIES = 0
    PARALLEL = 1


class LimitSymmetry(Enum):
    """Whether a compliance limit is symmetric or has separate low and high values."""

    SYMMETRIC = 0
    ASYMMETRIC = 1


class SenseMode(Enum):
    """Local or remote sensing."""

    LOCAL = 0
    REMOTE = 1


_SENSE = {
    SenseMode.LOCAL: nidcpower.Sense.LOCAL,
    SenseMode.REMOTE: nidcpower.Sense.REMOTE,
}
_SYMMETRY = {
    LimitSymmetry.SYMMETRIC: nidcpower.ComplianceLimitSymmetry.SYMMETRIC,
    LimitSymmetry.ASYMMETRIC: nidcpower.ComplianceLimitSymmetry.ASYMMETRIC,
}


@dataclass
class GangedChannel:
    """One NI-DCPower channel of a ganged group, resolved from a pin."""

    session: nidcpower.Session
    device: str
    channel: str

    @property
    def channel_number(self) -> str:
        """The channel number without any device prefix, used for trigger engine names."""
        return self.channel.rpartition("/")[2]


def resolve_pin(session_infos: Sequence[SessionInformation], pin: str) -> GangedChannel:
    """Resolve a pin to its single NI-DCPower session, device and channel."""
    matches = [
        (info, mapping.channel)
        for info in session_infos
        for mapping in info.channel_mappings
        if mapping.pin_or_relay_name == pin
    ]
    if len(matches) != 1:
        raise ValueError(f"Pin {pin!r} must map to exactly one NI-DCPower channel.")
    info, mapped_channel = matches[0]
    device = mapped_channel.rpartition("/")[0]
    resolved = GangedChannel(info.session, device or info.resource_name, mapped_channel)
    _logger.info(
        "Pin %s resolved to device %s channel %s",
        pin,
        resolved.device,
        resolved.channel,
    )
    return resolved


def resolve_pins(
    session_infos: Sequence[SessionInformation], pins: Sequence[str]
) -> list[GangedChannel]:
    """Resolve the master pin first, then the slave pins, ignoring empty pin names."""
    return [resolve_pin(session_infos, pin) for pin in pins if pin]


def validate_distinct_channels(*groups: Sequence[GangedChannel]) -> None:
    """Raise if any physical channel is used more than once across the groups."""
    keys = [(item.device, item.channel_number) for group in groups for item in group]
    if len(set(keys)) != len(keys):
        raise ValueError("Each pin must map to a distinct NI-DCPower channel.")


class GangedSession:
    """Channels of one master (first) and its slaves."""

    def __init__(
        self, config: SystemConfiguration, ganged_channels: list[GangedChannel]
    ) -> None:
        """Wrap resolved channels; the first channel is the master."""
        if not ganged_channels:
            raise ValueError("A ganged group needs at least a master pin.")
        self.config = config
        self.ganged_channels = ganged_channels

    @property
    def channels(self) -> list[nidcpower.Session]:
        """Channel scoped view of every session, master first."""
        return [item.session.channels[item.channel] for item in self.ganged_channels]

    @property
    def master(self) -> GangedChannel:
        """The master channel."""
        return self.ganged_channels[0]

    def _voltage_share(self, value: float) -> float:
        if self.config == SystemConfiguration.SERIES:
            return value / len(self.ganged_channels)
        return value

    def _current_share(self, value: float) -> float:
        if self.config == SystemConfiguration.PARALLEL:
            return value / len(self.ganged_channels)
        return value

    def _combine_voltages(self, voltages: Sequence[float]) -> float:
        if self.config == SystemConfiguration.SERIES:
            return sum(voltages)
        return sum(voltages) / len(voltages)

    def _combine_currents(self, currents: Sequence[float]) -> float:
        if self.config == SystemConfiguration.SERIES:
            return sum(currents) / len(currents)
        return sum(currents)

    def configure_source_mode(self, source_mode: nidcpower.SourceMode) -> None:
        """Set the source mode of every channel."""
        for channel in self.channels:
            channel.source_mode = source_mode

    def configure_sense(self, sense: SenseMode) -> None:
        """Set local or remote sensing of every channel."""
        for channel in self.channels:
            channel.sense = _SENSE[sense]

    def configure_output_function(
        self, output_function: nidcpower.OutputFunction
    ) -> None:
        """Set the output function of every channel."""
        for channel in self.channels:
            channel.output_function = output_function

    def configure_voltage_level(self, voltage_level: float) -> None:
        """Set the voltage level, divided between the channels in series."""
        for channel in self.channels:
            channel.voltage_level_autorange = True
            channel.voltage_level = self._voltage_share(voltage_level)

    def configure_current_limit(
        self, low: float, high: float, symmetry: LimitSymmetry
    ) -> None:
        """Set the current limit, divided between the channels in parallel."""
        for channel in self.channels:
            channel.current_limit_autorange = True
            channel.compliance_limit_symmetry = _SYMMETRY[symmetry]
            if symmetry == LimitSymmetry.SYMMETRIC:
                channel.current_limit = self._current_share(high)
            else:
                channel.current_limit_high = self._current_share(high)
                channel.current_limit_low = self._current_share(low)

    def configure_voltage_limit_range(self, voltage_limit_range: float) -> None:
        """Set the voltage limit range, divided between the channels in series."""
        for channel in self.channels:
            channel.voltage_limit_range = self._voltage_share(voltage_limit_range)

    def configure_current_level(self, current_level: float) -> None:
        """Set the current level, divided between the channels in parallel."""
        for channel in self.channels:
            channel.current_level_autorange = True
            channel.current_level = self._current_share(current_level)

    def configure_timing(self, source_delay: float, aperture_time: float) -> None:
        """Set the source delay and the aperture time of every channel."""
        for channel in self.channels:
            channel.source_delay = hightime.timedelta(seconds=source_delay)
            channel.aperture_time = aperture_time

    def configure_record_length(self, sample_count: int) -> None:
        """Acquire a finite record of `sample_count` measurements on every channel."""
        for channel in self.channels:
            channel.measure_record_length_is_finite = True
            channel.measure_record_length = sample_count

    def set_output_enabled(self, enabled: bool) -> None:
        """Enable or disable the output of every channel."""
        for channel in self.channels:
            channel.output_enabled = enabled

    def set_output_connected(self, connected: bool) -> None:
        """Connect or disconnect the output relay of every channel."""
        for channel in self.channels:
            channel.output_connected = connected

    def commit(self) -> None:
        """Commit every channel."""
        for channel in self.channels:
            channel.commit()

    def initiate(self) -> None:
        """Initiate the slaves first and the master last."""
        for channel in reversed(self.channels):
            channel.initiate()

    def wait_for_event(
        self, event: nidcpower.Event, timeout: hightime.timedelta = SEQUENCE_TIMEOUT
    ) -> None:
        """Wait for an event on every channel."""
        for channel in self.channels:
            channel.wait_for_event(event, timeout)

    def abort(self) -> None:
        """Abort every channel."""
        for channel in self.channels:
            channel.abort()

    def shutdown(self) -> None:
        """Abort, disable, disconnect and reset every channel.

        Every operation is attempted on every channel even if others fail. Failures are logged
        and then reported together as a ShutdownError so callers never mistake a failed
        shutdown for a successful power off.
        """
        failures: list[str] = []
        for ganged_channel, channel in zip(self.ganged_channels, self.channels):
            for operation, action in (
                ("abort", lambda: channel.abort()),
                ("disable", lambda: setattr(channel, "output_enabled", False)),
                ("disconnect", lambda: setattr(channel, "output_connected", False)),
                ("reset", lambda: channel.reset()),
            ):
                try:
                    action()
                except nidcpower.Error as error:
                    _logger.warning(
                        "Failed to %s channel %s",
                        operation,
                        ganged_channel.channel,
                        exc_info=True,
                    )
                    failures.append(f"{operation} {ganged_channel.channel}: {error}")
        if failures:
            raise ShutdownError(failures)

    def configure_triggers(self, measure_when: nidcpower.MeasureWhen) -> None:
        """Set Measure When on the master and start the slaves' measurements from the master."""
        master_channel, *slave_channels = self.channels
        master_event_terminal = build_terminal_name(self.master, "SourceCompleteEvent")
        master_channel.measure_when = measure_when
        master_channel.commit()
        for channel in slave_channels:
            channel.source_trigger_type = nidcpower.TriggerType.NONE
            channel.measure_trigger_type = nidcpower.TriggerType.DIGITAL_EDGE
            channel.digital_edge_measure_trigger_input_terminal = master_event_terminal
            channel.measure_when = nidcpower.MeasureWhen.ON_MEASURE_TRIGGER
            channel.commit()

    @property
    def sample_interval(self) -> timedelta:
        """Time between the samples of a measurement record, as reported by the master."""
        return self.channels[0].measure_record_delta_time

    def fetch_measurement(
        self, timeout: hightime.timedelta = FETCH_TIMEOUT
    ) -> tuple[float, float]:
        """Fetch one measurement of every channel and combine the voltages and the currents."""
        measurements = [
            channel.fetch_multiple(1, timeout)[0] for channel in self.channels
        ]
        return (
            self._combine_voltages([item.voltage for item in measurements]),
            self._combine_currents([item.current for item in measurements]),
        )

    def fetch_voltages(self, sample_count: int, timeout: float) -> list[float]:
        """Fetch `sample_count` voltages from every channel and combine each sample."""
        records = [
            [
                item.voltage
                for item in channel.fetch_multiple(
                    sample_count, hightime.timedelta(seconds=timeout)
                )
            ]
            for channel in self.channels
        ]
        if any(len(record) != sample_count for record in records):
            raise RuntimeError("NI-DCPower returned an incomplete measurement record.")
        return [self._combine_voltages(samples) for samples in zip(*records)]


def build_terminal_name(ganged_channel: GangedChannel, local_terminal_name: str) -> str:
    """Return the fully qualified name of a trigger terminal of the channel's device."""
    if ganged_channel.session.instrument_model == PXI_4132_MODEL:
        return f"/{ganged_channel.device}/{local_terminal_name}"
    return build_trigger_terminal(
        ganged_channel.device, ganged_channel.channel_number, local_terminal_name
    )


def build_trigger_terminal(device: str, channel: str, trigger_or_event: str) -> str:
    """Return the terminal name of a trigger or event of the device's engine."""
    return f"/{device}/Engine{channel}/{trigger_or_event}"
