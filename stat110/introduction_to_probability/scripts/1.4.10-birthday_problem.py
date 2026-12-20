from loguru import logger
from matplotlib import pyplot as plt
import click


@click.group()
def cli():
    pass


def prob_no_share(n: int) -> float:
    """
    Probability no people share a birthday
    in a room of n people.

    args:
        n: number of people in the room

    returns:
        probability no people share a birthday
    """
    if n > 365:
        return 0
    res = 1
    for i in range(n):
        res = res * (365 - i + 1)
    return res / 365**n


@click.command()
@click.option("--n", help="Number of people in the room.")
def prob_share(n: int) -> float:
    """
    Probability that two people share a
    a birthday in a room. Calls 'prob_no_share'
    and calculates the complement probability

    args:
        n: number of people in the room
    returns:
        probability at least two people share a
        birthday
    """
    n = int(n)
    logger.info(
        "The probability of {} people sharing a birthday is {}",
        n,
        1 - prob_no_share(n),
    )
    return 1 - prob_no_share(n)


@click.command()
def plotting() -> None:
    """
    Plots the probability function for
    all possible n people in prob_share
    """
    res: list[float] = []
    for n in range(365):
        res.append(1 - prob_no_share(n))
    plt.plot(res)
    plt.show()


@click.command()
@click.option("--p", help="Probability trying to optimize for.")
def calc_people_from_prob(p: float) -> None:
    """
    Calculates the nearest number of people
    needed in a room to hit a certain probability
    that any two share a birthday.

    args:
        p: probability that at least two share a birthday
    returns:
        number of people needed in a room.
    """
    raise NotImplementedError("I haven't figured out the math here quite yet...")


cli.add_command(prob_share)
cli.add_command(plotting)
cli.add_command(calc_people_from_prob)

if __name__ == "__main__":
    cli()
