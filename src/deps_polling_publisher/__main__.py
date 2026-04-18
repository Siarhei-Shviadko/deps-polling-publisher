import click

from deps_polling_publisher.app import run_polling_publisher


@click.group()
def cli() -> None:
    pass


@cli.command(name="run_message_polling")
def run_message_polling() -> None:
    run_polling_publisher()


if __name__ == "__main__":
    cli()
