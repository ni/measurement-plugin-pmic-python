"""Ripple measurement for InstrumentStudio 2026."""

import logging
import pathlib
import sys
from collections.abc import Generator
from enum import Enum

import click
import ni_measurement_plugin_sdk_service as nims
import numpy as np
from configure_dcpower import (
    configure_load,
    configure_source,
    measure_dcpower,
    reset_channel,
    resolve_pin,
)
from configure_niscope_acquisition import perform_scope_acquisition
from ni.protobuf.types.xydata_pb2 import DoubleXYData
from ni_measurement_plugin_sdk_service.session_management import (
    INSTRUMENT_TYPE_NI_DCPOWER,
    INSTRUMENT_TYPE_NI_SCOPE,
)


class ModeOfOperation(Enum):
    """Select DUT power control or ripple measurement."""

    power_on_dut = 0
    perform_measurement = 1
    power_off_dut = 2


MeasurementResult = tuple[float, float, float, float, float, float, DoubleXYData, str]
script_or_exe = sys.executable if getattr(sys, "frozen", False) else __file__
service_directory = pathlib.Path(script_or_exe).resolve().parent
measurement_service = nims.MeasurementService(
    service_config_path=service_directory / "Ripple_PMIC.serviceconfig",
    ui_file_paths=[service_directory / "Ripple_PMIC.measui"],
)


