"""
domain.py – Process parsed domain to populate the metamodel db
"""

# System
import logging
from typing import Dict
from contextlib import redirect_stdout  # For diagnostics

# Model Integration
from pyral.transaction import Transaction
from pyral.relvar import Relvar
from pyral.relvar import Relation  # For debugging

# xUML Populate
from xuml_populate.config import mmdb
from xuml_populate.populate.actions.aparse_types import Method_Output_Type
from xuml_populate.populate.attribute import Attribute
from xuml_populate.populate.mm_class import MMclass
from xuml_populate.populate.method import Method
from xuml_populate.populate.relationship import Relationship
from xuml_populate.populate.lineage import Lineage
from xuml_populate.populate.subsystem import Subsystem
from xuml_populate.populate.state_model import StateModel
from xuml_populate.populate.ee import EE
from xuml_populate.populate.external_event import ExternalEvent
from xuml_populate.populate.external_operation import ExternalOperation
from xuml_metamodel.mmclass_nt import Domain_i, Modeled_Domain_i, Domain_Partition_i, Subsystem_i

if __debug__:
    from xuml_populate.utility import print_mmdb

_logger = logging.getLogger(__name__)

# Transactions
tr_Modeled_Domain = "Modeled Domain"

class Domain:
    """
    Populate all relevant Domain relvars
    """
    def __init__(self, domain: str, content: Dict, parse_actions: bool, verbose: bool):
        """
        Insert all user model elements in this Domain into the corresponding Metamodel classes.

        :param domain:  The name of the domain extracted from the content
        :param content:  The parsed content of the domain
        """
        _logger.info(f"Populating modeled domain [{domain}]")

        self.name = domain
        self.subsystem_counter = {}
        self.types = None
        self.parse_actions = parse_actions
        self.methods: dict[str, Method] = {}  # Methods keyed by activity number
        self.state_models = []
        self.unpopulated_ees = {}  # EEs encountered in the external yaml file, but without any explicit ops/services

        _logger.info(f"Transaction open: domain and subsystems [{domain}]")
        Transaction.open(db=mmdb, name=tr_Modeled_Domain)

        # System should already have populated the Domain as a Realized Domain by default
        # So in this transaction we are migrating it to a Modeled Domain
        Relvar.deleteone(db=mmdb, relvar_name='Realized Domain', tid={'Name': domain}, tr=tr_Modeled_Domain)
        Relvar.insert(db=mmdb, tr=tr_Modeled_Domain, relvar='Modeled_Domain', tuples=[
            Modeled_Domain_i(Name=domain),
            ])
        for subsys_parse in content['subsystems'].values():
            subsys = subsys_parse['class_model'].subsystem
            Relvar.insert(db=mmdb, tr=tr_Modeled_Domain, relvar='Subsystem', tuples=[
                Subsystem_i(Name=subsys['name'], First_element_number=subsys['range'][0],
                            Domain=domain, Alias=subsys['alias']),
            ])
            Relvar.insert(db=mmdb, tr=tr_Modeled_Domain, relvar='Domain_Partition', tuples=[
                Domain_Partition_i(Number=subsys['range'][0], Domain=domain)
            ])
        Transaction.execute(db=mmdb, name=tr_Modeled_Domain)
        _logger.info(f"Transaction closed: domain and subsystems [{domain}]")

        # Subsystem numbering (cnums) for each subsystem keyed by subsystem name
        subsystems = {name: Subsystem(subsys_parse=s['class_model'].subsystem)
                      for name, s in content['subsystems'].items()}

        # Imports have been resolved into a single domain class model (see resolve_imports.py)
        # Each element remains numbered within the subsystem that defines it.
        # All classes in every subsystem must exist before any relationship, method or state model
        # refers to them, so we populate in phases across the whole domain.
        _logger.info("Populating classes")
        for sname, c in content['classes']:
            MMclass.populate(domain=domain, subsystem=subsystems[sname], record=c)

        _logger.info("Populating relationships")
        for sname, r in content['rels']:
            Relationship.populate(domain=domain, subsystem=subsystems[sname], record=r)

        for sname, subsys_parse in content['subsystems'].items():
            subsys = subsystems[sname]

            # Insert methods
            _logger.info("Populating methods")
            for m_parse in subsys_parse['methods'].values():
                # All classes must be populated first, so that parameter types in signatures can be resolved
                # as class or non-class types
                m = Method(domain=self.name, subsys=subsys.name, m_parse=m_parse, parse_actions=parse_actions)
                self.methods[m.anum] = m

            # Insert state models
            _logger.info("Populating state models")
            for sm in subsys_parse['state_models'].values():
                pop_sm = StateModel(subsys=subsys.name, sm=sm, parse_actions=self.parse_actions)
                self.state_models.append(pop_sm)

        _logger.info("Resolving attribute types")
        Attribute.ResolveAttrTypes(domain=domain)

        _logger.info("Populating lineage")
        Lineage.Derive(domain=domain)

        # Populate actions for all Activities

        # For Methods, we must populate activities in two passes

        # This is because a Method might call some other Method using a Method Call Action
        # But we can't complete our population of the Method Call Action beause it populates a relationship
        # to Synchronous Output for a possibly unpopulated Method.

        # The Method Call Action also need to know the output type of its target Method so that it can populate
        # output Data Flows.

        # Fortunately, we gathered the signature data when we populated the Method (minus actions) earlier.
        # Here we assemble the output types into a dictionary that we can use while populating any Method
        # Call Actions to populate any target Method output flows.

        method_output_types = {
            anum: Method_Output_Type(name=m.method_parse.flow_out, mult=m.method_parse.mult_out)
            for anum, m in self.methods.items()
        }

        # Populate all external entities, explicit external services
        for ee, ee_info in content.get('external', {}).get('External Entities', {}).items():

            first_service = True
            events = ee_info.get('external events', [])
            ops = ee_info.get('external operations', [])
            if not events and not ops:
                # This External Entity appears to have no services and cannot be populated now
                # However, it may yet offer implicit services such as state entry implicit external events
                # So we will retain the ee info, but will wait for implicit event/op processing before attempting
                # to populate it
                # If there is no implicit usage, the External Entity will not be populated
                self.unpopulated_ees[ee] = ee_info['service domain']
                continue
            service_domain = ee_info.get('service domain')
            # Open a new EE transaction and insert the EE instance
            EE.populate(name=ee, domain=self.name, service_domain=service_domain)
            for op in ops:
                # TODO: Populate explicit/implicit external operations
                ExternalOperation.populate(ee=ee, domain=self.name, parse=op,
                                           ee_tr=EE.tr if first_service else None)
                first_service = False
            for e in events:
                ExternalEvent.populate_explicit(ee=ee, domain=self.name, ev_name=e['name'],
                                                params=e.get('parameters', {}),
                                                responses = e.get('responses', []),
                                                ee_tr=EE.tr if first_service else None)
                first_service = False

        # If the marking file specified any implicit external events to be triggered by
        # entry into certain states, we organize that data into a dictionary that we can reference
        # when we enter any of the implicitly mapped states
        implicit_state_entry_events = {}
        if state_entry_marks := content.get('mark', {}).get('Implicit', {}).get('state entry to event'):
            for item in state_entry_marks:
                ees = item['to']
                if isinstance(ees, str):
                    ees = [ees]
                event_name = item.get('event', item['state'])  # if no event name specified, use state name
                ExternalEvent.populate_implicit_state_entry_ext_event(
                    ees=ees, state_name=item['state'], event_name=event_name, class_name=item['class'],
                    domain=self.name, unpopulated_ees=self.unpopulated_ees)


        # Populate the action language for each Activity, unless action parsing was suppressed.
        # When suppressed, the model structure (classes, relationships, states, method signatures)
        # is populated, but the actions within each Activity are not.
        if self.parse_actions:
            # First pass: Method action population
            # Here we populate everything except the Method Call Action parameter inputs
            # Note that we inject the method output types
            for anum, m in self.methods.items():
                m.process_execution_units(method_output_types=method_output_types)

            # Second pass: Compute any Method Call population
            for anum, m in self.methods.items():
                m.post_process()

            for s in self.state_models:
                s.process_states(method_output_types=method_output_types)

        # Print out the populated metamodel
        if verbose:
            Relvar.printall(mmdb)
        #
