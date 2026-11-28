## The problem: messages that must arrive on time

In the Industrial Internet of Things (IIoT), a control message that arrives late is as harmful as a lost one [1]. A sensor measuring the pressure of a valve, for instance, must deliver its reading before the controller takes its next decision.

**TSCH** (*Time-Slotted Channel Hopping*) is the medium access layer of WirelessHART and 6TiSCH [2]. It works as follows:
- time is divided into **slots** of fixed length, and transmissions use several **channels**, hopping among them;
- a **central network manager** computes the routes and the transmission schedule in advance.

Because the manager computes everything before operation, it can verify whether **every flow will meet its deadline**. If so, the flow set is **schedulable**.

### Why routing matters

All traffic goes to the **gateway**, which connects the wireless network to the plant. Routes therefore tend to **share the nodes around the gateway**, and a node cannot transmit and receive at the same time: every shared node forces transmissions to be serialized. This delay is the **transmission-conflict demand**, and adding channels does not reduce it.

> In the sparsest network evaluated, with eight flows, increasing the number of channels from 8 to 16 raises the schedulability ratio only from 0.93 to 0.96, whereas changing the routing raises it from 0.36 to 0.93.

Research in the area has improved this performance mainly through **schedulers** and increasingly accurate **schedulability tests** [3]–[5]. Routing has received far less attention, although it is the decision that most directly determines how many nodes the flows share. **Minimal-overlap (MO) routing** [7] opened this line of research, and this work continues it.

### Contributions of this work

1. An **open replication** of MO and a study of its penalty factor $\psi$, which controls **convergence speed**, not route quality.
2. The **exact distance** between MO and the minimum number of overlaps, measured with integer programming (MILP).
3. **MO-ACS**, an Ant Colony System refinement that closes this gap and improves schedulability.
4. The extension to **multiple gateways** and a **Python engine validated** against MATLAB, which is the engine used by this simulator.
