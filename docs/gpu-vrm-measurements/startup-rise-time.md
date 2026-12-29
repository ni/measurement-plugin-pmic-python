# Startup Rise Time Test

This service captures the power-up behaviour of the TPS536C7EVM using an NI-SCOPE oscilloscope and an NI-DCPower source. The measurement can display the VOUT, PWM, ENABLE and VOUT READY signals.

The plug-in calculates low and high target voltages from the nominal output voltage and the user-selected threshold percentages. It places C1 and C2 cursors on the VOUT waveform and reports the selected acquired voltages V1 and V2, their difference, and the time between the cursors.

## Hardware Setup

With power off, connect the DUT, source, electronic load and oscilloscope according to the EVM and instrument documentation. Observe the specified ratings, grounding and probe limits. The electronic load (E-Load) is used only to discharge the DUT output capacitors between consecutive start-up events; it is not part of the measurement.

![Startup Rise Time Test hardware setup](meas-images/startup-test-hw-setup.png)

### Hardware Bill of Materials (BOM)

| Hardware | Model / part number | Quantity |
| --- | --- | --- |
| SMU / power supply | PXIe-4150 | 1 |
| Electronic load (E-Load) | PXIe-4051 | 1 |
| DUT / evaluation board | TPS536C7EVM | 1 |
| Oscilloscope | PXIe-5162 | 1 |

A PXIe chassis, probes and connection leads are also required. Use InstrumentStudio with the Startup Rise Time Test plug-in to configure the measurement and display waveforms and results.

## InstrumentStudio Panel

### Usage

1. Power the PXIe chassis and verify that the oscilloscope and NI-DCPower source are visible in NI MAX.

2. Open InstrumentStudio and select the Startup Rise Time Test measurement. See [GPU VRM measurement parameters](common/startup-rise-time-test-parameters-def.md) for detailed descriptions of the controls.

3. Before configuring or running the measurement, select the oscilloscope resource and physical channel in the **Channel Reference** control on each of the four channel tabs: VOUT, PWM, ENABLE and VOUT READY.

4. In the SMU/POWER SUPPLY tab, select the NI-DCPower resource. Set the input voltage and current limit appropriate to the DUT and bench.

   ![Start-up test SMU configuration](meas-images/startup-test-smu-config.png)

5. In the OSCILLOSCOPE tab, set the time per division, sample rate, trigger source and trigger level. The measurement triggers on the selected signal's rising edge. Enter the nominal output voltage and the low and high threshold percentages. The low threshold must be lower than the high threshold.

   - For a 0%–100% threshold measurement, set the low threshold to 0% and the high threshold to 100%:

     ![Start-up test oscilloscope configuration for 0%–100% thresholds](meas-images/startup-test-scope-config-0100.png)

   - For a 10%–90% threshold measurement, set the low threshold to 10% and the high threshold to 90%:

     ![Start-up test oscilloscope configuration for 10%–90% thresholds](meas-images/startup-test-scope-config-1090.png)

6. Select **Number of channels** to choose how many waveforms to display, from the first channel tab onward. Configure the channel labels, volts per division, display lanes, probe attenuation, coupling and input impedance as needed.

7. Run the measurement. Review the waveforms, C1 and C2 cursors, and the V1, V2, delta V, t1, t2 and delta t results.

   - Example result for 0%–100% thresholds:

     ![Start-up test waveforms and results for 0%–100% thresholds](meas-images/startup-test-results-0100.png)

   - Example result for 10%–90% thresholds:

     ![Start-up test waveforms and results for 10%–90% thresholds](meas-images/startup-test-results-1090.png)
