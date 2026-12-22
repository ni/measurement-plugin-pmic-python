# Parameters used in the GPU VRM measurements

## SMU / Power Supply

1. NIDCpower Resource Name:

   Selects the NI-DCPower instrument and output channel used to power the DUT.

2. Voltage Level (V):

   Sets the DC voltage applied to the DUT.

3. Current Limit (A):

   Sets the SMU output current limit.

## Oscilloscope

4. Time / Division (s):

   Sets the time represented by each horizontal division and the acquisition time span.

5. Sample Rate (S/s):

   Sets the requested oscilloscope sampling rate.

6. Trigger Source:

   Selects the signal used for the rising-edge acquisition trigger.

7. Trigger Level (V):

   Sets the voltage level for the selected trigger source.

8. Select Number Of Channels:

   Selects how many channel tabs are displayed as waveforms; VOUT and the trigger source are acquired even if not displayed.

9. Nominal Output Voltage (V):

   Sets the reference voltage used to calculate the V1 and V2 thresholds.

10. Low Threshold (%):

    Sets V1 as a percentage of nominal output voltage for cursor C1.

11. High Threshold (%):

    Sets V2 as a percentage of nominal output voltage for cursor C2.

## Oscilloscope — Channel 0 to Channel 3 (controls apply to each channel tab)

12. Channel label:

    Sets the signal name shown in the waveform legend.

13. Channel Reference:

    Maps the signal to a physical oscilloscope channel.

14. Volts/Division (V):

    Sets the channel's vertical voltage scale and scope input range.

15. Display Lane:

    Selects the waveform's vertical lane; Automatic assigns an available lane.

16. Probe Attenuation:

    Sets the attenuation factor used by the scope for the connected probe.

17. Coupling:

    Selects DC or AC coupling for the scope input.

18. Input Impedance:

    Sets the oscilloscope input impedance for the channel.
