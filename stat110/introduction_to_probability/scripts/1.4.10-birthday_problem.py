from loguru import logger
from matplotlib import pyplot as plt
from matplotlib import ticker as mtick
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
        f"{1 - prob_no_share(n):.2%}",
    )
    return 1 - prob_no_share(n)


def build_prob_db() -> list[float]:
    """
    Builds a list of probabilities for all
    possible number of people.
    """
    prob_db: list[float] = []
    for n in range(0, 365):
        prob_db.append((1 - prob_no_share(n)) * 100)
    return prob_db


@click.command()
def plotting() -> None:
    """
    Plots the probability function for
    all possible n people in prob_share
    """
    res: list[float] = build_prob_db()
    fig = plt.figure(0)
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(res, "k-")
    ax.set_title(
        "Probability of People Sharing a Birthday Accross Number of People in a Room"
    )
    ax.set_xlabel("Number of People in the Room")
    ax.set_ylabel("Probability People Share a Birthday")
    ax.yaxis.set_major_formatter(mtick.FormatStrFormatter("%.0f%%"))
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
    p = float(p)
    prob_db = build_prob_db()
    num_people = prob_db.index(min(prob_db, key=lambda x: (abs(x - p))))
    logger.info(
        "The number of people needed to have a probability of {}% is {}.",
        p,
        num_people,
    )


cli.add_command(prob_share)
cli.add_command(plotting)
cli.add_command(calc_people_from_prob)

if __name__ == "__main__":
    cli()
