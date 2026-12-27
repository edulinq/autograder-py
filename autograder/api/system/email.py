"""
Send an email to server users.
"""

import typing

import autograder.api.common
import autograder.api.config
import autograder.model.config

API_ENDPOINT: str = 'system/email'
API_WRITE: bool = True
API_PARAMS: typing.List[autograder.api.config.APIParam] = [
    autograder.api.config.PARAM_SERVER,
    autograder.api.config.PARAM_USER_EMAIL,
    autograder.api.config.PARAM_USER_PASS,

    autograder.api.config.PARAM_DRY_RUN,

    autograder.api.config.PARAM_EMAIL_SERVER_TO,
    autograder.api.config.PARAM_EMAIL_SERVER_CC,
    autograder.api.config.PARAM_EMAIL_SERVER_BCC,
    autograder.api.config.PARAM_EMAIL_SUBJECT,
    autograder.api.config.PARAM_EMAIL_BODY,
    autograder.api.config.PARAM_EMAIL_HTML,
]

def send(config: autograder.model.config.Config, **kwargs: typing.Any) -> typing.Dict[str, typing.Any]:
    """ Send a request to the autograder. """

    return autograder.api.common.make_api_request(API_ENDPOINT, config, API_PARAMS, write = API_WRITE, **kwargs)
