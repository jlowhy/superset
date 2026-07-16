# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
from unittest.mock import MagicMock

from click.testing import CliRunner
from pytest_mock import MockerFixture

from superset.cli.sync_subjects import sync_subjects


def _query(results: list[MagicMock] | None = None) -> MagicMock:
    query = MagicMock()
    query.filter.return_value = query
    query.all.return_value = results or []
    return query


def test_sync_subjects_syncs_entities_and_removes_orphans(
    mocker: MockerFixture,
) -> None:
    user_model = MagicMock()
    role_model = MagicMock()
    group_model = MagicMock()
    security_manager = MagicMock(
        user_model=user_model,
        role_model=role_model,
        group_model=group_model,
    )
    mocker.patch("superset.extensions.security_manager", security_manager)

    users = [MagicMock(), MagicMock()]
    roles = [MagicMock()]
    groups = [MagicMock(), MagicMock()]
    orphaned_users = [MagicMock()]
    orphaned_roles = [MagicMock()]
    orphaned_groups = [MagicMock()]

    session = MagicMock()
    session.query.side_effect = [
        _query(users),
        _query(roles),
        _query(groups),
        _query(orphaned_users),
        MagicMock(),
        _query(orphaned_roles),
        MagicMock(),
        _query(orphaned_groups),
        MagicMock(),
    ]
    db = MagicMock(session=session)
    mocker.patch("superset.db", db)

    sync_user = mocker.patch("superset.subjects.sync.sync_user_subject")
    sync_role = mocker.patch("superset.subjects.sync.sync_role_subject")
    sync_group = mocker.patch("superset.subjects.sync.sync_group_subject")

    result = CliRunner().invoke(sync_subjects)

    assert result.exit_code == 0, result.output
    assert sync_user.call_args_list == [mocker.call(user) for user in users]
    assert sync_role.call_args_list == [mocker.call(role) for role in roles]
    assert sync_group.call_args_list == [mocker.call(group) for group in groups]
    assert session.delete.call_args_list == [
        mocker.call(subject)
        for subject in orphaned_users + orphaned_roles + orphaned_groups
    ]
    session.commit.assert_called_once_with()
    assert "Synced 2 user subjects." in result.output
    assert "Synced 1 role subjects." in result.output
    assert "Synced 2 group subjects." in result.output
    assert "Removed 3 orphaned subjects." in result.output
    assert "Subject sync complete." in result.output


def test_sync_subjects_skips_groups_when_group_model_is_unavailable(
    mocker: MockerFixture,
) -> None:
    user_model = MagicMock()
    role_model = MagicMock()

    class SecurityManager:
        @property
        def user_model(self) -> MagicMock:
            return user_model

        @property
        def role_model(self) -> MagicMock:
            return role_model

        @property
        def group_model(self) -> MagicMock:
            raise RuntimeError("group table unavailable")

    mocker.patch("superset.extensions.security_manager", SecurityManager())

    session = MagicMock()
    session.query.side_effect = [
        _query(),
        _query(),
        _query(),
        MagicMock(),
        _query(),
        MagicMock(),
    ]
    db = MagicMock(session=session)
    mocker.patch("superset.db", db)

    sync_group = mocker.patch("superset.subjects.sync.sync_group_subject")

    result = CliRunner().invoke(sync_subjects)

    assert result.exit_code == 0, result.output
    sync_group.assert_not_called()
    session.delete.assert_not_called()
    session.commit.assert_called_once_with()
    assert "Group table not found, skipping group sync." in result.output
    assert "Subject sync complete." in result.output
