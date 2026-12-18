# Driving Lane Change

*Driving Lane Change State Machine Diagram — version 5.3.2, December 17, 2026*

<!-- generated from dlc.xsm - do not edit -->

Instances are created into **Start monitoring target lane** by the `Shift lane` event.

Rows are the wait states. A cell marked **?** is an interaction event with no declared response — it defaults to can't happen, but nobody has said why. A blank cell is a completion event that cannot be received here.

The transient states — `Start monitoring target lane`, `Stop monitoring target lane`, `Start inhibit phase`, `Verify lane`, `Successful lane change` *(deletion)*, `Target closed during indication`, `Flag unsafe lane change`, `Flag lingering cross`, `Flag delayed maneuver postindication`, `Flag delayed maneuver inhibit successive`, `Stalled crossing` *(deletion)*, `Timeout before entry`, `Abort before entry`, `Target lane unavailable`, `Not enough time during preindication`, `Abort during preindication`, `Aborted crossing`, `Cancel precross`, `Lane change timed out after preindication`, `Cancel delayed cross`, `Abort during precross`, `Back in source lane` *(deletion)*, `Pre cross fail` *(deletion)*, `Cross during postindication` *(deletion)*, `Post crossing abort` *(deletion)*, `Inhibit preemption` *(deletion)*, `Cross during successive lane change inhibit period` *(deletion)*, `Ended up in wrong lane` *(deletion)* — accept only their own completion event; every other event can't happen.

## State transition table

| | Target lane open | Abort | Target lane closed | Crossing | Crossing completed | In source lane | Lane change timeout | Target opening timeout | Adequate indication | Crossing timeout | Indication complete | Inhibit released |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **WAITING FOR ENTRY SPACE** | **INTENT PREINDICATION** | **Abort before entry** | can't happen | **Flag unsafe lane change** | can't happen | can't happen | **Timeout before entry** | **Target lane unavailable** | ignore | can't happen | can't happen | can't happen |
| **INTENT PREINDICATION** | can't happen | **Abort during preindication** | **Target closed during indication** | **Flag unsafe lane change** | can't happen | can't happen | **Not enough time during preindication** | ignore | **PRE CROSS MANEUVER** | can't happen | can't happen | can't happen |
| **PRE CROSS MANEUVER** | can't happen | **Abort during precross** | **Aborted crossing** | **CROSSING** | can't happen | can't happen | **Lane change timed out after preindication** | ignore | can't happen | **Cancel delayed cross** | can't happen | can't happen |
| **CROSSING** | ignore | **Aborted crossing** | **Aborted crossing** | can't happen | **Stop monitoring target lane** | can't happen | **Stalled crossing** | ignore | can't happen | **Flag lingering cross** | can't happen | can't happen |
| **INTENT POSTINDICATION** | can't happen | **Post crossing abort** | can't happen | **Cross during postindication** | can't happen | can't happen | **Flag delayed maneuver postindication** | ignore | can't happen | ignore | **Start inhibit phase** | can't happen |
| **INHIBITING SUCCESSIVE LANE CHANGE** | can't happen | **Inhibit preemption** | can't happen | **Cross during successive lane change inhibit period** | can't happen | can't happen | **Flag delayed maneuver inhibit successive** | ignore | can't happen | ignore | can't happen | **Verify lane** |
| **RETURNING TO SOURCE LANE** | can't happen | ignore | can't happen | can't happen | ignore | **Back in source lane** | ignore | ignore | can't happen | ignore | can't happen | can't happen |

`Cancel precross`, `Delayed lane change`, `Escape ok`, `Failed`, `In target lane`, `In wrong lane`, `Inhibit`, `Lingering cross`, `Returning to lane`, `Stay in lane`, `Target lane monitoring stopped`, `Unsafe crossing`, `Wait for next opportunity` are answered only by a transient state, so those columns are omitted.

## Non transition event responses

### WAITING FOR ENTRY SPACE

| Event | Response | Explanation |
|---|---|---|
| Target lane closed | can't happen | Coordination with the external source should be configured to ensure that we can't get two consecutive events of this particular event. So, if we got an open here, it means that it wasn't previously which is really bad, since we shouldn't have gotten into this state in the first place. (Make sure the domain operations/class methods are properly specified/translated) |
| Crossing completed | can't happen | We must be in the source lane upon entry to this state. If we get this event before a Crossing event, then something is wrong. |
| In source lane | can't happen | We must be in the source lane upon entry to this state. If we get this event before a Crossing event, then something is wrong. |
| Adequate indication | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Crossing timeout | can't happen | Delayed event could not have been requested before entering this state. |
| Indication complete | can't happen | Delayed event could not have been requested before entering this state. |
| Inhibit released | can't happen | Delayed event could not have been requested before entering this state. |

