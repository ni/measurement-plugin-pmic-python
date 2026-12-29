# PMBus Control

This example uses an NI PXIe-6570/6571 Digital Pattern Instrument as a PMBus master to configure the TI TPS536C7 multiphase controller on the TPS536C7EVM-051 evaluation module. The PMBus transactions are defined in a Digital Pattern Editor (DPE) project and run from the Semiconductor Device Control (SDC) panel in InstrumentStudio.

Channel A of the EVM is turned ON and OFF over PMBus, and its output voltage is changed from the default 0.88 V to 0.50 V and back. Each script reads back `READ_VOUT` and the status registers to confirm that the DUT accepted the commands.

> **Note:** PMBus Control is an SDC and DPE project, not a Python measurement plug-in. It does not appear in the InstrumentStudio measurement list. Use it to configure the DUT over PMBus before or between the GPU VRM measurements, for example before the Startup Rise Time Test.

## Demo Configuration

| Parameter | Value |
| --- | --- |
| Input voltage | 12 V (500 mA current limit) on T1/T2 |
| Phase configuration | 12+0 – channel A only |
| Default output voltage (channel A) | 0.88 V (`VOUT_COMMAND` = 901) |
| Demo output voltage (channel A) | 0.50 V (`VOUT_COMMAND` = 512) |

## Project Files

The project is in [source/Measurements - IS Pro Version 26.0/GPU VRM Measurements/PMBus Control](../../source/Measurements%20-%20IS%20Pro%20Version%2026.0/GPU%20VRM%20Measurements/PMBus%20Control).

| Path | Description |
| --- | --- |
| `dpe/pmbus-i2c.digiproj` | DPE project. Select this file as the **Pattern Project File** in SDC. |
| `dpe/Pin Maps/PinMap.pinmap` | Pin map: `SCL_I2C` → channel 10, `SDA_I2C` → channel 11 on instrument `NI6570`, pin group `I2C`. |
| `instrumentstudio/tps536c7-panels.instudioproj` | InstrumentStudio project. |
| `instrumentstudio/tps536c7-sdc.sfp` | SDC panel with the `pmbus_tps536c7` hardware configuration. |
| `instrumentstudio/sdc/scripts/*.sdcscript` | SDC scripts that turn channel A ON/OFF and set the output voltage. |

## Hardware Setup

With power off, connect the DUT, power supply, electronic load and digital pattern instrument as shown below. Observe the EVM and instrument ratings and connect the PMBus ground to the PXIe-6570/6571 ground.

![PMBus Control wiring diagram](meas-images/pmbus-control-wiring-diagram.png)

| Connection | EVM terminal | Instrument |
| --- | --- | --- |
| 12 V input | T1/T2 | PXIe-4151/4150 (12 V, 500 mA current limit) |
| PMBus SCL | J8 pin 9 | PXIe-6570/6571 DIO10 |
| PMBus SDA | J8 pin 10 | PXIe-6570/6571 DIO11 |
| PMBus GND | J8 pin 6 | PXIe-6570/6571 GND |
| VOUTA (rail A output) | T3–T6 / T7–T11 | PXIe-4051 |

> **Note:** The PXIe-4051 reads V<sub>OUT</sub> and discharges the EVM output capacitors. PMBus control does not require it; a DMM or oscilloscope can be used to read V<sub>OUT</sub> instead.

### Hardware Bill of Materials (BOM)

| Hardware | Model / part number | Quantity |
| --- | --- | --- |
| Digital Pattern Instrument | PXIe-6570/6571 | 1 |
| DUT / evaluation board | TPS536C7EVM-051 | 1 |
| Precision power supply | PXIe-4151/4150 | 1 |
| DC electronic load (optional; a DMM or scope can be used instead) | PXIe-4051 | 1 |

## Software Requirements

- InstrumentStudio 2026 Q4
- Semiconductor Device Control (SDC) add-on for InstrumentStudio 2025 Q2
- NI-Digital Pattern Driver (includes Digital Pattern Editor and Digital Pattern Compiler) 2026 Q4
- NI-DCPower (PXIe-4151/4150 and PXIe-4051) 2025 Q4 and above

In NI MAX, name the PXIe-6570/6571 **`NI6570`**. The same name is used in the DPE pin map and as the SDC **Resource Name**.

## Usage

