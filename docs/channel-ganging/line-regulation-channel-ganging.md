# Line Regulation - Channel Ganging

This service performs Line Regulation measurements with ganged source and load channels.

## Hardware Setup

![Channel-ganging hardware setup](meas-images/hw-setup-channel-ganging.png)

The diagram illustrates a parallel source and load setup. Select the system configuration that matches the actual wiring and instrument capabilities.

## InstrumentStudio Panel

### Usage

1. Select the source and load master resources and any slave resources, then update the other parameters as needed. See [channel-ganging parameters](common/parameters-def.md).

   ![Line regulation configuration](meas-images/line-reg-config-channel-ganging.png)

2. Run the measurement. Line regulation graphs should be visible without any error.

   Line Regulation (V/V):

   ![Load voltage graph](meas-images/line-reg-load-volt-channel-ganging.png)

   Line Regulation (%):

   ![Load voltage deviation graph](meas-images/line-reg-load-volt-dev-channel-ganging.png)