@measurement_service.register_measurement
# DUT power control and measurement settings
@measurement_service.configuration(
    "Mode of operation",
    nims.DataType.Enum,
    ModeOfOperation.perform_measurement,
    enum_type=ModeOfOperation,
)
@measurement_service.configuration("DUT setup time (s)", nims.DataType.Float, 1.0)
@measurement_service.configuration("Aperture time (s)", nims.DataType.Float, 0.005)
# Source settings
@measurement_service.configuration(
    "Source resource name",
    nims.DataType.IOResource,
    "PPS",
    instrument_type=INSTRUMENT_TYPE_NI_DCPOWER,
)
@measurement_service.configuration("Source voltage level (V)", nims.DataType.Float, 10.0)
@measurement_service.configuration("Source current limit (A)", nims.DataType.Float, 15.0)
# Load settings
@measurement_service.configuration(
    "Load resource name",
    nims.DataType.IOResource,
    "E-load",
    instrument_type=INSTRUMENT_TYPE_NI_DCPOWER,
)
@measurement_service.configuration("Load current level (A)", nims.DataType.Float, 1.0)
@measurement_service.configuration("Load voltage limit range (V)", nims.DataType.Float, 6.0)
# Scope settings
@measurement_service.configuration(
    "Scope resource name",
    nims.DataType.IOResource,
    "Scope",
    instrument_type=INSTRUMENT_TYPE_NI_SCOPE,
)
@measurement_service.configuration("Sample rate (Hz)", nims.DataType.Double, 10000.0)
@measurement_service.configuration("Acquisition time (s)", nims.DataType.Double, 3.0)
@measurement_service.configuration("Probe attenuation", nims.DataType.Float, 1.0)
# Results
@measurement_service.output("Source voltage (V)", nims.DataType.Float)
@measurement_service.output("Source current (A)", nims.DataType.Float)
@measurement_service.output("Load voltage (V)", nims.DataType.Float)
@measurement_service.output("Load current (A)", nims.DataType.Float)
@measurement_service.output("Ripple RMS voltage (V)", nims.DataType.Float)
@measurement_service.output("Ripple P-P voltage (V)", nims.DataType.Float)
@measurement_service.output("Ripple graph", nims.DataType.DoubleXYData)
@measurement_service.output("DUT status", nims.DataType.String)
def measure(
    mode_of_operation: ModeOfOperation,
    dut_setup_time: float,
    aperture_time: float,
    source_resource_name: str,
    source_voltage_level: float,
    source_current_limit: float,
    load_resource_name: str,
    load_current_level: float,
    load_voltage_limit_range: float,
    scope_resource_name: str,
    sample_rate: float,
    acquisition_time: float,
    probe_attenuation: float,
) -> Generator[MeasurementResult, None, MeasurementResult]:
    """Stream ripple results or power the DUT on or off."""
    source_voltage = source_current = load_voltage = load_current = 0.0
    ripple_rms = ripple_peak_to_peak = 0.0
    ripple_graph = DoubleXYData()
    dut_status = ""

    if mode_of_operation == ModeOfOperation.power_on_dut:
        with measurement_service.context.reserve_session(source_resource_name) as reservation:
            with reservation.initialize_nidcpower_session() as info:
                source, _, source_channel = resolve_pin([info], source_resource_name)
                completed = False
                try:
                    configure_source(
                        source, source_channel, source_voltage_level, source_current_limit
                    )
                    source_voltage, source_current = measure_dcpower(source, source_channel)
                    source.channels[source_channel].abort()
                    completed = True
                finally:
                    if not completed:
                        reset_channel(source, source_channel)
        dut_status = (
            f"The DUT is powered ON\nVoltage Level: {source_voltage:.3f} V\n"
            f"Current Limit: {source_current:.3f} A"
        )
    else:
        pins = [source_resource_name, load_resource_name]
        if mode_of_operation == ModeOfOperation.perform_measurement:
            pins.append(scope_resource_name)
        with measurement_service.context.reserve_sessions(pins) as reservation:
            with reservation.initialize_nidcpower_sessions() as infos:
                source, source_device, source_channel = resolve_pin(infos, source_resource_name)
                load, load_device, load_channel = resolve_pin(infos, load_resource_name)
                if (source_device, source_channel.rsplit("/", 1)[-1]) == (
                    load_device,
                    load_channel.rsplit("/", 1)[-1],
                ):
                    raise ValueError("The source and load must use different NI-DCPower channels.")
                if mode_of_operation == ModeOfOperation.power_off_dut:
                    try:
                        reset_channel(load, load_channel)
                    finally:
                        reset_channel(source, source_channel)
                    dut_status = "The DUT is powered OFF"
                else:
                    with reservation.initialize_niscope_session() as scope_info:
                        scope, _, scope_channel = resolve_pin([scope_info], scope_resource_name)
                        scope_channel = scope_channel.rsplit("/", 1)[-1]
                        completed = False
                        try:
                            configure_source(
                                source,
                                source_channel,
                                source_voltage_level,
                                source_current_limit,
                                dut_setup_time,
                                aperture_time,
                            )
                            source_voltage, source_current = measure_dcpower(source, source_channel)
                            configure_load(
                                load,
                                load_channel,
                                load_current_level,
                                load_voltage_limit_range,
                                dut_setup_time,
                                aperture_time,
                            )
                            load_voltage, load_current = measure_dcpower(load, load_channel)
                            ripple_voltages: list[float] = []
                            for ripples in perform_scope_acquisition(
                                scope,
                                scope_channel,
                                sample_rate,
                                acquisition_time,
                                probe_attenuation,
                                ripple_voltages,
                                ripple_graph,
                            ):
                                values = np.asarray(ripples, dtype=np.float64)
                                ripple_rms = float(np.sqrt(np.mean(np.square(values))))
                                ripple_peak_to_peak = float(np.max(values) - np.min(values))
                                yield (
                                    source_voltage,
                                    source_current,
                                    load_voltage,
                                    load_current,
                                    ripple_rms,
                                    ripple_peak_to_peak,
                                    ripple_graph,
                                    dut_status,
                                )
                            completed = True
                        finally:
                            try:
                                if completed:
                                    load.channels[load_channel].abort()
                                else:
                                    reset_channel(load, load_channel)
                            finally:
                                if completed:
                                    source.channels[source_channel].abort()
                                else:
                                    reset_channel(source, source_channel)

    return (
        source_voltage,
        source_current,
        load_voltage,
        load_current,
        ripple_rms,
        ripple_peak_to_peak,
        ripple_graph,
        dut_status,
    )


@click.command
@click.option(
    "-v", "--verbose", count=True, help="Enable verbose logging. Repeat to increase verbosity."
)
def main(verbose: int) -> None:
    """Host the Ripple service."""
    level = logging.DEBUG if verbose > 1 else logging.INFO if verbose == 1 else logging.WARNING
    logging.basicConfig(format="%(asctime)s %(levelname)s: %(message)s", level=level)
    with measurement_service.host_service():
        input("Press enter to close the measurement service.\n")


if __name__ == "__main__":
    main()
