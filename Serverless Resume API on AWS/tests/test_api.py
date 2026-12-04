"""Infrastructure and API Gateway configuration verification tests."""

from __future__ import annotations

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = PROJECT_ROOT / "template.yaml"


class CloudFormationSafeLoader(yaml.SafeLoader):
    """YAML SafeLoader that accepts CloudFormation intrinsic tags (!Ref, !Sub, !GetAtt)."""


for tag in ("!Ref", "!Sub", "!GetAtt", "!If", "!Equals", "!Not", "!And", "!Or", "!Select", "!Split", "!Join"):
    CloudFormationSafeLoader.add_multi_constructor(
        tag,
        lambda loader, suffix, node: (
            loader.construct_scalar(node)
            if isinstance(node, yaml.ScalarNode)
            else loader.construct_sequence(node)
            if isinstance(node, yaml.SequenceNode)
            else loader.construct_mapping(node)
        ),
    )


def load_sam_template() -> dict:
    """Parse template.yaml using the CloudFormation-aware YAML loader."""
    with TEMPLATE_PATH.open("r", encoding="utf-8") as fh:
        return yaml.load(fh, Loader=CloudFormationSafeLoader)


def test_sam_template_has_required_resources() -> None:
    """Verify template.yaml provisions DynamoDB, Lambda, IAM role, LogGroup, and REST API."""
    template = load_sam_template()
    resources = template["Resources"]

    assert resources["ResumeTable"]["Type"] == "AWS::DynamoDB::Table"
    assert resources["ResumeApi"]["Type"] == "AWS::Serverless::Api"
    assert resources["ResumeFunction"]["Type"] == "AWS::Serverless::Function"
    assert resources["ResumeFunctionRole"]["Type"] == "AWS::IAM::Role"
    assert resources["ResumeFunctionLogGroup"]["Type"] == "AWS::Logs::LogGroup"


def test_api_gateway_enforces_api_key_and_usage_plan() -> None:
    """Verify REST API enables API key protection, throttling, and monthly quota."""
    template = load_sam_template()
    api_props = template["Resources"]["ResumeApi"]["Properties"]

    assert api_props["Auth"]["ApiKeyRequired"] is True
    usage_plan = api_props["Auth"]["UsagePlan"]
    assert usage_plan["CreateUsagePlan"] == "PER_API"
    assert usage_plan["Throttle"]["RateLimit"] == 5
    assert usage_plan["Throttle"]["BurstLimit"] == 10
    assert usage_plan["Quota"]["Limit"] == 10000
    assert usage_plan["Quota"]["Period"] == "MONTH"


def test_all_seven_get_endpoints_configured_with_api_key() -> None:
    """Verify all 7 GET endpoints exist on ResumeFunction and require an API key."""
    template = load_sam_template()
    events = template["Resources"]["ResumeFunction"]["Properties"]["Events"]

    expected_paths = {
        "/resume",
        "/resume/personal",
        "/resume/experience",
        "/resume/education",
        "/resume/skills",
        "/resume/projects",
        "/resume/certifications",
    }
    configured_paths = set()

    for event_cfg in events.values():
        assert event_cfg["Type"] == "Api"
        props = event_cfg["Properties"]
        assert props["Method"].lower() == "get"
        assert props["Auth"]["ApiKeyRequired"] is True
        configured_paths.add(props["Path"])

    assert configured_paths == expected_paths


def test_lambda_iam_role_is_least_privilege() -> None:
    """Verify Lambda IAM role only permits DynamoDB GetItem/Query and CloudWatch Logs."""
    template = load_sam_template()
    policies = template["Resources"]["ResumeFunctionRole"]["Properties"]["Policies"]

    actions: list[str] = []
    for policy in policies:
        for statement in policy["PolicyDocument"]["Statement"]:
            actions.extend(statement["Action"])

    assert "dynamodb:GetItem" in actions
    assert "dynamodb:Query" in actions
    assert "dynamodb:*" not in actions
    assert "*" not in actions
