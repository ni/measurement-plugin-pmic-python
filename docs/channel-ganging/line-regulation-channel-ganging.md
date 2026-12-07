# Line Regulation - Channel Ganging
This service performs Line Regulation measurements with ganged source and load channels.

## Hardware Setup
   ![alt text](meas-images/hw-setup-channel-ganging.png)

The diagram illustrates a parallel source and load setup. Select the system configuration that matches the actual wiring and instrument capabilities.

## InstrumentStudio Panel

### Usage

1. Select the source and load master resources and any slave resources, then update the other parameters as needed. See [channel-ganging parameters](common/parameters-def.md).

   ![alt text](meas-images/line-reg-config-channel-ganging.png)

2. Run the measurement. Line regulation graphs should be visible without any error.

   Line Regulation(V/V):
   ![alt text](meas-images/line-reg-load-volt-channel-ganging.png)

   Line Regulation(%):
   ![alt text](meas-images/line-reg-load-volt-dev-channel-ganging.png)
