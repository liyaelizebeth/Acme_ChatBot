import json
from typing import Literal, TypedDict

from redis import Redis
from redis.exceptions import RedisError

from app.config import get_settings


settings = get_settings()


redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
)


Role = Literal["user", "assistant"]


class StoredMessage(TypedDict):
    role: Role
    content: str


def conversation_key(
    username: str,
    conversation_id: str,
) -> str:
    return f"conversation:{username}:{conversation_id}"


def save_message(
    username: str,
    conversation_id: str,
    role: Role,
    content: str,
) -> None:
    key = conversation_key(
        username,
        conversation_id,
    )

    message: StoredMessage = {
        "role": role,
        "content": content,
    }

    try:
        redis_client.rpush(
            key,
            json.dumps(message),
        )

        redis_client.expire(
            key,
            3600,
        )

    except RedisError as exc:
        raise RuntimeError(
            "Unable to save conversation in Redis"
        ) from exc

def get_messages(
    username: str,
    conversation_id: str,
) -> list[StoredMessage]:
    key = conversation_key(
        username,
        conversation_id,
    )

    try:
        values = redis_client.lrange(
            key,
            0,
            -1,
        )

    except RedisError as exc:
        raise RuntimeError(
            "Unable to load conversation from Redis"
        ) from exc

    messages: list[StoredMessage] = []

    for value in values:
        data = json.loads(value)

        if (
            data.get("role") in {"user", "assistant"}
            and isinstance(data.get("content"), str)
        ):
            messages.append(
                {
                    "role": data["role"],
                    "content": data["content"],
                }
            )

    return messages


def clear_conversation(
    username: str,
    conversation_id: str,
) -> bool:
    key = conversation_key(
        username,
        conversation_id,
    )

    try:
        return redis_client.delete(key) > 0

    except RedisError as exc:
        raise RuntimeError(
            "Unable to clear conversation from Redis"
        ) from exc


def check_redis_connection() -> bool:
    try:
        return bool(redis_client.ping())

    except RedisError:
        return False