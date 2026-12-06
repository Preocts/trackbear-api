from __future__ import annotations

import copy
import dataclasses
from typing import Any
from typing import Protocol

import pytest

from trackbear_api import models
from trackbear_api.exceptions import ModelBuildError

from . import test_parameters  # pyrefly: ignore[missing-module-attribute]


class ModelType(Protocol):
    @classmethod
    def build(cls, data: dict[str, Any]) -> ModelType: ...


@pytest.mark.parametrize(
    "model_type",
    (
        models.Project,
        models.ProjectStub,
        models.Goal,
        models.Stat,
        models.Tag,
        models.Tally,
        models.Leaderboard,
        models.LeaderboardExtended,
        models.Member,
        models.Team,
        models.Participant,
        models.Starred,
        models.Participation,
    ),
)
def test_build_model_failure(model_type: type[ModelType]) -> None:
    """Assert expected exception when model is built incorrectly."""
    name = model_type.__name__
    pattern = f"Failure to build the {name} model from the provided data"

    with pytest.raises(ModelBuildError, match=pattern):
        model_type.build({})


@pytest.mark.parametrize(
    "data,model_type",
    (
        (test_parameters.PROJECT_RESPONSE, models.Project),
        (test_parameters.PROJECTSTUB_RESPONSE, models.ProjectStub),
        (test_parameters.GOAL_RESPONSE_THRESHOLD, models.Goal),
        (test_parameters.GOAL_RESPONSE_HABIT_THRESHOLD, models.Goal),
        (test_parameters.GOAL_RESPONSE_HABIT, models.Goal),
        (test_parameters.STAT_RESPONSE, models.Stat),
        (test_parameters.TAG_RESPONSE, models.Tag),
        (test_parameters.TALLY_RESPONSE, models.Tally),
        (test_parameters.MEMBER_RESPONSE, models.Member),
        (test_parameters.TEAM_RESPONSE, models.Team),
        (test_parameters.LEADERBOARD_RESPONSE, models.Leaderboard),
        (test_parameters.LEADERBOARD_EXTENDED_RESPONSE, models.LeaderboardExtended),
        (test_parameters.LEADERBOARD_PARTICIPANT_RESPONSE, models.Participant),
        (test_parameters.STARRED_RESPONSE, models.Starred),
        (test_parameters.PARTICIPATION_RESPONSE, models.Participation),
    ),
)
def test_build_model_success(data: dict[str, Any], model_type: type[ModelType]) -> None:
    """Assert models build correctly."""
    result = model_type.build(data)

    assert isinstance(result, model_type)
    assert dataclasses.is_dataclass(result)
    assert not isinstance(result, type)
    assert dataclasses.asdict(result) == test_parameters.keys_to_snake_case(data)


# TrackBear 1.5.0 removed support for `;` in tag names
def test_tag_fails_with_semicolon() -> None:
    """Assert failure with semi-colon in name."""
    data = copy.deepcopy(test_parameters.TAG_RESPONSE)
    data["name"] = "this;fails"

    with pytest.raises(ModelBuildError):
        models.Tag.build(data)
