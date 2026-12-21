# Start-up Test

This service captures the power-up behaviour of the TPS536C7EVM using an NI-SCOPE oscilloscope and an NI-DCPower source. The measurement displays the VOUT, PWM, ENABLE and VOUT READY signals, together with any additional selected channels.

The plug-in calculates low and high target voltages from the nominal output voltage and the user-selected threshold percentages. It places C1 and C2 cursors on the VOUT waveform and reports the selected acquired voltages V1 and V2, their difference, and the time between the cursors.

## Hardware Setup

With power off, connect the DUT, source, electronic load and oscilloscope according to the EVM and instrument documentation. Observe the specified ratings, grounding and probe limits. The electronic load (E-Load) is used only to discharge the DUT output capacitors between consecutive start-up events; it is not part of the measurement.

![Start-up test hardware setup](meas-images/startup-test-hw-setup.png)

### Hardware Bill of Materials (BOM)

| Hardware | Model / part number | Quantity |
| --- | --- | --- |
| SMU / power supply | PXIe-4150 | 1 |
| Electronic load (E-Load) | PXIe-4051 | 1 |
| DUT / evaluation board | TPS536C7EVM | 1 |
| Oscilloscope | PXIe-5162 | 1 |

A PXIe chassis, probes and connection leads are also required. Use InstrumentStudio with the Start-up Test plug-in to configure the measurement and display waveforms and results.

## InstrumentStudio Panel

### Usage

1. Power the PXIe chassis and verify that the oscilloscope and NI-DCPower source are visible in NI MAX.

2. Open InstrumentStudio and select the Start-up Test measurement. See [GPU VRM measurement parameters](common/startup-test-parameters-def.md) for detailed descriptions of the controls.

3. In the SMU/POWER SUPPLY tab, select the source resource and channel. Set the input voltage and current limit appropriate to the DUT and bench.

   ![Start-up test SMU configuration](meas-images/startup-test-smu-config.png)

4. In the OSCILLOSCOPE tab, select the scope resource, time per division, sample rate, trigger source and trigger level. The measurement triggers on the selected signal's rising edge.

   - For a 0%–100% threshold measurement, set the low threshold to 0% and the high threshold to 100%:

     ![Start-up test oscilloscope configuration for 0%–100% thresholds](meas-images/startup-test-scope-config-0100.png)

   - For a 10%–90% threshold measurement, set the low threshold to 10% and the high threshold to 90%:

     ![Start-up test oscilloscope configuration for 10%–90% thresholds](meas-images/startup-test-scope-config-1090.png)

5. Select the number of waveforms and configure each channel reference, label, volts per division, display lane, probe attenuation, coupling and input impedance. Use separate physical scope channels for acquired signals.

6. Enter the nominal output voltage and the low and high threshold percentages. The low threshold must be lower than the high threshold.

7. Run the measurement. Review the waveforms, C1 and C2 cursors, and the V1, V2, delta V, t1, t2 and delta t results.

   - Example result for 0%–100% thresholds:

     ![Start-up test waveforms and results for 0%–100% thresholds](meas-images/startup-test-results-0100.png)

   - Example result for 10%–90% thresholds:

     ![Start-up test waveforms and results for 10%–90% thresholds](meas-images/startup-test-results-1090.png)
