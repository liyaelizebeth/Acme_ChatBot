import os
import uuid
from typing import Any

import requests
import streamlit as st


API_URL = os.getenv(
    "API_URL",
    "http://localhost:8000",
)

KEYCLOAK_TOKEN_URL = os.getenv(
    "KEYCLOAK_TOKEN_URL",
    (
        "http://localhost:8080/realms/acme/"
        "protocol/openid-connect/token"
    ),
)

KEYCLOAK_CLIENT_ID = os.getenv(
    "KEYCLOAK_CLIENT_ID",
    "acme-ui",
)


class AuthenticationExpiredError(Exception):
    """Raised when the access token is missing, invalid, or expired."""


class AccessForbiddenError(Exception):
    """Raised when the user lacks permission for an operation."""


def authorization_headers(
    access_token: str,
) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {access_token}",
    }


def handle_api_response(
    response: requests.Response,
) -> dict[str, Any]:
    if response.status_code == 401:
        raise AuthenticationExpiredError(
            "Authentication expired"
        )

    if response.status_code == 403:
        raise AccessForbiddenError(
            "Access forbidden"
        )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError(
            "The API response was not a JSON object."
        )

    return data


def login(
    username: str,
    password: str,
) -> dict[str, Any]:
    response = requests.post(
        KEYCLOAK_TOKEN_URL,
        data={
            "client_id": KEYCLOAK_CLIENT_ID,
            "username": username,
            "password": password,
            "grant_type": "password",
        },
        timeout=15,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError(
            "Keycloak returned an invalid response."
        )

    return data


def get_current_user(
    access_token: str,
) -> dict[str, Any]:
    response = requests.get(
        f"{API_URL}/api/me",
        headers=authorization_headers(
            access_token
        ),
        timeout=15,
    )

    return handle_api_response(response)


def send_chat_message(
    message: str,
    access_token: str,
    conversation_id: str,
) -> dict[str, Any]:
    response = requests.post(
        f"{API_URL}/api/chat",
        headers=authorization_headers(
            access_token
        ),
        json={
            "message": message,
            "conversation_id": conversation_id,
        },
        timeout=90,
    )

    return handle_api_response(response)


def clear_conversation_api(
    conversation_id: str,
    access_token: str,
) -> dict[str, Any]:
    response = requests.delete(
        (
            f"{API_URL}/api/conversations/"
            f"{conversation_id}"
        ),
        headers=authorization_headers(
            access_token
        ),
        timeout=15,
    )

    return handle_api_response(response)


def update_issue_api(
    issue_id: int,
    access_token: str,
    status: str | None = None,
    priority: str | None = None,
    comment: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {}

    if status is not None:
        payload["status"] = status

    if priority is not None:
        payload["priority"] = priority

    if comment is not None:
        payload["comment"] = comment

    response = requests.patch(
        f"{API_URL}/api/issues/{issue_id}",
        headers=authorization_headers(
            access_token
        ),
        json=payload,
        timeout=30,
    )

    return handle_api_response(response)


def create_next_action_api(
    issue_id: int,
    action: str,
    access_token: str,
    owner: str | None = None,
) -> dict[str, Any]:
    response = requests.post(
        f"{API_URL}/api/next-actions",
        headers=authorization_headers(
            access_token
        ),
        json={
            "issue_id": issue_id,
            "action": action,
            "owner": owner,
        },
        timeout=30,
    )

    return handle_api_response(response)


def update_next_action_api(
    next_action_id: int,
    access_token: str,
    action: str | None = None,
    owner: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {}

    if action is not None:
        payload["action"] = action

    if owner is not None:
        payload["owner"] = owner

    if status is not None:
        payload["status"] = status

    response = requests.patch(
        (
            f"{API_URL}/api/next-actions/"
            f"{next_action_id}"
        ),
        headers=authorization_headers(
            access_token
        ),
        json=payload,
        timeout=30,
    )

    return handle_api_response(response)


def initialise_session() -> None:
    if "access_token" not in st.session_state:
        st.session_state.access_token = None

    if "username" not in st.session_state:
        st.session_state.username = None

    if "roles" not in st.session_state:
        st.session_state.roles = []

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = str(
            uuid.uuid4()
        )


def log_out() -> None:
    st.session_state.access_token = None
    st.session_state.username = None
    st.session_state.roles = []
    st.session_state.messages = []
    st.session_state.conversation_id = str(
        uuid.uuid4()
    )


def start_new_conversation() -> None:
    st.session_state.messages = []
    st.session_state.conversation_id = str(
        uuid.uuid4()
    )


def handle_expired_session() -> None:
    log_out()

    st.error(
        "Your session expired. "
        "Please sign in again."
    )

    st.stop()


st.set_page_config(
    page_title="ACME AI Assistant",
    page_icon="🤖",
    layout="centered",
)

initialise_session()

st.title(
    "ACME Operations AI Assistant"
)


# ---------------------------------------------------------
# Login
# ---------------------------------------------------------

if not st.session_state.access_token:
    st.subheader("Sign in")

    with st.form("login_form"):
        entered_username = st.text_input(
            "Username"
        )

        entered_password = st.text_input(
            "Password",
            type="password",
        )

        login_submitted = (
            st.form_submit_button(
                "Sign in",
                use_container_width=True,
            )
        )

    if login_submitted:
        username = entered_username.strip()
        password = entered_password

        if not username or not password:
            st.error(
                "Please enter your username "
                "and password."
            )

        else:
            try:
                token_data = login(
                    username=username,
                    password=password,
                )

                access_token = token_data[
                    "access_token"
                ]

                current_user = get_current_user(
                    access_token
                )

                st.session_state.access_token = (
                    access_token
                )

                st.session_state.username = (
                    current_user["username"]
                )

                st.session_state.roles = (
                    current_user.get(
                        "roles",
                        [],
                    )
                )

                start_new_conversation()

                st.success(
                    "Login successful."
                )

                st.rerun()

            except AccessForbiddenError:
                st.error(
                    "Login succeeded, but this "
                    "user does not have a required "
                    "application role."
                )

            except AuthenticationExpiredError:
                st.error(
                    "The login token was rejected "
                    "by the API."
                )

            except requests.HTTPError as exc:
                status_code = (
                    exc.response.status_code
                    if exc.response is not None
                    else None
                )

                if status_code in {400, 401}:
                    st.error(
                        "Invalid username or password."
                    )

                else:
                    st.error(
                        "Keycloak rejected the "
                        "login request."
                    )

            except requests.Timeout:
                st.error(
                    "The login request timed out."
                )

            except requests.RequestException as exc:
                st.error(
                    "Unable to connect to Keycloak "
                    "or the API."
                )

                st.caption(
                    f"Technical detail: {exc}"
                )

            except (
                KeyError,
                TypeError,
                ValueError,
            ):
                st.error(
                    "The authentication service "
                    "returned an unexpected response."
                )

    st.stop()


user_roles = set(
    st.session_state.roles
)


# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------

with st.sidebar:
    st.write(
        "Signed in as "
        f"**{st.session_state.username}**"
    )

    if st.session_state.roles:
        st.caption(
            "Roles: "
            + ", ".join(
                st.session_state.roles
            )
        )
    else:
        st.warning(
            "No application role assigned."
        )

    st.caption(
        "Conversation: "
        f"{st.session_state.conversation_id[:8]}"
    )

    if st.button(
        "New conversation",
        use_container_width=True,
    ):
        try:
            clear_conversation_api(
                conversation_id=(
                    st.session_state.conversation_id
                ),
                access_token=(
                    st.session_state.access_token
                ),
            )

        except (
            requests.RequestException,
            ValueError,
        ):
            # Starting a new local conversation should
            # still work if Redis clearing fails.
            pass

        except AuthenticationExpiredError:
            handle_expired_session()

        start_new_conversation()
        st.rerun()

    if st.button(
        "Log out",
        use_container_width=True,
    ):
        log_out()
        st.rerun()


# ---------------------------------------------------------
# Role summary
# ---------------------------------------------------------

if "admin" in user_roles:
    st.info(
        "Administrator access: customer and issue "
        "data, issue updates, and full next-action "
        "management."
    )

elif "support_user" in user_roles:
    st.info(
        "Support access: customer and issue data, "
        "plus issue updates."
    )

elif "sales_user" in user_roles:
    st.info(
        "Sales access: read-only customer "
        "and issue information."
    )

else:
    st.warning(
        "Your account does not have a recognised "
        "application role."
    )


# ---------------------------------------------------------
# Issue update form
# support_user and admin
# ---------------------------------------------------------

if user_roles.intersection(
    {"support_user", "admin"}
):
    with st.expander(
        "Update issue",
        expanded=False,
    ):
        with st.form(
            "update_issue_form"
        ):
            issue_id = st.number_input(
                "Issue ID",
                min_value=1,
                step=1,
            )

            issue_status = st.selectbox(
                "Status",
                [
                    "No change",
                    "open",
                    "in_progress",
                    "resolved",
                    "closed",
                ],
            )

            issue_priority = st.selectbox(
                "Priority",
                [
                    "No change",
                    "low",
                    "medium",
                    "high",
                    "critical",
                ],
            )

            issue_comment = st.text_area(
                "Update comment"
            )

            issue_update_submitted = (
                st.form_submit_button(
                    "Update issue",
                    use_container_width=True,
                )
            )

        if issue_update_submitted:
            status_value = (
                None
                if issue_status == "No change"
                else issue_status
            )

            priority_value = (
                None
                if issue_priority == "No change"
                else issue_priority
            )

            comment_value = (
                issue_comment.strip()
                or None
            )

            if (
                status_value is None
                and priority_value is None
                and comment_value is None
            ):
                st.warning(
                    "Select a status or priority, "
                    "or enter a comment."
                )

            else:
                try:
                    issue_result = update_issue_api(
                        issue_id=int(issue_id),
                        access_token=(
                            st.session_state.access_token
                        ),
                        status=status_value,
                        priority=priority_value,
                        comment=comment_value,
                    )

                    if issue_result.get(
                        "updated"
                    ):
                        st.success(
                            f"Issue {issue_id} "
                            "updated successfully."
                        )

                        st.json(
                            issue_result
                        )

                    else:
                        st.warning(
                            issue_result.get(
                                "message",
                                (
                                    "The issue was "
                                    "not updated."
                                ),
                            )
                        )

                except AuthenticationExpiredError:
                    handle_expired_session()

                except AccessForbiddenError:
                    st.error(
                        "You do not have permission "
                        "to update issues."
                    )

                except requests.Timeout:
                    st.error(
                        "The issue update timed out."
                    )

                except requests.HTTPError as exc:
                    status_code = (
                        exc.response.status_code
                        if exc.response
                        is not None
                        else None
                    )

                    st.error(
                        "Issue update failed with "
                        f"status {status_code}."
                    )

                except requests.RequestException as exc:
                    st.error(
                        "Unable to update the issue."
                    )

                    st.caption(
                        f"Technical detail: {exc}"
                    )

                except (
                    KeyError,
                    TypeError,
                    ValueError,
                ):
                    st.error(
                        "The issue-update API returned "
                        "an unexpected response."
                    )


# ---------------------------------------------------------
# Create next action form
# admin only
# ---------------------------------------------------------

if "admin" in user_roles:
    with st.expander(
        "Create next action",
        expanded=False,
    ):
        with st.form(
            "create_next_action_form"
        ):
            action_issue_id = (
                st.number_input(
                    "Issue ID",
                    min_value=1,
                    step=1,
                    key=(
                        "create_action_issue_id"
                    ),
                )
            )

            action_text = st.text_area(
                "Next action"
            )

            action_owner = st.text_input(
                "Owner"
            )

            create_action_submitted = (
                st.form_submit_button(
                    "Create next action",
                    use_container_width=True,
                )
            )

        if create_action_submitted:
            cleaned_action = (
                action_text.strip()
            )

            cleaned_owner = (
                action_owner.strip()
                or None
            )

            if not cleaned_action:
                st.warning(
                    "Enter the next-action text."
                )

            else:
                try:
                    create_result = (
                        create_next_action_api(
                            issue_id=int(
                                action_issue_id
                            ),
                            action=cleaned_action,
                            owner=cleaned_owner,
                            access_token=(
                                st.session_state
                                .access_token
                            ),
                        )
                    )

                    if create_result.get(
                        "created"
                    ):
                        st.success(
                            "Next action created "
                            "successfully."
                        )

                        st.json(
                            create_result
                        )

                    else:
                        st.warning(
                            create_result.get(
                                "message",
                                (
                                    "The next action "
                                    "was not created."
                                ),
                            )
                        )

                except AuthenticationExpiredError:
                    handle_expired_session()

                except AccessForbiddenError:
                    st.error(
                        "Only administrators can "
                        "create next actions."
                    )

                except requests.Timeout:
                    st.error(
                        "The request timed out."
                    )

                except requests.HTTPError as exc:
                    status_code = (
                        exc.response.status_code
                        if exc.response
                        is not None
                        else None
                    )

                    st.error(
                        "Next-action creation failed "
                        f"with status {status_code}."
                    )

                except requests.RequestException as exc:
                    st.error(
                        "Unable to create the "
                        "next action."
                    )

                    st.caption(
                        f"Technical detail: {exc}"
                    )

                except (
                    KeyError,
                    TypeError,
                    ValueError,
                ):
                    st.error(
                        "The API returned an "
                        "unexpected response."
                    )


# ---------------------------------------------------------
# Update next action form
# admin only
# ---------------------------------------------------------

if "admin" in user_roles:
    with st.expander(
        "Update next action",
        expanded=False,
    ):
        with st.form(
            "update_next_action_form"
        ):
            next_action_id = st.number_input(
                "Next action ID",
                min_value=1,
                step=1,
            )

            updated_action_text = st.text_area(
                "New action text"
            )

            updated_action_owner = st.text_input(
                "New owner"
            )

            updated_action_status = (
                st.selectbox(
                    "Next-action status",
                    [
                        "No change",
                        "pending",
                        "in_progress",
                        "completed",
                        "cancelled",
                    ],
                )
            )

            update_action_submitted = (
                st.form_submit_button(
                    "Update next action",
                    use_container_width=True,
                )
            )

        if update_action_submitted:
            action_value = (
                updated_action_text.strip()
                or None
            )

            owner_value = (
                updated_action_owner.strip()
                or None
            )

            status_value = (
                None
                if (
                    updated_action_status
                    == "No change"
                )
                else updated_action_status
            )

            if (
                action_value is None
                and owner_value is None
                and status_value is None
            ):
                st.warning(
                    "Enter at least one change."
                )

            else:
                try:
                    update_result = (
                        update_next_action_api(
                            next_action_id=int(
                                next_action_id
                            ),
                            action=action_value,
                            owner=owner_value,
                            status=status_value,
                            access_token=(
                                st.session_state
                                .access_token
                            ),
                        )
                    )

                    if update_result.get(
                        "updated"
                    ):
                        st.success(
                            "Next action updated "
                            "successfully."
                        )

                        st.json(
                            update_result
                        )

                    else:
                        st.warning(
                            update_result.get(
                                "message",
                                (
                                    "The next action "
                                    "was not updated."
                                ),
                            )
                        )

                except AuthenticationExpiredError:
                    handle_expired_session()

                except AccessForbiddenError:
                    st.error(
                        "Only administrators can "
                        "update next actions."
                    )

                except requests.Timeout:
                    st.error(
                        "The request timed out."
                    )

                except requests.HTTPError as exc:
                    status_code = (
                        exc.response.status_code
                        if exc.response
                        is not None
                        else None
                    )

                    st.error(
                        "Next-action update failed "
                        f"with status {status_code}."
                    )

                except requests.RequestException as exc:
                    st.error(
                        "Unable to update the "
                        "next action."
                    )

                    st.caption(
                        f"Technical detail: {exc}"
                    )

                except (
                    KeyError,
                    TypeError,
                    ValueError,
                ):
                    st.error(
                        "The API returned an "
                        "unexpected response."
                    )


# ---------------------------------------------------------
# Existing chat history
# ---------------------------------------------------------

st.divider()
st.subheader("AI assistant")

for stored_message in (
    st.session_state.messages
):
    role = stored_message.get(
        "role",
        "assistant",
    )

    content = stored_message.get(
        "content",
        "",
    )

    with st.chat_message(role):
        st.markdown(content)

        stored_tools = stored_message.get(
            "tools_used",
            [],
        )

        if stored_tools:
            st.caption(
                "Tools used: "
                + ", ".join(stored_tools)
            )


# ---------------------------------------------------------
# Chat
# ---------------------------------------------------------

prompt = st.chat_input(
    "Ask about customers and issues"
)

if prompt:
    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    answer = ""
    tools_used: list[str] = []

    with st.chat_message("assistant"):
        with st.spinner(
            "Checking customer information..."
        ):
            try:
                chat_result = (
                    send_chat_message(
                        message=prompt,
                        access_token=(
                            st.session_state
                            .access_token
                        ),
                        conversation_id=(
                            st.session_state
                            .conversation_id
                        ),
                    )
                )

                answer = chat_result[
                    "answer"
                ]

                tools_used = (
                    chat_result.get(
                        "tools_used",
                        [],
                    )
                )

                st.session_state.conversation_id = (
                    chat_result[
                        "conversation_id"
                    ]
                )

            except AuthenticationExpiredError:
                handle_expired_session()

            except AccessForbiddenError:
                answer = (
                    "You do not have permission "
                    "to use this operation."
                )

            except requests.Timeout:
                answer = (
                    "The request timed out. "
                    "Please try again."
                )

            except requests.HTTPError as exc:
                status_code = (
                    exc.response.status_code
                    if exc.response is not None
                    else None
                )

                answer = (
                    "The API request failed with "
                    f"status {status_code}."
                )

            except requests.RequestException as exc:
                answer = (
                    "The API request failed."
                )

                st.caption(
                    f"Technical detail: {exc}"
                )

            except (
                KeyError,
                TypeError,
                ValueError,
            ):
                answer = (
                    "The API returned an "
                    "unexpected response."
                )

        st.markdown(answer)

        if tools_used:
            st.caption(
                "Tools used: "
                + ", ".join(tools_used)
            )
        else:
            st.caption(
                "Tools used: None"
            )

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "tools_used": tools_used,
        }
    )