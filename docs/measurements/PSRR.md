# PSRR
This service performs PSRR measurement for PMIC.

Configure a pin map for the source, load, FGEN, and scope resource inputs. The
source and load must map to distinct NI-DCPower channels. The FGEN and scope
resource inputs select their instruments; use the existing channel controls to
choose the FGEN output and scope Vin/Vout channels.

## Hardware Setup
   ![alt text](meas-images/hw-setup-psrr.png)

## InstrumentStudio Panel

### Note:
By default, the application uses the Measurement UI Editor GUI. To switch
between the available UIs, update `ui_file_paths` in `measurement.py`:

i. LabVIEW GUI:

**ui_file_paths=[service_directory / "PSRR_PMIC.vi"]**

ii. Measurement UI editor GUI:

**ui_file_paths=[service_directory / "PSRR_PMIC.measui"]**

### Usage with LabVIEW GUI

1. Select the appropriate source, load, scope and Fgen resource names and update other parameters as needed.
   Source and load Configuration
   ![alt text](meas-images/psrr-lv-source-load-config.png)
   Fgen and Scope Configuration
   ![alt text](meas-images/psrr-lv-scope-fgen-config.png)

2. Run the measurement. PSRR graphs should be visible without any error.

   PSRR:
   ![alt text](meas-images/psrr-lv-results.png)

### Usage with Measurement UI Editor GUI
1. Select the appropriate source, load, scope and Fgen resource names and update other parameters as needed.
   Source and load Configuration
   ![alt text](meas-images/psrr-py-source-load-config.png)
   Fgen Configuration
   ![alt text](meas-images/psrr-python-fgen-config.png)
   Scope Configuration
   ![alt text](meas-images/psrr-python-scope-config.png)

 2. Run the measurement. PSRR graphs should be visible without any error.

    PSRR:
   ![alt text](meas-images/psrr-python-results.png)

