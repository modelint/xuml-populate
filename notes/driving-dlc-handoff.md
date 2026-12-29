# Handoff from the driving DLC project

Session notes, December 28, 2026

## The driving models have moved

The driving case study is now maintained in [driving-dlc](https://github.com/modelint/driving-dlc), under `models/driving`.
Edit the models there.

- `input/driving` here was replaced by a relative symbolic link, `../../DrivingDLC/models/driving`
  (`input` was renamed to `models` in DrivingDLC after the move).
- Nothing has been committed. Git shows the 25 old files as deleted and the link as untracked. The old files are in the
  history as of `4285a7e`, which is pushed to `refine`.
- The link is expected to move to an untracked directory. `working/` is already ignored and is at the same depth as `input/`,
  so the relative path works there unchanged.
- `git restore input/driving` brings the old files back. Move the link first.

## PyPI 1.1.0 can't populate the driving class models

Tested in a clean Python 3.13 environment with only the two class models and `system.yaml`. Both parse, then:

1. **Derived attributes.** `Attribute.populate` raises `IncompleteActionException`, "Handle derived attribute population later
   in Attribute". `ego.xcm` has three derived attributes.
2. **Imported classes.** With those attributes made ordinary in a scratch copy, it fails with a duplicate tuple for
   `Driving Lane`, which `ego` imports from `road`.

Both are already fixed on `refine`, in `749992d` and `9160ff9` (December 12). `4285a7e` populates all 22 classes, 19
relationships, 2 subsystems and 3 derived attributes.

**Suggested:** publish a new release from `refine`. The version there is still 1.1.0, the same as on PyPI, so it needs a bump.
Before releasing, run the test suite and populate the elevator example. Neither was done in this session.

## Undefined destination state gives a bare KeyError

With the state models included, `popsystem -s driving -A` at `4285a7e` fails with:

    File ".../populate/state_model.py", line 234, in __init__
        signum = self.signums[t.to_state]
    KeyError: 'Reject lane change'

The model is at fault: `evtrav.xsm` has a transition to a state that isn't defined. It will be fixed in driving-dlc. But the
message doesn't name the state model, the state or the event, so the source is hard to find.

**Suggested:** check that each transition's destination state is defined, and report the class, state, event and missing
destination.

## Minor: misleading warning

Each run logs a warning that `system.yaml` "is not a directory -- skipping". It is an expected file, so it could be skipped
silently.
