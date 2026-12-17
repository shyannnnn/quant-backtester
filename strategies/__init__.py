"""Trading rules that turn prices into a Signal column."""

from strategies.ma_crossover import moving_average_crossover
from strategies.ma_long_short import golden_death_crossover

__all__ = ["moving_average_crossover", "golden_death_crossover"]
