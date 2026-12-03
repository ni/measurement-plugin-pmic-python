# Ripple
This service performs Ripple measurement.

The 26.0 plug-in uses pin-map resources for the source, load, and scope. Map each
resource to one instrument channel; the scope channel is selected through its pin map.
The 24.0 plug-in continues to use device names and a separate scope channel.

## Hardware Setup

![alt text](meas-images/ripple-hardware-setup.png)

## InstrumentStudio Panel

### Usage

1. Select the appropriate source, load and scope resource names and update other parameters as needed. Please note that, the measurement is in 'Perform Measurement' mode of operation by default.

   ![alt text](meas-images/ripple-config.png)

2. Run the measurement. The Ripple Voltage values are displayed on the graph. The RMS and Peak-to-Peak values of ripple are calculated and displayed in the respective indicators along with voltage and current values of source and load devices.
   
   ![alt text](meas-images/ripple-meas-results.png)