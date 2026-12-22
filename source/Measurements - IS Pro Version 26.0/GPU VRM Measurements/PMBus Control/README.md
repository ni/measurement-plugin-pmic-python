# PMBus Control

Semiconductor Device Control (SDC) and Digital Pattern Editor (DPE) project that uses a PXIe-6570/6571 as a PMBus master to turn channel A of the TPS536C7EVM-051 ON and OFF and change its output voltage.

This folder is not a Python measurement plug-in. It contains:

- `dpe/`: DPE project (`pmbus-i2c.digiproj`) with the pin map, levels, timing, specifications and I²C patterns.
- `instrumentstudio/`: InstrumentStudio project with the SDC panel, hardware configuration, TPS536C7 register map and scripts.

See [PMBus Control](../../../../docs/gpu-vrm-measurements/pmbus-control.md) for the hardware setup, SDC configuration and script descriptions.