### Configure the SDC panel

1. Turn ON the DUT with the PXIe-4151/4150 (for example 12 V, 500 mA current limit on T1/T2) and set the EVM enable switch **S1 = ON**.

2. In InstrumentStudio, open `instrumentstudio/tps536c7-panels.instudioproj`, then open `tps536c7-sdc.sfp`.

   ![InstrumentStudio project with the SDC panel](meas-images/pmbus-control-is-project.png)

3. On the SDC panel, go to **Conf I/F** → interface **pmbus_tps536c7** and set:
   - **Pattern Project File**: browse to `dpe/pmbus-i2c.digiproj` in your copy of this repository.
   - **Pinmap Name**: `PinMap`
   - **Resource Name**: `NI6570`
   - **Simulate**: OFF

   > **Important:** SDC stores the Pattern Project File as an absolute path. The shipped configuration points to `C:\PMBus Control\dpe\pmbus-i2c.digiproj`, so the path resolves if you copy the `PMBus Control` folder to `C:\PMBus Control`. In any other location, browse to `pmbus-i2c.digiproj` in that location, then select **Pinmap Name** and **Resource Name** again. Otherwise **START** reports "Protocol … settings are not valid" for all four functions.

   ![SDC interface configuration – Pattern Project File](meas-images/pmbus-control-sdc-interface-config.png)

4. Verify that the SCL and SDA lines in the DPE pin map match the hardware setup (`SCL_I2C` → channel 10, `SDA_I2C` → channel 11, instrument `NI6570`).

   ![DPE pin map – SCL/SDA channel mapping](meas-images/pmbus-control-dpe-pin-map.png)

5. Verify the settings of all four I²C Master functions (pencil icon on each function):

   | Setting | Value |
   | --- | --- |
   | Pin Group / Data Pin | `I2C` / `SDA_I2C` |
   | Slave Address | `1011000` (0x58; type it without spaces) |
   | Clock Rate | 50 kHz |
   | I²C Mode | Standard |
   | Addressing Mode | 7 Bit |
   | Bit Order | MSB First |
   | Timing File Name / Levels File Name | `I2C_Timeset` / `PinLevels` |

   The patterns and byte order for each function are:

   | Function | Write pattern | Read pattern | Byte order |
   | --- | --- | --- | --- |
   | `pmbus_master` | `I2C_Write_7bitSlaveAddress` | `I2C_Read_7bitSlaveAddress` | Higher Byte First |
   | `pmbus_master_word` | `I2C_Write_7bitSlaveAddress` | `I2C_Read_7bitSlaveAddress_Word` | **Lower Byte First** |
   | `pmbus_master_cmd` | `I2C_Write_7bitSlaveAddress_Send_Only` | `I2C_Read_7bitSlaveAddress` | Higher Byte First |
   | `pmbus_master_other` | `I2C_Write_7bitSlaveAddress` | `I2C_Read_7bitSlaveAddress` | Higher Byte First |

   ![SDC function configuration – slave address and patterns](meas-images/pmbus-control-sdc-function-config.png)

6. Close Digital Pattern Editor, then click **START** on the SDC panel.

### Run the scripts

7. Open the **Script** view, select the script for the required operation (for example `1_channelA_ON`, then `4_channelA_0V500`) and click **RUN**.

   ![SDC script view](meas-images/pmbus-control-sdc-scripts.png)

8. Verify that the channel A output voltage follows each script. Check both the PXIe-4051 reading and `READ_VOUT` in the device activity log.

   The voltage scripts do not turn the rail on, so run `1_channelA_ON` first. The EVM is configured 12+0, so only channel A (`PAGE` 0) is available; channel B is not populated.

## Scripts

| Script | Expected result |
| --- | --- |
| `1_channelA_ON` | Rail A ON at 0.88 V |
| `2_channelA_OFF` | Rail A OFF; V<sub>OUT</sub> ramps down to 0 V |
| `3_channelA_0V880` | Rail A output set to 0.88 V |
| `4_channelA_0V500` | Rail A output set to 0.50 V |
| `5_channelA_0V000` | Rail A output set to 0 V |

## Reusing the Project for Other PMBus Devices

The same DPE project and SDC setup can be reused for other PMBus devices. Change the pin map, the bus levels in `Specifications.specs`, the slave address and the register map, then update the scripts for the new device.