### INTENT PREINDICATION

| Event | Response | Explanation |
|---|---|---|
| Target lane open | can't happen | Coordination with the external source should be configured to ensure that we can't get two consecutive events of this particular event. So, if we got an open here, it means that it wasn't previously which is really bad, since we shouldn't have gotten into this state in the first place. (Make sure the domain operations/class methods are properly specified/translated) |
| Crossing completed | can't happen | We must be in the source lane upon entry to this state. If we get this event before a Crossing event, then something is wrong. |
| In source lane | can't happen | We must be in the source lane upon entry to this state. If we get this event before a Crossing event, then something is wrong. |
| Target opening timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Crossing timeout | can't happen | Delayed event could not have been requested before entering this state. |
| Indication complete | can't happen | Delayed event could not have been requested before entering this state. |
| Inhibit released | can't happen | Delayed event could not have been requested before entering this state. |

### PRE CROSS MANEUVER

| Event | Response | Explanation |
|---|---|---|
| Target lane open | can't happen | It had to be open to get us into this state, and if it closes, we leave the state. A second open may indicate a problem in the interface domain operations or a class method. |
| Crossing completed | can't happen | Causality. A crossing event must always precede an 'in the source lane' event. |
| In source lane | can't happen | Causality. A crossing event must always precede an 'in the source lane' event. |
| Target opening timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Adequate indication | can't happen | This delayed event was canceled or expired before entering this state. |
| Indication complete | can't happen | Delayed event could not have been requested before entering this state. |
| Inhibit released | can't happen | Delayed event could not have been requested before entering this state. |

### CROSSING

| Event | Response | Explanation |
|---|---|---|
| Target lane open | ignore | We may have started crossing while the target lane was closed. That has already been flagged as an unsafe lane change, so we can just ignore this event at this point. |
| Crossing | can't happen | We already got the crossing event. It is an error if the source of this event sends more than one prior to initiating another lane change or aborting somehow. |
| In source lane | can't happen | We should end up in the target lane unless we are forced to return in which case we would have gotten an abort or return to source lane first. |
| Target opening timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Adequate indication | can't happen | This delayed event was canceled or expired before entering this state. |
| Indication complete | can't happen | Delayed event could not have been requested before entering this state. |
| Inhibit released | can't happen | Delayed event could not have been requested before entering this state. |

### INTENT POSTINDICATION

| Event | Response | Explanation |
|---|---|---|
| Target lane open | can't happen | Target lane monitoring has been stopped, so this event cannot arrive in this state. |
| Target lane closed | can't happen | Target lane monitoring has been stopped, so this event cannot arrive in this state. |
| Crossing completed | can't happen | We already got that event (duplicates should be screened out). |
| In source lane | can't happen | We can only end up in the source lane via an aborted crossing. |
| Target opening timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Adequate indication | can't happen | This delayed event was canceled or expired before entering this state. |
| Crossing timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Inhibit released | can't happen | Delayed event could not have been requested before entering this state. |

### INHIBITING SUCCESSIVE LANE CHANGE

| Event | Response | Explanation |
|---|---|---|
| Target lane open | can't happen | Target lane monitoring has been stopped, so this event cannot arrive in this state. |
| Target lane closed | can't happen | Target lane monitoring has been stopped, so this event cannot arrive in this state. |
| Crossing completed | can't happen | We already got that event (duplicates should be screened out). |
| In source lane | can't happen | We can only end up in the source lane via an aborted crossing. |
| Target opening timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Adequate indication | can't happen | This delayed event was canceled or expired before entering this state. |
| Crossing timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Indication complete | can't happen | This delayed event was canceled or expired before entering this state. |

### RETURNING TO SOURCE LANE

| Event | Response | Explanation |
|---|---|---|
| Target lane open | can't happen | Target lane monitoring has been stopped, so this event cannot arrive in this state. |
| Abort | ignore | As an abort is effectively in process we can safely ignore this event. |
| Target lane closed | can't happen | Target lane monitoring has been stopped, so this event cannot arrive in this state. |
| Crossing | can't happen | If we are in this state, we know that crossing was never completed. So, at worst, the next event should be a lingering 'Crossing completed'. |
| Crossing completed | ignore | This is a lingering event that may have happened at the same time as an abort or target lane closed. We can safely discard it since we are waiting to find out if we are in the source lane. |
| Lane change timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Target opening timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Adequate indication | can't happen | This delayed event was canceled or expired before entering this state. |
| Crossing timeout | ignore | We can safely ignore a delayed event arriving after it has been canceled. |
| Indication complete | can't happen | Delayed event could not have been requested before entering this state. |
| Inhibit released | can't happen | Delayed event could not have been requested before entering this state. |

