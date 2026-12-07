# Parameters used in the measurements

## Measurement settings

1. DUT Setup Time:
   Specifies the setup time of a DUT, the time required to load the DUT parameters and for the DUT startup.

2. Aperture Time:
   Specifies the amount of time the source and load instruments collect samples and average the samples together to form a single measurement. Longer aperture time increases the test time but improves the noise rejection.

3. Nominal Output Voltage:
   Enter the expected nominal output voltage of the DUT. It is used to calculate load voltage deviation or output voltage error, depending on the measurement.

4. Source Delay:
   Specifies the delay between setting the source level and taking a measurement (sweep measurements).

5. Measurement Duration:
   Specifies the duration of the measurement (Output Voltage Accuracy).

## Sweep configuration (Line Regulation, Efficiency and Load Regulation)

1. Start / Stop Voltage (source) and Start / Stop Current (load):
   Specifies the start and stop values of the sweep.

2. Sweep Type:
   Specifies a linear or logarithmic sweep where supported. In Efficiency and Load Regulation, the source voltage sweep is linear and this setting selects the load current sweep.

3. Points / Points per Decade:
   Specifies the number of points (linear) or points per decade (logarithmic) in the sweep.

## Source configuration

#### Please refer to the device [specs](https://www.ni.com/docs/en-US/bundle/pxie-4151-specs/page/specs.html) for the current and voltage ranges.

1. Current Limit:
   Specifies the current limit of the source instrument for determining compliance.
   
2. Voltage Level:
   Specifies the voltage level of the source instrument.

3. Sense:
   Specifies local or remote sensing (PSRR, and Line Regulation and Efficiency and Load Regulation channel ganging).

## Load configuration

#### Please refer to the device [specs](https://www.ni.com/docs/en-US/bundle/pxie-4051-specs/page/specs.html) for the voltage and current ranges.

1. Voltage Limit Range:
   Specifies the voltage limit of the load instrument for determining compliance. 
  
2. Current Level:
   Specifies the current level of the load instrument. 

3. Sense:
   Specifies local or remote sensing (PSRR, and Line Regulation and Efficiency and Load Regulation channel ganging).

## FGEN configuration (PSRR)

1. FGEN Channel Name: Specifies the IO resource or pin-map entry for the function generator channel.
2. Load Impedance and Pk-Pk Amplitude: Specifies the output load impedance and the amplitude.
3. Sweep Type, Points / Points per Decade, Start and Stop Frequency: Specifies the frequency sweep.

## Scope configuration

#### Please refer to the device [specs](https://www.ni.com/docs/en-US/bundle/pxi-5122-specs/page/specs.html) for the sample rate and timing values.

1. Sample rate:
   Specifies the sample rate of the scope instrument.

2. Acquisition time:
   Specifies the time duration for which scope acquires samples.

3. Probe attenuation:
   Specifies probe attenuation value of scope instrument.

4. PSRR scope parameters:
   Vin and Vout channels (on the same scope), probe attenuation Vin/Vout, maximum and minimum sample rate, number of cycles, samples per cycle, input impedance and Vout range.