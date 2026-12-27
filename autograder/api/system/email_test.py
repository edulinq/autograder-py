import typing

import edq.util.crypto

import autograder.api.config
import autograder.api.system.email
import autograder.model.config
import autograder.testing.server

class TestSystemEmail(autograder.testing.server.ServerTest):
    """ Test emailing server users. """

    def test_base(self) -> None:
        """ Test base functionality. """

        # [(config (and overrides), kwargs, expected, error substring), ...]
        test_cases: typing.List[typing.Tuple[
            autograder.model.config.Config,
            typing.Dict[str, typing.Any],
            typing.Any,
            typing.Union[str, None],
        ]] = [
            # Base
            (
                autograder.model.config.Config(
                    auth_user = 'server-admin@test.edulinq.org',
                    auth_pass = edq.util.crypto.Secret('server-admin'),

                    dry_run = True,
                    email_html = False,

                    to = [
                        'user',
                    ],
                    subject = 'Test Subject',
                ),
                {},
                {
                    "bcc": [],
                    "cc": [],
                    "to": [
                        "course-admin@test.edulinq.org",
                        "course-grader@test.edulinq.org",
                        "course-other@test.edulinq.org",
                        "course-owner@test.edulinq.org",
                        "course-student@test.edulinq.org",
                        "extra-course-student-1@test.edulinq.org",
                        "extra-course-student-2@test.edulinq.org",
                        "extra-course-student-3@test.edulinq.org",
                        "extra-course-student-4@test.edulinq.org",
                        "server-user@test.edulinq.org"
                    ]
                },
                None,
            ),

            # Insufficient Permissions
            (
                autograder.model.config.Config(
                    auth_user = 'server-user@test.edulinq.org',
                    auth_pass = edq.util.crypto.Secret('server-user'),

                    dry_run = True,
                    email_html = False,

                    to = [
                        'server-user@test.edulinq.org',
                    ],
                    subject = 'Test Subject',
                ),
                {},
                None,
                'insufficient permissions',
            ),
        ]

        self.base_api_test(autograder.api.system.email.send, test_cases)
