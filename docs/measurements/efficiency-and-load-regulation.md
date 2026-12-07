# Efficiency And Load Regulation

This service performs Efficiency and Load Regulation measurements.

> The 26.0 plug-in uses pin-map resources for the source and load. Map each resource to one instrument channel.
>
> The 24.0 plug-in continues to use device names.

## Hardware Setup

![Hardware setup](meas-images/hw-setup.png)

## InstrumentStudio Panel

### Usage

1. Select the appropriate source and load resource names and update other parameters as needed. Please note that, the measurement is in 'Perform Measurement' mode of operation by default.

   ![Efficiency and load regulation configuration](meas-images/eff-and-lr-config.png)

2. Run the measurement. The efficiency, load voltage deviation values are calculated and plotted in the graphs.

   Efficiency:

   ![Efficiency graph](meas-images/eff-and-lr-efficiency.png)

   Load Regulation (V/A):

   ![Load voltage graph](meas-images/eff-and-lr-load-volt.png)

   Load Regulation (%):

   ![Load voltage deviation graph](meas-images/eff-and-lr-load-volt-dev.png)
