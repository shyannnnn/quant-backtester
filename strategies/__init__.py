"""Trading rules that turn prices into a Signal column."""

from strategies.ma_crossover import moving_average_crossover

__all__ = ["moving_average_crossover"]
