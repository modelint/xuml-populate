"""
scalar_assignment.py – Populate elements of a scalar assignment
"""
# System
import logging
from typing import TYPE_CHECKING
from collections import namedtuple

# Model Integration
from scrall.parse.visitor import Scalar_Assignment_a
from pyral.relvar import Relvar
from pyral.relation import Relation
from pyral.transaction import Transaction

# xUML populate
if TYPE_CHECKING:
    from xuml_populate.populate.activity import Activity
from xuml_populate.config import mmdb
from xuml_metamodel.mmclass_nt import Labeled_Flow_i
from xuml_populate.populate.actions.pass_action import PassAction
from xuml_populate.populate.actions.extract_action import ExtractAction
from xuml_populate.populate.ns_flow import NonScalarFlow
from xuml_populate.populate.flow import Flow
from xuml_populate.populate.actions.aparse_types import (Flow_ap, MaxMult, Content, SMType,
                                                         Boundary_Actions, ActivityType)
from xuml_populate.populate.actions.expressions.scalar_expr import ScalarExpr
from xuml_populate.exceptions.action_exceptions import *
from xuml_populate.populate.actions.write_action import WriteAction

if __debug__:
    from xuml_populate.utility import print_mmdb

_logger = logging.getLogger(__name__)

# Transactions
tr_Migrate = "Migrate to Label"


