"""Acquire the ripple waveform using an SDK-managed NI-SCOPE session."""

from collections.abc import Generator

import niscope
from ni.protobuf.types.xydata_pb2 import DoubleXYData


def perform_scope_acquisition(
    session: niscope.Session,
    channel_name: str,
    sample_rate: float,
    acquisition_time: float,
    probe_attenuation: float,
    ripple_voltages: list[float],
    ripple_graph: DoubleXYData,
) -> Generator[list[float], None, None]:
    """Stream accumulated ripple samples and their time coordinates."""
    channel = session.channels[channel_name]
    channel.configure_vertical(
        range=2.0,
        offset=0.0,
        probe_attenuation=probe_attenuation,
        coupling=niscope.VerticalCoupling.AC,
    )
    channel.configure_chan_characteristics(input_impedance=1000000, max_input_frequency=-1)
    session.trigger_modifier = niscope.TriggerModifier.AUTO
    session.configure_trigger_edge(
        trigger_source=channel_name,
        level=0,
        trigger_coupling=niscope.TriggerCoupling.DC,
        slope=niscope.TriggerSlope.POSITIVE,
    )
    session.configure_horizontal_timing(
        min_sample_rate=sample_rate,
        min_num_pts=int(sample_rate),
        ref_position=0,
        num_records=1,
        enforce_realtime=True,
    )
    t = 0.0
    while acquisition_time > 0:
        with session.initiate():
            waveforms = channel.fetch(
                num_samples=int(sample_rate * (1 if acquisition_time > 1 else acquisition_time))
            )
        if not waveforms:
            raise RuntimeError("The scope returned no ripple waveform.")
        ripples = list(waveforms[0].samples)
        ripple_voltages.extend(ripples)
        dt = 1 / session.horz_sample_rate
        for value in ripples:
            ripple_graph.x_data.append(t)
            ripple_graph.y_data.append(value)
            t += dt
        acquisition_time -= 1
        yield ripple_voltages
