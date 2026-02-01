"""方案B：火箭发射系统模型。"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from models.base import TransportSystem
from utils.math_utils import apply_decay

if TYPE_CHECKING:
    from config import SimulationConfig


class RocketSystem(TransportSystem):
    """方案B：火箭发射，受载荷与发射场数量限制。"""

    def __init__(self, config: SimulationConfig) -> None:
        super().__init__(config)
        self.params = config.scenario_b

    def _payload_per_launch(self, payload_per_launch: float | None = None) -> float:
        """单次发射载荷（吨）。若不指定，默认最大载荷。"""
        if payload_per_launch is None:
            return float(self.params.tons_per_launch_max)
        return float(payload_per_launch)

    def active_sites_count(
        self,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> int:
        """返回启用发射场数量（支持按ID列表或直接给数量）。"""
        if active_site_ids is not None:
            return min(len(active_site_ids), self.params.launch_sites)
        if active_sites is None:
            return self.params.launch_sites
        return max(0, min(active_sites, self.params.launch_sites))

    def _opex_decay_factor(self, year: int) -> float:
        """OPEX衰减因子。"""
        t = year - self.config.start_year
        return apply_decay(t, self.params.opex_decay_k, self.params.opex_decay_floor_factor)

    def get_capacity(
        self,
        year: int,
        payload_per_launch: float | None = None,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> float:
        """计算火箭方案年运力（吨/年）。"""
        sites = self.active_sites_count(active_sites, active_site_ids)

        if self.params.use_logistic:
            base = self.params.logistic_L / (
                1.0 + math.exp(-self.params.logistic_k * (year - self.params.logistic_t0))
            )
            payload = self._payload_per_launch(payload_per_launch)
            payload_factor = (
                payload / self.params.tons_per_launch_max
                if self.params.tons_per_launch_max > 0
                else 1.0
            )
            sites_factor = (
                sites / self.params.launch_sites if self.params.launch_sites > 0 else 1.0
            )
            return base * payload_factor * sites_factor

        return (
            sites
            * self.params.max_launches_per_site_per_year
            * self._payload_per_launch(payload_per_launch)
        )

    def _allocated_capex(self, year: int) -> float:
        """CAPEX分摊规则（当前：仅起始年计入）。"""
        if year == self.config.start_year:
            return self.params.capex_site_expansion
        return 0.0

    def _required_launches(
        self, mass_transported: float, payload_per_launch: float | None = None
    ) -> int:
        """给定运输量，计算所需发射次数（向上取整）。"""
        payload = self._payload_per_launch(payload_per_launch)
        return int(math.ceil(mass_transported / payload)) if payload > 0 else 0

    def required_launches(
        self, mass_transported: float, payload_per_launch: float | None = None
    ) -> int:
        """对外暴露的发射次数计算。"""
        return self._required_launches(mass_transported, payload_per_launch)

    def calculate_opex(
        self,
        year: int,
        mass_transported: float,
        payload_per_launch: float | None = None,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> float:
        """年度OPEX：发射成本 + 站点固定维护。"""
        launches = self._required_launches(mass_transported, payload_per_launch)
        sites = self.active_sites_count(active_sites, active_site_ids)
        decay = self._opex_decay_factor(year)
        return (
            launches * self.params.cost_per_launch * decay
            + sites * self.params.site_maintenance_per_year
        )

    def opex_breakdown(
        self,
        year: int,
        mass_transported: float,
        payload_per_launch: float | None = None,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> dict[str, float]:
        """拆分OPEX成分，便于图表展示。"""
        launches = self._required_launches(mass_transported, payload_per_launch)
        sites = self.active_sites_count(active_sites, active_site_ids)
        decay = self._opex_decay_factor(year)
        return {
            "lift": 0.0,
            "transfer": 0.0,
            "rocket": launches * self.params.cost_per_launch * decay,
            "fixed": sites * self.params.site_maintenance_per_year,
        }

    def calculate_tco(
        self,
        year: int,
        mass_transported: float,
        payload_per_launch: float | None = None,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> float:
        """年度TCO = OPEX + CAPEX(若适用)。"""
        return self.calculate_opex(
            year,
            mass_transported,
            payload_per_launch=payload_per_launch,
            active_sites=active_sites,
            active_site_ids=active_site_ids,
        ) + self._allocated_capex(year)

    def get_mass_and_cost(
        self, year: int, demand: float
    ) -> tuple[float, float, dict[str, float]]:
        """统一入口，保持与基类一致的返回格式。"""
        capacity = self.get_capacity(year)
        delivered = min(capacity, demand)
        tco = self.calculate_tco(year, delivered)
        breakdown = self.opex_breakdown(year, delivered)
        return delivered, tco, breakdown