class ScalarAssignment:
    """
    Break down a scalar assignment statement into action semantics and populate them
    """

    def __init__(self, activity: 'Activity', scalar_assign_parse: Scalar_Assignment_a):
        """

        Args:
            activity: The enclosing activity object
            scalar_assign_parse: A parsed scalar assignment

        Returns
            a list of scalar flows
        """
        self.scalar_assign_parse = scalar_assign_parse
        self.activity = activity
        self.domain = self.activity.domain
        self.anum = self.activity.anum

        self.initial_actions: set[str] = set()  # Actions that initiate some RHS expression
        self.final_actions: set[str] = set()  # Actions that terminate some RHS expression

        # Set the executing or partitioning instance flow
        if self.activity.atype == ActivityType.STATE:
            match self.activity.smtype:
                case SMType.LIFECYCLE:
                    self.input_instance_flow = self.activity.xiflow
                case SMType.MA:
                    self.input_instance_flow = self.activity.piflow
                case SMType.SA:
                    # A single assigner state machine has no executing instance and hence no xi_flow
                    pass
        elif self.activity.atype == ActivityType.METHOD:
            self.input_instance_flow = self.activity.xiflow
        else:
            msg = f"Cannot resolve executing instance flow at {self.activity.activity_path}"
            _logger.error(msg)
            raise ActionException(msg)

    def enum_type(self, lhs_output) -> str | None:
        """
        An enum value doesn't specify its own type, so we get it from the LHS element it is assigned to.

        Args:
            lhs_output: A parsed LHS output, either an attribute or a flow with an optional explicit type

        Returns:
            Name of the explicit type or the type of the attribute, None if there is neither
        """
        if type(lhs_output).__name__ == 'Qualified_Name_a':
            # Attribute of the instance in a labeled flow
            attr_name = lhs_output.aname
            flows = Flow.find_labeled_ns_flow(name=lhs_output.cname, anum=self.anum, domain=self.domain) \
                if lhs_output.cname else []
            class_name = flows[0].tname if len(flows) == 1 else None
        else:
            if lhs_output.exp_type:
                return lhs_output.exp_type.name
            # Attribute of the executing instance, if any
            attr_name = lhs_output.name.name
            class_name = self.input_instance_flow.tname if self.input_instance_flow else None
        if not class_name:
            return None
        R = f"Name:<{attr_name}>, Class:<{class_name}>, Domain:<{self.domain}>"
        attribute_r = Relation.restrict(db=mmdb, relation="Attribute", restriction=R)
        return attribute_r.body[0]['Scalar'] if attribute_r.body else None

    def process(self) -> Boundary_Actions:
        """
        Given a parsed scalar assignment consisting of an LHS and an RHS, populate each component action
        and return the boundary actions.

        We'll need an initial flow, and we'll need to create intermediate instance flows to
        connect the components. The final output flow must be a scalar flow. The associated Scalar determines
        the type of the assignment.

        Returns:
            boundary actions
        """
        # Split of the left and right and sides of the assignment
        lhs = self.scalar_assign_parse.lhs
        rhs = self.scalar_assign_parse.rhs
        cast_type = None
        if type(lhs[0]).__name__ == 'Flow_Output_a':
            fo_type = type(lhs[0].name).__name__
            if fo_type in {'N_a', 'IN_a'} and lhs[0].exp_type:
                cast_type = lhs[0].exp_type.name

        # If there are two labeled flows on the LHS receiving the result of a boolean expression
        # We need a Boolean Partition computation action and later pass it into the Computation Action population
        boolean_partition = True if len(lhs) == 2 and len(rhs) == 1 and type(rhs[0]).__name__ == 'BOOL_a' else False

        # There may be multiple expressions, each producing one or more scalar flows on the rhs
        # We will later ensure that there are an equal number of flow outputs on the lhs so they match up
        rhs_input_flows = []  # Each rhs flow producing scalar flow to be fed into a corresponding lhs flow
        for count, rhs_expr in enumerate(rhs):
            expr_type = cast_type
            if type(rhs_expr).__name__ == 'Enum_a' and len(lhs) == len(rhs):
                expr_type = self.enum_type(lhs[count])
            # Populate the expression and obtain the boundary actions and one or more output scalar flows
            se = ScalarExpr(expr=rhs_expr, input_instance_flow=self.input_instance_flow, activity=self.activity,
                            cast_type=expr_type, bpart=boolean_partition)
            bactions, scalar_flows = se.process()
            self.initial_actions.update(bactions.ain)
            self.final_actions.update(bactions.aout)

            # Were any actions populated for the rhs expression?
            # Save result in a scalar flow / true/false value pair
            if bactions.ain or bactions.aout:
                # Yes, so we know that this input flow was generated by an action
                rhs_input_flows.extend([(f, True) for f in scalar_flows])
            else:
                # No, a labeled flow or value (enum, TRUE/FALSE) is simply being passed along to the lhs
                rhs_input_flows.extend([(f, False) for f in scalar_flows])

        # If we output to a write action, there can only be (for now) a single attribute write destination
        # Which means we can have only one rhs output flow

        # Write to a qualified attribute (flow.attr = input_flow)
        if type(lhs[0]).__name__ == 'Qualified_Name_a':
            if len(lhs) > 1:
                msg = (f"Scalar expr writing to an attribute has more than one LHS output in scalar assignment"
                       f" at {self.activity.activity_path}")
                _logger.error(msg)
                raise ActionException(msg)
            if len(rhs) != 1:
                msg = (f"Scalar expr writing to an attribute requires one RHS input in scalar assignment"
                       f" at {self.activity.activity_path}")
                _logger.error(msg)
                raise ActionException(msg)
            attr_name = lhs[0].aname  # We are writing to this attribute
            qname_iset = lhs[0].iset  # Might be qualified by an iset expression /R4/R7/Cursor.X, for example
            if qname_iset:
                # TODO: Need to handle iset as qualifier in attribute write destination
                msg = (f"Under construction - Need to handle iset as qualifier in attribute write destination"
                       f" at {self.activity.activity_path}")
                _logger.error(msg)
                raise IncompleteActionException(msg)
            else:
                # Qualified by a labeled single instance flow with the target instance of the attribute write action
                si_flow_label = lhs[0].cname  # unfortunate choice of field name, its not a class name
                # There must be a labeled flow
                si_flows = Flow.find_labeled_ns_flow(name=si_flow_label, anum=self.anum, domain=self.domain)
                if len(si_flows) != 1:
                    msg = (f"Input to attribute write action in scalar assignment must be a single scalar flow"
                           f" at {self.activity.activity_path}")
                    _logger.error(msg)
                    raise ActionException(msg)
                target_si_flow = si_flows[0]
                rhs_input = rhs_input_flows[0][0]
                wa = WriteAction(write_to_instance_flow=target_si_flow, value_to_write_flow=rhs_input,
                                 attr_name=attr_name, activity=self.activity)
                write_aid = wa.populate()  # returns the write action id (not used)

                self.final_actions = {write_aid}
                self.initial_actions = {write_aid} if not self.initial_actions else self.initial_actions

                bactions = Boundary_Actions(ain=self.initial_actions, aout=self.final_actions)
                return bactions

        # Pass input from one or more rhs flows to one or more labeled lhs flows
        lhs_output_flow_labels = [n.name.name for n in lhs]

        # There must be a label on the lhs for each scalar output flow
        if len(rhs_input_flows) != len(lhs_output_flow_labels):
            _logger.error(f"LHS provides {len(lhs_output_flow_labels)} labels, but RHS "
                          f"outputs {len(rhs_input_flows)} flows")
            raise ScalarAssignmentFlowMismatch

        # TODO: For each lhs label that explicity specifies a type, verify match with corresponding attribute in flow

        # Now we need to convert the unlabeled non scalar output_flow into one labeled scalar flow per
        # attribute in the output flow header
        # TODO: handle case where lhs is an explicit table assignment
        # Since this is a scalar flow, we need to verify that the output flow is either a single instance or tuple
        # flow with the same number of attributes as the LHS. For now let's ignore explicit typing on the LHS
        # but we need to check that later.
        writing_to_attribute = False  # We use this later when registering the output label
        for count, lhs_label in enumerate(lhs_output_flow_labels):
            # Get the corresponding input_flow and actions
            rhs_flow, rhs_action = rhs_input_flows[count]
            # If the lhs label is the unqualified name of an attribute of the executing instance, we need to write
            # to that attribute and in this case, there is no need for a Labeled Flow

            if self.input_instance_flow:
                R = f"Name:<{lhs_label}>, Class:<{self.input_instance_flow.tname}>, Domain:<{self.activity.domain}>"
                attribute_r = Relation.restrict(db=mmdb, relation="Attribute", restriction=R)
                if attribute_r.body:
                    writing_to_attribute = True
                    wa = WriteAction(write_to_instance_flow=self.input_instance_flow,
                                     value_to_write_flow=rhs_flow,
                                     attr_name=lhs_label, activity=self.activity)
                    write_aid = wa.populate()  # returns the write action id (not used)
                    # Since the write action is on the lhs it is the one and only final boundary action
                    # So we replace whatever action ids might have been assigned to the set
                    self.final_actions = {write_aid}
                    self.initial_actions = {write_aid} if not self.initial_actions else self.initial_actions
                    continue

            # The lhs_label is a labeled output flow

            # Pass flow evaluation
            # If an rhs flow is being assigned to an lhs flow, we need to pass action
            # so that that we can change the label name (one labeled flow in, the other labeled flow out)
            pass_aid = None  # Pass Action id
            if rhs_action:
                # No pass action required since rhs_expr is an action generated flow
                # Relabel or migrate sflow to a labeled flow matching the LHS flow name
                pre_labeled_sflow = Flow.lookup_label(fid=rhs_flow.fid, anum=self.anum, domain=self.domain)
                if pre_labeled_sflow:
                    Flow.relabel_flow(new_label=lhs_label, fid=rhs_flow.fid, anum=self.anum, domain=self.domain)
                else:
                    # Migrate the scalar_flow to a labeled flow
                    Flow.label_flow(label=lhs_label, fid=rhs_flow.fid, anum=self.anum, domain=self.domain)
            else:
                # rhs_flow must be a label or a value
                pa = PassAction(input_fid=rhs_flow.fid, output_flow_label=lhs_label, activity=self.activity)
                pass_aid, pass_output_flow = pa.populate()
                self.initial_actions.add(pass_aid)
                self.final_actions.add(pass_aid)
                # Register the labeled output flow in case we need to merge it into a gate
                self.activity.labeled_outputs[pass_output_flow.fid] = pass_aid

            if not writing_to_attribute and self.final_actions and not pass_aid:
                # If we aren't writing an attr value and an action generated the output scalar
                # we register the output
                if len(self.final_actions) != 1:
                    msg = (f"Expected only one action id as input to flow in scalar assignment for"
                           f"LHS {lhs} in: {self.activity.activity_path}")
                    _logger.error(msg)
                    raise ActionException(msg)
                # Use comma to extract one element from the set
                # (will fail if there are multiple final actions, so we check above)
                self.activity.labeled_outputs[rhs_flow.fid], = self.final_actions

        return Boundary_Actions(ain=self.initial_actions, aout=self.final_actions)
