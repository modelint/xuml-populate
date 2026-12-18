# Multi Lane Maneuver

*Multi Lane Maneuver State Machine Diagram — version 1.0.2, December 16, 2026*

<!-- generated from mlm.xsm - do not edit -->

Instances are created into **Set maneuver direction** by the `Get into lane` event.

Rows are the wait states. A cell marked **?** is an interaction event with no declared response — it defaults to can't happen, but nobody has said why. A blank cell is a completion event that cannot be received here.

The transient states — `Set maneuver direction`, `Initialize next maneuver`, `Successful multi lane maneuver` *(deletion)*, `Unsuccessful multi lane maneuver` *(deletion)* — accept only their own completion event; every other event can't happen.

## State transition table

| | Lane changed | Cannot complete |
|---|---|---|
| **CHANGING DRIVING LANE** | **Initialize next maneuver** | **Unsuccessful multi lane maneuver** |

`Start maneuver`, `Already there`, `Lane change in process`, `Abort requested`, `Success` are answered only by a transient state, so those columns are omitted.

## Non transition event responses

### CHANGING DRIVING LANE

*Every event is either a transition or a systematic can't happen.*

