""" test_parse.py -- Test successful parsing of *.op files """

import pytest
from pathlib import Path
from op2_parser.op_parser import OpParser

operations_path = (Path(__file__).parent / "domains" / "elevator" / "elevator-management" / "elevator"
                   / "external" / "CABIN")

operations = [
    "arrived-at-floor",
    "goto-floor",
]

@pytest.mark.parametrize("op", operations)
def test_ops_pdf(op):

    input_path = operations_path / f"{op}.op"
    result = OpParser.parse_file(file_input=input_path, debug=False)
    assert result
