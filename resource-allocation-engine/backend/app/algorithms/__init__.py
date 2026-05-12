from .greedy import greedy_allocate
from .hungarian import hungarian_allocate
from .regret_based import regret_allocate

__all__ = ["greedy_allocate", "hungarian_allocate", "regret_allocate"]
