"""运输系统抽象基类定义。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from config import SimulationConfig


class TransportSystem(ABC):
    """运输系统抽象基类。

    所有运输方案（电梯、火箭、混合）必须实现此接口。
    """

    def __init__(self, config: SimulationConfig) -> None:
        """初始化运输系统。

        Args:
            config: 仿真配置
        """
        self.config = config

    @abstractmethod
    def get_capacity(self, year: int) -> float:
        """获取指定年份的运力（吨/年）。

        Args:
            year: 绝对年份（如2050）

        Returns:
            年度运力（吨）
        """
        pass

    @abstractmethod
    def calculate_opex(self, year: int, mass: float) -> float:
        """计算年度运营成本。

        Args:
            year: 绝对年份
            mass: 运输质量（吨）

        Returns:
            年度OPEX（USD）
        """
        pass

    @abstractmethod
    def calculate_tco(self, year: int, mass: float) -> float:
        """计算年度总成本（TCO）。

        Args:
            year: 绝对年份
            mass: 运输质量（吨）

        Returns:
            年度TCO（USD）
        """
        pass

    @abstractmethod
    def opex_breakdown(self, year: int, mass: float) -> dict[str, float]:
        """返回成本拆解字典。

        Args:
            year: 绝对年份
            mass: 运输质量（吨）

        Returns:
            成本项字典，包含标准化的键：
            - 'lift': 提升成本
            - 'transfer': 转运成本
            - 'rocket': 火箭发射成本
            - 'fixed': 固定维护成本
        """
        pass

    def get_mass_and_cost(
        self, year: int, demand: float
    ) -> tuple[float, float, dict[str, float]]:
        """统一入口：获取实际运输量、年度TCO、成本拆解。

        子类可覆盖此方法来优化性能，默认实现调用上述抽象方法。

        Args:
            year: 绝对年份
            demand: 需求质量（吨）

        Returns:
            (实际运输量, 年度TCO, 成本拆解字典)
        """
        capacity = self.get_capacity(year)
        delivered = min(capacity, demand)
        tco = self.calculate_tco(year, delivered)
        breakdown = self.opex_breakdown(year, delivered)
        return delivered, tco, breakdown
