# Efficiency And Load Regulation - Channel Ganging
This service performs Efficiency and Load Regulation measurements with ganged source and load channels.


## Hardware Setup
   ![alt text](meas-images/hw-setup-channel-ganging.png)

The diagram illustrates a parallel source and load setup. Select the system configuration that matches the actual wiring and instrument capabilities.

## InstrumentStudio Panel

### Usage

1. Select the source and load master resources and any slave resources, then update the other parameters as needed. The default mode is 'Perform Measurement'. See [channel-ganging parameters](common/parameters-def.md).

   ![alt text](meas-images/eff-and-lr-config-channel-ganging.png)

2. Run the measurement. The efficiency and load voltage deviation values are calculated and plotted in the graphs.

   Efficiency:
   ![alt text](meas-images/eff-and-lr-efficiency-channel-ganging.png)

   Load Regulation(V/A):
   ![alt text](meas-images/eff-and-lr-load-volt-channel-ganging.png)

   Load Regulation(%):
   ![alt text](meas-images/eff-and-lr-load-volt-dev-channel-ganging.png)
