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

import pytest
from pytest_mock import MockerFixture

from superset.commands.security.reset import ResetSupersetCommand
from superset.connectors.sqla.models import SqlaTable
from superset.key_value.models import KeyValueEntry
from superset.models.core import Database, FavStar
from superset.models.dashboard import Dashboard
from superset.models.slice import Slice
from superset.subjects.models import Subject


def _role(name: str) -> MagicMock:
    role = MagicMock()
    role.name = name
    return role


@pytest.mark.parametrize(
    ("confirm", "user", "message"),
    [
        (False, MagicMock(is_active=True), "Reset aborted."),
        (True, None, "User not found."),
        (True, MagicMock(is_active=False), "User not found."),
    ],
)
def test_reset_superset_validation(
    confirm: bool,
    user: MagicMock | None,
    message: str,
) -> None:
    with pytest.raises(Exception, match=message):
        ResetSupersetCommand(confirm, user).validate()


def test_reset_superset_builds_exclusion_lists() -> None:
    user = MagicMock(is_active=True)

    command = ResetSupersetCommand(
        True,
        user,
        exclude_users="analyst,viewer",
        exclude_roles="Custom,Embedded",
    )

    command.validate()
    assert command._users_to_exclude == ["admin", "analyst", "viewer"]
    assert command._roles_to_exclude == [
        "Admin",
        "Public",
        "Gamma",
        "Alpha",
        "sql_lab",
        "Custom",
        "Embedded",
    ]


def test_reset_superset_deletes_data_and_subjects(mocker: MockerFixture) -> None:
    session = MagicMock()
    db = MagicMock()
    db.session = session
    mocker.patch("superset.commands.security.reset.db", db)

    user_model = MagicMock()
    role_model = MagicMock()
    security_manager = MagicMock(user_model=user_model, role_model=role_model)
    mocker.patch(
        "superset.commands.security.reset.security_manager",
        security_manager,
    )

    log_class = mocker.patch("superset.commands.security.reset.Log")
    audit_log = log_class.return_value

    database = MagicMock()
    removable_user = MagicMock(id=10, roles=[_role("Gamma")])
    admin_user = MagicMock(id=11, roles=[_role("Admin")])
    removable_role = MagicMock(id=20)

    delete_queries = {
        model: MagicMock()
        for model in (SqlaTable, Dashboard, Slice, KeyValueEntry, log_class, FavStar)
    }
    database_query = MagicMock()
    database_query.__iter__.return_value = iter([database])

    users_query = MagicMock()
    users_query.filter.return_value.all.return_value = [removable_user, admin_user]
    roles_query = MagicMock()
    roles_query.filter.return_value.all.return_value = [removable_role]

    user_subject_query = MagicMock()
    role_subject_query = MagicMock()
    subject_queries = iter([user_subject_query, role_subject_query])

    def query(model: object) -> MagicMock:
        if model is Database:
            return database_query
        if model is user_model:
            return users_query
        if model is role_model:
            return roles_query
        if model is Subject:
            return next(subject_queries)
        return delete_queries[model]

    session.query.side_effect = query
    requesting_user = MagicMock(id=1, is_active=True)

    ResetSupersetCommand(True, requesting_user).run()

    for delete_query in delete_queries.values():
        delete_query.delete.assert_called_once_with()
    session.delete.assert_any_call(database)
    session.delete.assert_any_call(removable_user)
    session.delete.assert_any_call(removable_role)
    assert session.delete.call_count == 3

    user_subject_query.filter.return_value.delete.assert_called_once_with(
        synchronize_session=False
    )
    role_subject_query.filter.return_value.delete.assert_called_once_with(
        synchronize_session=False
    )
    log_class.assert_called_once_with(
        action="Factory Reset",
        json="{}",
        user_id=1,
        user=requesting_user,
    )
    session.add.assert_called_once_with(audit_log)
    session.commit.assert_called_once_with()
