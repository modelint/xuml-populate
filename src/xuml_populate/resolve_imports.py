"""
resolve_imports.py – Merge a domain's subsystem class models into a single class model

A domain is defined by one coherent class model. Subsystems, and the classes they import from one another,
exist only to make a large domain manageable for humans. So before population we resolve every imported class
to the class defined (at home) in its named subsystem and discard the imported copy. The defining subsystem
is ground truth.

This step works only on parsed content. Nothing is populated here.
"""

# System
import logging
from typing import NamedTuple

# xUML Populate
from xuml_populate.exceptions.mp_exceptions import DomainModelResolution

_logger = logging.getLogger(__name__)


class OwnedElement(NamedTuple):
    """A parsed class or relationship together with the subsystem that defines it"""
    subsystem: str
    record: dict


def _id_tags(attr: dict) -> set:
    """Identifier participation of a parsed attribute as a comparable set"""
    return {(i.number, i.superid) for i in attr.get('I', [])}


def resolve_imports(domain: str, subsystems: dict) -> tuple[list[OwnedElement], list[OwnedElement]]:
    """
    Resolve all imported classes in a domain and verify that each subsystem element lives in its home subsystem.

    Args:
        domain: Name of the domain
        subsystems: Parsed subsystem content keyed by subsystem name, each with
            'class_model', 'methods' and 'state_models' entries

    Returns:
        All home classes and all relationships in the domain, each tagged with its defining subsystem

    Raises:
        DomainModelResolution: listing every problem found
    """
    errors: list[str] = []
    classes: list[OwnedElement] = []
    rels: list[OwnedElement] = []
    home: dict[str, OwnedElement] = {}  # Home classes keyed by class name
    rnum_home: dict[str, str] = {}  # Defining subsystem keyed by rnum
    imports: list[OwnedElement] = []

    # Separate home classes from imports and gather all relationships
    for sname, content in subsystems.items():
        cm = content['class_model']
        for c in cm.classes:
            if 'import' in c:
                imports.append(OwnedElement(sname, c))
                continue
            if c['name'] in home:
                errors.append(f"Class [{c['name']}] is defined in both subsystem [{home[c['name']].subsystem}] "
                              f"and subsystem [{sname}]. Define it in one and import it in the other.")
                continue
            home[c['name']] = OwnedElement(sname, c)
            classes.append(home[c['name']])
        for r in cm.rels:
            if r['rnum'] in rnum_home:
                errors.append(f"Relationship [{r['rnum']}] is defined in both subsystem [{rnum_home[r['rnum']]}] "
                              f"and subsystem [{sname}].")
                continue
            rnum_home[r['rnum']] = sname
            rels.append(OwnedElement(sname, r))

    # Each import must match a class defined in the named subsystem
    for sname, c in imports:
        cname, src = c['name'], c['import']
        where = f"Imported class [{cname}] in subsystem [{sname}]"
        if src not in subsystems:
            errors.append(f"{where} names subsystem [{src}], which is not defined in domain [{domain}].")
            continue
        h = home.get(cname)
        if not h or h.subsystem != src:
            found = f" It is defined in subsystem [{h.subsystem}]." if h else ""
            errors.append(f"{where}: subsystem [{src}] does not define class [{cname}].{found}")
            continue
        if c.get('alias'):
            _logger.info(f"{where}: alias [{c['alias']}] ignored, home class alias applies")
        home_attrs = {a['name']: a for a in h.record['attributes']}
        for a in c['attributes']:
            ha = home_attrs.get(a['name'])
            if not ha:
                errors.append(f"{where}: attribute [{a['name']}] is not defined on the home class.")
                continue
            if a.get('type') and ha.get('type') and a['type'] != ha['type']:
                errors.append(f"{where}: attribute [{a['name']}] has type [{a['type']}], "
                              f"but the home class says [{ha['type']}].")
            # An import is a partial view (typically just the primary identifier), so it may show
            # a subset of an attribute's identifier tags, but never one the home class lacks
            if extra := _id_tags(a) - _id_tags(ha):
                tags = ', '.join(f"I{n if n > 1 else ''}" for n, _ in sorted(extra))
                errors.append(f"{where}: attribute [{a['name']}] is tagged {{{tags}}}, "
                              f"which the home class does not have.")
        _logger.info(f"{where} resolved to subsystem [{src}]")

    # Methods and state models belong to the subsystem that defines their class or relationship
    for sname, content in subsystems.items():
        for mname, m in content['methods'].items():
            h = home.get(m.class_name)
            if not h or h.subsystem != sname:
                found = f"subsystem [{h.subsystem}]" if h else "no subsystem"
                errors.append(f"Method [{m.class_name}.{m.method}] is in subsystem [{sname}], "
                              f"but its class is defined in {found}.")
        for smname, sm in content['state_models'].items():
            if sm.lifecycle:
                h = home.get(sm.lifecycle)
                if not h or h.subsystem != sname:
                    found = f"subsystem [{h.subsystem}]" if h else "no subsystem"
                    errors.append(f"Lifecycle [{sm.lifecycle}] is in subsystem [{sname}], "
                                  f"but its class is defined in {found}.")
            elif sm.assigner_rnum:
                rs = rnum_home.get(sm.assigner_rnum)
                if rs != sname:
                    found = f"subsystem [{rs}]" if rs else "no subsystem"
                    errors.append(f"Assigner [{sm.assigner_rnum}] is in subsystem [{sname}], "
                                  f"but its relationship is defined in {found}.")

    if errors:
        for e in errors:
            _logger.error(e)
        raise DomainModelResolution(domain=domain, errors=errors)

    return classes, rels
