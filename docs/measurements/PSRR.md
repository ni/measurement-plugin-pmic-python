# PSRR

This service performs PSRR measurement for PMIC.

Select the source, load, FGEN output, and scope Vin/Vout channels using IO
resources or pin-map entries. The source and load must map to distinct
NI-DCPower channels. Scope Vin and Vout must map to different channels on the
same oscilloscope.

## Hardware Setup

![PSRR hardware setup](meas-images/hw-setup-psrr.png)

## InstrumentStudio Panel

### Note

The application uses the Measurement UI Editor GUI. The existing LabVIEW GUI
uses the previous resource and channel inputs and is not compatible with these
IO resource controls.

### Usage with Measurement UI Editor GUI

1. Select the appropriate source, load, FGEN, and scope channels and update other parameters as needed.

   Source and load configuration:

   ![Source and load configuration](meas-images/psrr-py-source-load-config.png)

   FGEN configuration:

   ![FGEN configuration](meas-images/psrr-python-fgen-config.png)

   Scope configuration:

   ![Scope configuration](meas-images/psrr-python-scope-config.png)

2. Run the measurement. PSRR graphs should be visible without any error.

   PSRR:

   ![PSRR results graph](meas-images/psrr-python-results.png)
