"""PMIC Output Voltage Accuracy measurement with ganged power supplies and electronic loads."""

import contextlib
import logging
import math
import pathlib
import sys
from collections.abc import Generator
from enum import Enum

import click
import hightime
import ni_measurement_plugin_sdk_service as nims
import nidcpower
from configure_ganged_dc_power import (
    GangedSession,
    LimitSymmetry,
    resolve_pins,
    SenseMode,
    ShutdownError,
    SystemConfiguration,
    validate_distinct_channels,
)
from ni.protobuf.types.xydata_pb2 import DoubleXYData
from ni_measurement_plugin_sdk_service.session_management import (
    INSTRUMENT_TYPE_NI_DCPOWER,
)

FETCH_MARGIN = 10.0
UPDATE_INTERVAL = 0.1

script_or_exe = sys.executable if getattr(sys, "frozen", False) else __file__
service_directory = pathlib.Path(script_or_exe).resolve().parent
measurement_service = nims.MeasurementService(
    service_config_path=service_directory / "OutputVoltageAccuracy_ChannelGanging.serviceconfig",
    ui_file_paths=[service_directory / "OutputVoltageAccuracy_ChannelGanging.measui"],
)

MeasurementResult = tuple[DoubleXYData, float, float, float, str]


class ModeOfOperation(Enum):
    """Mode of operation of the measurement."""

    Power_on_dut = 0
    Perform_measurement = 1
    Power_off_dut = 2


def _validate_measurement_settings(
    dut_setup_time: float,
    aperture_time: float,
    measurement_duration: float,
    nominal: float,
) -> None:
    """Reject settings that cannot produce a measurement."""
    settings = (dut_setup_time, aperture_time, measurement_duration, nominal)
    if not all(math.isfinite(value) for value in settings):
        raise ValueError("The measurement settings must be finite.")
    if dut_setup_time < 0:
        raise ValueError("The DUT setup time must not be negative.")
    if aperture_time <= 0 or measurement_duration <= 0:
        raise ValueError("The aperture time and the measurement duration must be positive.")
    if nominal == 0:
        raise ValueError("The nominal output voltage must not be zero.")


def _shut_down_outputs(load: GangedSession, source: GangedSession) -> None:
    """Shut down the load, then the source.

    Both groups are always shut down. If any channel fails, a ShutdownError listing every
    failure is raised afterwards.
    """
    failures: list[str] = []
    for group in (load, source):
        try:
            group.shutdown()
        except ShutdownError as error:
            failures.extend(error.failures)
    if failures:
        raise ShutdownError(failures)


def _configure_and_settle_source(
    source: GangedSession,
    voltage_level: float,
    current_limit: float,
    dut_setup_time: float,
    aperture_time: float,
) -> None:
    """Enable the source output at the voltage level and wait for the DUT setup time."""
    source.configure_source_mode(nidcpower.SourceMode.SINGLE_POINT)
    source.configure_sense(SenseMode.REMOTE)
    source.configure_output_function(nidcpower.OutputFunction.DC_VOLTAGE)
    source.configure_voltage_level(voltage_level)
    source.configure_current_limit(0.0, current_limit, LimitSymmetry.SYMMETRIC)
    source.configure_timing(dut_setup_time, aperture_time)
    source.set_output_enabled(True)
    source.configure_triggers(nidcpower.MeasureWhen.AUTOMATICALLY_AFTER_SOURCE_COMPLETE)
    source.commit()
    source.initiate()
    source.wait_for_event(
        nidcpower.Event.SOURCE_COMPLETE,
        hightime.timedelta(seconds=dut_setup_time + aperture_time + FETCH_MARGIN),
    )


def _configure_and_start_load_acquisition(
    load: GangedSession,
    current_level: float,
    voltage_limit_range: float,
    dut_setup_time: float,
    aperture_time: float,
    measurement_duration: float,
) -> tuple[int, float]:
    """Configure the load to acquire a finite voltage record and initiate it."""
    load.configure_source_mode(nidcpower.SourceMode.SINGLE_POINT)
    load.configure_sense(SenseMode.REMOTE)
    load.configure_output_function(nidcpower.OutputFunction.DC_CURRENT)
    load.configure_current_level(current_level)
    load.configure_voltage_limit_range(voltage_limit_range)
    load.configure_timing(dut_setup_time, aperture_time)
    load.set_output_enabled(True)
    load.configure_triggers(nidcpower.MeasureWhen.AUTOMATICALLY_AFTER_SOURCE_COMPLETE)
    load.configure_record_length(max(2, int(measurement_duration / aperture_time) + 1))
    load.commit()
    sample_interval = load.sample_interval.total_seconds()
    if not math.isfinite(sample_interval) or sample_interval <= 0:
        raise ValueError("The measurement sample interval must be positive.")
    sample_count = int(measurement_duration / sample_interval) + 1
    load.configure_record_length(sample_count)
    load.commit()
    load.initiate()
    return sample_count, sample_interval


