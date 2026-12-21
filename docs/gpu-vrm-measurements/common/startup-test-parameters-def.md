# Parameters used in the GPU VRM measurements

## SMU / Power Supply

1. NI-DCPower Resource Name:

   Selects the NI-DCPower instrument used to power the DUT.

2. Channel:

   Selects the SMU output channel connected to the DUT.

3. Voltage Level (V):

   Sets the DC voltage applied to the DUT.

4. Current Limit (A):

   Sets the SMU output current limit.

## Oscilloscope

5. NI-SCOPE Resource Name:

   Selects the oscilloscope used to acquire the signals.

6. Time / Division (s):

   Sets the time represented by each horizontal division and the acquisition time span.

7. Sample Rate (S/s):

   Sets the requested oscilloscope sampling rate.

8. Trigger Source:

   Selects the signal used for the rising-edge acquisition trigger.

9. Trigger Level (V):

   Sets the voltage level for the selected trigger source.

10. Select Number Of Channels:

    Selects how many channel tabs are displayed as waveforms; VOUT and the trigger source are acquired even if not displayed.

11. Nominal Output Voltage (V):

    Sets the reference voltage used to calculate the V1 and V2 thresholds.

12. Low Threshold (%):

    Sets V1 as a percentage of nominal output voltage for cursor C1.

13. High Threshold (%):

    Sets V2 as a percentage of nominal output voltage for cursor C2.

## Oscilloscope — Channel 0 to Channel 7 (controls apply to each channel tab)

14. Channel label:

    Sets the signal name shown in the waveform legend.

15. Channel Reference:

    Maps the signal to a physical oscilloscope channel.

16. Volts/Division (V):

    Sets the channel's vertical voltage scale and scope input range.

17. Display Lane:

    Selects the waveform's vertical lane; Automatic assigns an available lane.

18. Probe Attenuation:

    Sets the attenuation factor used by the scope for the connected probe.

19. Coupling:

    Selects DC or AC coupling for the scope input.

20. Input Impedance:

    Sets the oscilloscope input impedance for the channel.
