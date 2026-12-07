# Output Voltage Accuracy - Channel Ganging

This service performs Output Voltage Accuracy measurements with ganged source and load channels.

## Hardware Setup

![Channel-ganging hardware setup](meas-images/hw-setup-channel-ganging.png)

The diagram illustrates a parallel source and load setup. Select the system configuration that matches the actual wiring and instrument capabilities.

## InstrumentStudio Panel

### Usage

1. Select the source and load master resources and any slave resources, then update the other parameters as needed. The default mode is 'Perform measurement'. See [channel-ganging parameters](common/parameters-def.md).

   ![Output voltage accuracy configuration](meas-images/out-volt-accuracy-config-channel-ganging.png)

2. Run the measurement. The measured output voltage can be seen from the graph. The measured output voltage, the output voltage error (V and %) and the DUT status are displayed in the panel below.

   ![Output voltage accuracy results](meas-images/out-volt-accuracy-meas-results-channel-ganging.png)
