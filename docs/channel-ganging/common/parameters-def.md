# Parameters used in the channel ganging measurements

Parameters shared with the non-ganged measurements are described in [parameters-def.md](../../measurements/common/parameters-def.md). The parameters below are specific to channel ganging.

## Channel ganging configuration

1. Master Resource Name:

   Specifies the master resource for the ganged source or load. Map it to one NI-DCPower channel.

2. Slave Resource Names:

   Specifies zero or more resources ganged with the master. Map each resource to one distinct NI-DCPower channel; source and load channels must also be distinct.

3. System Configuration:

   Specifies how the ganged channels are combined, Series or Parallel. In Series, voltage levels and voltage limit ranges are divided between the channels. In Parallel, current levels and current limits are divided between the channels.

## Measurement settings

1. Measurement Timeout:

   Specifies the timeout for individual instrument operations, including measurement fetches; it is not a timeout for the entire sweep (Efficiency and Load Regulation).

## Source configuration

1. Voltage Level Range / Current Limit Range:

   Specifies the voltage level range and the current limit range of the ganged source (Line Regulation, Efficiency and Load Regulation).

2. Limit Symmetry, Current Limit Low / High:

   Specifies whether the current limit is Symmetric or Asymmetric. A symmetric limit uses the high value only. An asymmetric limit uses the low and high values (Line Regulation, Efficiency and Load Regulation).

3. Transient Response:

   Specifies Normal, Fast, Slow or Custom transient response. For Custom, the voltage gain bandwidth, compensation frequency and pole-zero ratio are applied (Line Regulation, Efficiency and Load Regulation).

4. Power ON Output Function, Level and Limit:

   Specifies whether the source powers on the DUT as DC voltage or DC current, with the corresponding level and limit. Used in the Power ON mode of operation (Efficiency and Load Regulation).

## Load configuration

1. Current Level Range:

   Specifies the current level range of the ganged load (Line Regulation, Efficiency and Load Regulation).

2. Limit Symmetry, Voltage Limit Low / High:

   Specifies whether the voltage limit is Symmetric or Asymmetric, with the low and high values as for the source current limit (Line Regulation, Efficiency and Load Regulation).

3. Transient Response:

   Same options as the source. For Custom, the current gain bandwidth, compensation frequency and pole-zero ratio are applied (Line Regulation, Efficiency and Load Regulation).

4. Maximum Current per Load:

   Specifies the maximum current of each load channel. The measurement fails if the load sweep current or the current level range exceeds what the selected loads can support (all loads in Parallel, one load in Series). The number of loads used is reported as an output (Efficiency and Load Regulation).
