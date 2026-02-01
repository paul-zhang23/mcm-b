"""方案C：电梯+火箭混合系统模型。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Tuple

from models.base import TransportSystem
from models.elevator import ElevatorSystem
from models.rocket import RocketSystem

if TYPE_CHECKING:
    from config import SimulationConfig


# 策略函数类型
AllocationStrategy = Callable[[int, float, float, float], Tuple[float, float]]


class HybridSystem(TransportSystem):
    """方案C：电梯+火箭混合，可插拔分配策略。"""

    def __init__(
        self,
        config: SimulationConfig,
        allocation_strategy: AllocationStrategy | None = None,
    ) -> None:
        super().__init__(config)
        self.elevator = ElevatorSystem(config)
        self.rocket = RocketSystem(config)
        # 使用传入策略或默认策略（电梯优先）
        self.allocation_strategy = allocation_strategy or self._elevator_priority_strategy

    def _elevator_priority_strategy(
        self,
        year: int,
        total_demand: float,
        elevator_capacity: float,
        rocket_capacity: float,
    ) -> Tuple[float, float]:
        """默认策略：电梯优先，火箭承担剩余需求的一定比例（使用全局配置的 hybrid_intensity）。"""
        elevator_mass = min(total_demand, elevator_capacity)
        remaining = max(0.0, total_demand - elevator_mass)
        # 使用全局配置的混合策略强度
        rocket_target = remaining * self.config.hybrid_intensity
        rocket_mass = min(rocket_capacity, rocket_target)
        return elevator_mass, rocket_mass

    def set_allocation_strategy(
        self, allocation_strategy: AllocationStrategy | None
    ) -> None:
        """设置分配策略。"""
        self.allocation_strategy = allocation_strategy or self._elevator_priority_strategy

    def allocate_demand(
        self, total_demand_year: float, year: int | None = None
    ) -> Tuple[float, float]:
        """返回当年电梯/火箭的运输量分配。"""
        if year is None:
            year = self.config.start_year
        elevator_capacity = self.elevator.get_capacity(year)
        rocket_capacity = self.rocket.get_capacity(year)

        elevator_mass, rocket_mass = self.allocation_strategy(
            year, total_demand_year, elevator_capacity, rocket_capacity
        )

        # 边界保护
        elevator_mass = max(0.0, min(elevator_mass, elevator_capacity, total_demand_year))
        remaining = max(0.0, total_demand_year - elevator_mass)
        rocket_mass = max(0.0, min(rocket_mass, rocket_capacity, remaining))

        return elevator_mass, rocket_mass

    def get_capacity(self, year: int) -> float:
        """混合方案的年运力 = 电梯运力 + 火箭运力。"""
        return self.elevator.get_capacity(year) + self.rocket.get_capacity(year)

    def calculate_opex(self, year: int, total_demand_year: float) -> float:
        """混合方案OPEX：电梯OPEX + 火箭OPEX。"""
        elevator_mass, rocket_mass = self.allocate_demand(total_demand_year, year=year)
        return self.elevator.calculate_opex(year, elevator_mass) + self.rocket.calculate_opex(
            year, rocket_mass
        )

    def opex_breakdown(self, year: int, total_demand_year: float) -> dict[str, float]:
        """混合方案OPEX拆分（lift/transfer/rocket/fixed）。"""
        elevator_mass, rocket_mass = self.allocate_demand(total_demand_year, year=year)
        elevator_breakdown = self.elevator.opex_breakdown(year, elevator_mass)
        rocket_breakdown = self.rocket.opex_breakdown(year, rocket_mass)
        return {
            "lift": elevator_breakdown["lift"],
            "transfer": elevator_breakdown["transfer"],
            "rocket": rocket_breakdown["rocket"],
            "fixed": elevator_breakdown["fixed"] + rocket_breakdown["fixed"],
        }

    def calculate_tco(self, year: int, total_demand_year: float) -> float:
        """混合方案TCO：电梯 + 火箭。"""
        elevator_mass, rocket_mass = self.allocate_demand(total_demand_year, year=year)
        return self.elevator.calculate_tco(year, elevator_mass) + self.rocket.calculate_tco(
            year, rocket_mass
        )

    def get_mass_and_cost(
        self, year: int, demand: float
    ) -> tuple[float, float, dict[str, float]]:
        """统一入口：考虑混合分配的实际运输量和成本。"""
        elevator_mass, rocket_mass = self.allocate_demand(demand, year=year)
        delivered = elevator_mass + rocket_mass
        tco = self.calculate_tco(year, demand)
        breakdown = self.opex_breakdown(year, demand)
        return delivered, tco, breakdown
