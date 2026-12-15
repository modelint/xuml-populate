"""
reference.py – Functionality to manage referential attributes
"""

# System
import logging

# Model Integration
from pyral.relation import Relation

# xUML Populate
from xuml_populate.config import mmdb
from xuml_populate.exceptions.class_exceptions import MixedTargetID, ReferenceToNonIdentifier

_logger = logging.getLogger(__name__)

def targetid(ref, rnum: str, domain: str) -> int:
    """
    Return the number of the target class identifier formed by the referenced attributes.

    An attribute may participate in more than one identifier, so we match the referenced attributes
    against each identifier's complete attribute set. They must equal exactly one identifier.

    Args:
        ref: Parsed reference target with 'class' and 'attrs' (the referenced attribute names)
        rnum: Relationship being formalized (for diagnostics)
        domain: Domain name

    Returns:
        The identifier number

    Raises:
        ReferenceToNonIdentifier: Some referenced attribute is not part of any identifier
        MixedTargetID: The referenced attributes do not form a complete identifier
    """
    to_attrs = set(ref['attrs'])
    R = f"Class:<{ref['class']}>, Domain:<{domain}>"
    result = Relation.restrict(db=mmdb, relation='Identifier_Attribute', restriction=R)

    # Attribute set of each identifier of the target class, keyed by identifier number
    id_attrs: dict[int, set[str]] = {}
    for row in result.body:
        id_attrs.setdefault(int(row['Identifier']), set()).add(row['Attribute'])

    if not_id_attrs := to_attrs - set().union(*id_attrs.values()):
        _logger.error(f"On [{rnum}], {ref['class']}.{sorted(not_id_attrs)} is not part of any identifier")
        raise ReferenceToNonIdentifier

    matches = sorted(n for n, attrs in id_attrs.items() if attrs == to_attrs)
    if not matches:
        ids = {n: sorted(a) for n, a in sorted(id_attrs.items())}
        _logger.error(f"On [{rnum}], {ref['class']}.{sorted(to_attrs)} does not form a complete identifier. "
                      f"Identifiers are: {ids}")
        raise MixedTargetID
    return matches[0]