@measurement_service.register_measurement
# On-Off feature
@measurement_service.configuration(
    "Mode of operation",
    nims.DataType.Enum,
    ModeOfOperation.Perform_measurement,
    enum_type=ModeOfOperation,
)
# Instrument pins
@measurement_service.configuration(
    "Source master resource name",
    nims.DataType.IOResource,
    "",
    instrument_type=INSTRUMENT_TYPE_NI_DCPOWER,
)
@measurement_service.configuration(
    "Load master resource name",
    nims.DataType.IOResource,
    "",
    instrument_type=INSTRUMENT_TYPE_NI_DCPOWER,
)
@measurement_service.configuration(
    "Source slave resource names",
    nims.DataType.IOResourceArray1D,
    [],
    instrument_type=INSTRUMENT_TYPE_NI_DCPOWER,
)
@measurement_service.configuration(
    "Load slave resource names",
    nims.DataType.IOResourceArray1D,
    [],
    instrument_type=INSTRUMENT_TYPE_NI_DCPOWER,
)
# Defaults are chosen for the LTM4650 (DC2378A-A) in the parallel setup: VIN 4.5 V to 15 V
# (16 V absolute maximum), VOUT 0.6 V to 1.8 V, 25 A per output. Defaults stay inside those
# limits and use a low load so a first run with default values is safe.
# Source settings
@measurement_service.configuration(
    "Source system configuration",
    nims.DataType.Enum,
    SystemConfiguration.PARALLEL,
    enum_type=SystemConfiguration,
)
@measurement_service.configuration("Source voltage level (V)", nims.DataType.Float, 6.0)
@measurement_service.configuration("Source current limit (A)", nims.DataType.Float, 10.0)
# Load settings
@measurement_service.configuration(
    "Load system configuration",
    nims.DataType.Enum,
    SystemConfiguration.PARALLEL,
    enum_type=SystemConfiguration,
)
@measurement_service.configuration("Load current level (A)", nims.DataType.Float, 1.0)
@measurement_service.configuration("Load voltage limit range (V)", nims.DataType.Float, 2.0)
# Measurement settings
@measurement_service.configuration("Dut setup time (s)", nims.DataType.Float, 1.0)
# Aperture time is the period during which an ADC reads the voltage or current
# on a power supply or SMU
@measurement_service.configuration("Aperture time (s)", nims.DataType.Float, 0.005)
@measurement_service.configuration("Nominal output voltage (V)", nims.DataType.Float, 1.0)
@measurement_service.configuration("Measurement duration (s)", nims.DataType.Float, 1.0)
# Measurement results
@measurement_service.output("Load voltage vs time", nims.DataType.DoubleXYData)
@measurement_service.output("Measured output voltage(V)", nims.DataType.Float)
@measurement_service.output("Output voltage error (V)", nims.DataType.Float)
@measurement_service.output("Output voltage error (percent)", nims.DataType.Float)
@measurement_service.output("DUT status", nims.DataType.String)
def measure(
    mode_of_operation: ModeOfOperation,
    source_master_resource_name: str,
    load_master_resource_name: str,
    source_slave_resource_names: list[str],
    load_slave_resource_names: list[str],
    source_system_configuration: SystemConfiguration,
    source_voltage_level: float,
    source_current_limit: float,
    load_system_configuration: SystemConfiguration,
    load_current_level: float,
    load_voltage_limit_range: float,
    dut_setup_time: float,
    aperture_time: float,
    nominal_output_voltage: float,
    measurement_duration: float,
) -> Generator[MeasurementResult, None, MeasurementResult]:
    """Power the DUT on or off, or measure the output voltage accuracy of ganged channels."""
    uses_load = mode_of_operation != ModeOfOperation.Power_on_dut
    if not source_master_resource_name:
        raise ValueError("The source master resource name is required.")
    if uses_load and not load_master_resource_name:
        raise ValueError("The load master resource name is required.")
    source_pins = [source_master_resource_name, *source_slave_resource_names]
    load_pins = [load_master_resource_name, *load_slave_resource_names] if uses_load else []
    load_volt_vs_time = DoubleXYData()
    output_voltage = output_voltage_error = output_voltage_error_percent = 0.0
    dut_status = ""

    pins = [pin for pin in (*source_pins, *load_pins) if pin]
    with measurement_service.context.reserve_sessions(pins) as reservation:
        with reservation.initialize_nidcpower_sessions() as session_infos:
            source_channels = resolve_pins(session_infos, source_pins)
            load_channels = resolve_pins(session_infos, load_pins)
            validate_distinct_channels(source_channels, load_channels)
            source = GangedSession(source_system_configuration, source_channels)

            if mode_of_operation == ModeOfOperation.Power_on_dut:
                try:
                    _configure_and_settle_source(
                        source,
                        source_voltage_level,
                        source_current_limit,
                        dut_setup_time,
                        aperture_time,
                    )
                    supply_voltage, supply_current = source.fetch_measurement(
                        hightime.timedelta(seconds=aperture_time + FETCH_MARGIN)
                    )
                    source.abort()
                except BaseException:
                    # Keep the original error; shutdown failures are already logged.
                    with contextlib.suppress(ShutdownError):
                        source.shutdown()
                    raise
                dut_status = (
                    f"The DUT is powered ON\nVoltage Level: {supply_voltage:.3f} V\n"
                    f"Measured Current: {supply_current:.3f} A"
                )

            elif mode_of_operation == ModeOfOperation.Perform_measurement:
                load = GangedSession(load_system_configuration, load_channels)
                _validate_measurement_settings(
                    dut_setup_time,
                    aperture_time,
                    measurement_duration,
                    nominal_output_voltage,
                )
                try:
                    _configure_and_settle_source(
                        source,
                        source_voltage_level,
                        source_current_limit,
                        dut_setup_time,
                        aperture_time,
                    )
                    source.abort()
                    sample_count, sample_interval = _configure_and_start_load_acquisition(
                        load,
                        load_current_level,
                        load_voltage_limit_range,
                        dut_setup_time,
                        aperture_time,
                        measurement_duration,
                    )
                    batch_size = max(1, int(UPDATE_INTERVAL / sample_interval))
                    total = 0.0
                    while len(load_volt_vs_time.y_data) < sample_count:
                        remaining = sample_count - len(load_volt_vs_time.y_data)
                        measurements = load.fetch_voltages(
                            min(batch_size, remaining),
                            dut_setup_time
                            + max(measurement_duration, batch_size * sample_interval)
                            + FETCH_MARGIN,
                        )
                        for voltage in measurements:
                            load_volt_vs_time.x_data.append(
                                len(load_volt_vs_time.y_data) * sample_interval
                            )
                            load_volt_vs_time.y_data.append(voltage)
                            total += voltage
                        output_voltage = total / len(load_volt_vs_time.y_data)
                        output_voltage_error = abs(output_voltage - nominal_output_voltage)
                        output_voltage_error_percent = (
                            output_voltage_error / abs(nominal_output_voltage) * 100
                        )
                        acquired = len(load_volt_vs_time.y_data)
                        if acquired < sample_count:
                            dut_status = f"Measuring: {acquired} of {sample_count} samples"
                            yield (
                                DoubleXYData(
                                    x_data=load_volt_vs_time.x_data,
                                    y_data=load_volt_vs_time.y_data,
                                ),
                                output_voltage,
                                output_voltage_error,
                                output_voltage_error_percent,
                                dut_status,
                            )
                    load.abort()
                    dut_status = (
                        f"Measurement complete\nSamples: {sample_count}\n"
                        f"Measured output voltage: {output_voltage:.3f} V"
                    )
                except BaseException:
                    # Keep the original error; shutdown failures are already logged.
                    with contextlib.suppress(ShutdownError):
                        _shut_down_outputs(load, source)
                    raise
                _shut_down_outputs(load, source)

            elif mode_of_operation == ModeOfOperation.Power_off_dut:
                load = GangedSession(load_system_configuration, load_channels)
                _shut_down_outputs(load, source)
                dut_status = "The DUT is powered OFF"

            else:
                raise ValueError(f"Unsupported mode of operation: {mode_of_operation}")

    return (
        load_volt_vs_time,
        output_voltage,
        output_voltage_error,
        output_voltage_error_percent,
        dut_status,
    )


@click.command
@click.option(
    "-v",
    "--verbose",
    count=True,
    help="Enable verbose logging. Repeat to increase verbosity.",
)
def main(verbose: int) -> None:
    """Host the Output Voltage Accuracy Channel Ganging (Py) service."""
    if verbose > 1:
        level = logging.DEBUG
    elif verbose == 1:
        level = logging.INFO
    else:
        level = logging.WARNING
    logging.basicConfig(format="%(asctime)s %(levelname)s: %(message)s", level=level)

    with measurement_service.host_service():
        input("Press enter to close the measurement service.\n")


if __name__ == "__main__":
    main()

