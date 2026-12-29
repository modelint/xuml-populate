# Status and next steps

Session notes, December 28, 2026. Start here in a new session.

## Goal

Get the driving models to populate **with actions** (`popsystem` without `-A`), working through the state models one state
at a time. The next model to work on is `evtrav.xsm`, because it blocks every full driving run.

## Where things are

- **Driving models:** the [driving-dlc](https://github.com/modelint/driving-dlc) project, checked out beside this one as
  `DrivingDLC`, on branch `refine`. Edit and commit model changes there. `working/driving` here is a symbolic link to its
  `models/driving`.
- **popsystem:** this project, branch `refine`, pushed through `e820f65`. This note was written after that commit.
- **Environment:** `~/SDEV/Environments/xuml-populate` (Python 3.13). All packages were brought up to date on December 27,
  including xcm-parser 0.4.0, xsm-parser 1.1.0, scrall 0.16.0, mi-pyral 2.14.1, xuml-metamodel 1.0.1 and pytest.
  xuml-populate is an editable install of this project.

Other notes (`working/` is ignored by git, so those exist only on this machine):

| Note | Use it for |
|---|---|
| `notes/driving-dlc-handoff.md` | The move, and suggested popsystem fixes |
| DrivingDLC `notes/project-setup-and-model-consolidation.md` | How the driving project was set up |
| `working/driving-status.md` | Decisions, notation table, loose ends by file, how to work, scrall skill notes |
| `working/xuml-populate-status.md` | Known popsystem code issues and future work |

The two `working/` notes date from December 26. These parts are out of date:

- `input/driving` is now `working/driving`.
- R180 in `ego.xcm` and the signature in `Set destination` are fixed.
- pytest is installed, and the path in `test_parse.py` is fixed.
- xcm-parser is 0.4.0. Everything they list as unpushed or uncommitted has been pushed.

## Verified December 28, after the move

- The driving class models populate: 22 classes, 19 relationships. The `.ral` is identical before and after the move.
- elevator and twosubs populate with actions. Both pytest tests pass, but they only parse two `.op` files.
- Driving with `-A` fails with `KeyError: 'Reject lane change'`, from `evtrav.xsm`.
- Without `evtrav.xsm`, the other three state models populate with `-A` (structure only).

Activities that don't parse, from `working/parse_activities.py`:

| Model | Fail | States |
|---|---|---|
| approach | 1 of 5 | `Request traversal` |
| mlm | 2 of 5 | `Initialize next maneuver`, `Successful multi lane maneuver` |
| evtrav | 4 of 13 | `Set destination`, `Create new approach`, `Turn after stop permitted`, `Cleared intersection` |
| dlc | 24 of 32 | Mostly old cancel, delay, `.cancel` and `DRIVING` notation. See the notation table |

Scrall reports only the first error in each activity, and a clean parse doesn't mean that the names exist in the class model.

## Questions for Leon

1. **evtrav, `Set destination`:** where should `Invalid target lane` go? `Reject lane change` doesn't exist. Either add it or
   return to `DRIVING IN LANE`. The event is also misspelled on that line (`Invalid taget lane`).
2. **evtrav, intersection states:** can everything from `APPROACHING ASSUMING STOP` onward be removed, with the
   `Initially stop` and `Initially go` transitions? Intersection traversal is out of scope. Should any of it stay, such as
   `LANE CHANGE COMPLETING`?
3. **evtrav, `Set destination`:** in the decision's false branch, `Failed traversal ->` has no destination. Should it go to
   the Approach?
4. **mlm, `Successful multi lane maneuver`:** should it indicate `Completion turn signal` rather than `Turn direction`?
   Claude recommends `Completion turn signal`.
5. **mlm, `Initialize next maneuver`:** Leon will supply the traversal that replaces `Adjacent DL( ... )` and `EVTRAV.LCS`.
6. **Completion:** who tells the Approach and the Traveling Ego Vehicle that a maneuver succeeded or failed? Nothing does
   since the ELA signals were removed.

## Next steps

1. Answer questions 1 to 3 and fix `evtrav.xsm`. `Already in target lane` is declared but has no transition, and the new
   lane maneuver signal needs current notation in place of `*>`.
2. Run all four state models with `-A`.
3. Fix `Request traversal` in `approach.xsm` by putting the event parameters on one line.
4. Finish the two mlm states, after questions 4 and 5.
5. Work through `dlc.xsm`, state by state.
6. Add `ego/external/` with both `external.yaml` and `mark.yaml`, and any methods. Then run without `-A`.

### Smaller model items

- `ego.xcm`, R152 constraints: they refer to `OR34/Driving Lane Order`, but the only ordinal relationship is `OR37`, on Lane
  Division. They also say `Driving Lane.Target ...` where the attributes belong to Driving Lane Change, and the second one
  is missing the word "lane".
- `ego.xcm`: `/Inner division traversable` has a default value, which popsystem ignores with a warning because it is derived.
- `ego_lane_change_elements.png` isn't used by any description.

### popsystem items

- Report an undefined destination state with the state model, state and event, instead of a bare `KeyError`.
- Release a new version. PyPI 1.1.0 can't populate the driving class models, and the version here is still 1.1.0.
- Don't warn that `system.yaml` is not a directory.
- Descriptions and images in `.xcm` files are parsed but not populated, since the metamodel has no attributes for them.

## Running things

From the project root:

    E=~/SDEV/Environments/xuml-populate/bin
    $E/python working/parse_activities.py -v working/driving/vehicle-guidance/ego/state-machines/evtrav.xsm
    $E/python ~/.claude/skills/xsm/scripts/check_xsm.py working/driving/vehicle-guidance/ego/state-machines/*.xsm
    $E/python -m pytest

- Run popsystem from a scratch directory, since it writes its output to the current one.
- To leave out some state models, copy the system to a scratch directory and remove them there. Use `cp -RL` with the link.
- Set `PYTHONHASHSEED` to the same value when comparing two runs. Otherwise lineage numbers and some other generated names
  vary from run to run.
