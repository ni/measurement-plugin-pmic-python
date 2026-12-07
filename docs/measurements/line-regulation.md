# Line Regulation

This service performs Line Regulation measurement.

> The 26.0 plug-in uses pin-map resources for the source and load. Map each resource to one instrument channel.
>
> The 24.0 plug-in continues to use device names.

## Hardware Setup

![Hardware setup](meas-images/hw-setup.png)

## InstrumentStudio Panel

### Usage

1. Select the appropriate source and load resource names and update other parameters as needed. Please note that, the measurement is in 'Perform Measurement' mode of operation by default.

   ![Line regulation configuration](meas-images/line-reg-config.png)

2. Run the measurement. Line regulation graphs should be visible without any error.

   Line Regulation (V/V):

   ![Load voltage graph](meas-images/line-reg-load-volt.png)

   Line Regulation (%):

   ![Load voltage deviation graph](meas-images/line-reg-load-volt-dev.png)
