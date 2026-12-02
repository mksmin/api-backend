from faststream.rabbit import RabbitBroker
from faststream.rabbit import RabbitQueue

from schemas.email import EmailTask


async def publish_email_task(
    broker: RabbitBroker,
    task: EmailTask,
) -> None:
    queue = RabbitQueue(
        "email.send",
        durable=True,
    )

    await broker.declare_queue(
        queue,
    )

    await broker.publish(
        task.model_dump(
            mode="json",
        ),
        queue=queue.name,
        persist=True,
        mandatory=True,
        timeout=5.0,
        message_id=task.id,
    )
