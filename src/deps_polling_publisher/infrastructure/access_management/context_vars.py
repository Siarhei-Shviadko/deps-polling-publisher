import contextvars

from deps_polling_publisher.extras.value_objects import UserValueObject

user: contextvars.ContextVar[UserValueObject] = contextvars.ContextVar("user")
