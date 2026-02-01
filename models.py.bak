"""核心系统模型：电梯、火箭与混合方案。"""

import math
from typing import Callable, Tuple

from config import ScenarioAConfig, ScenarioBConfig, SimulationConfig


class ElevatorSystem:
    """方案A：空间电梯，带容量增长与两段运输成本。"""
    def __init__(self, config: SimulationConfig) -> None:
        # config 里包含所有场景参数，这里只读取 Scenario A 的部分。
        self.config = config
        self.params: ScenarioAConfig = config.scenario_a

    def get_capacity(self, year: int) -> float:
        """返回指定年份的电梯年运力（吨/年）。"""
        if self.params.use_logistic:
            # Logistic 增长：y(t)=L/(1+exp(-k*(t-t0)))
            # 其中 L 为容量上限，k 为增长速度，t0 为拐点（相对年）。
            t = year - self.config.start_year
            return self.params.logistic_L / (
                1.0 + math.exp(-self.params.logistic_k * (t - self.params.logistic_t0))
            )

        # 线性增长：g_L(t)=min(1+beta*(t), max_factor)
        # 这里 t 为从起始年（2050）开始的年份偏移。
        t = year - self.config.start_year
        growth = 1.0 + self.params.growth_rate_beta * t
        growth_factor = min(growth, self.params.max_growth_factor)
        return self.params.base_capacity_tons_per_year * growth_factor

    def _allocated_capex(self, year: int) -> float:
        """CAPEX 分摊规则（当前：仅起始年计入）。"""
        # CAPEX 简化处理：在起始年一次性计入。
        if year == self.config.start_year:
            return self.params.capex_initial
        return 0.0

    def _normalized_port_weights(self) -> list[float]:
        """保证港口权重合法：长度=3，且和为1。"""
        # 保障为 3 个港口，且权重归一化为和=1。
        weights = list(self.params.port_weights)
        if len(weights) != 3:
            return [1.0 / 3.0] * 3
        total = sum(weights)
        if total <= 0:
            return [1.0 / 3.0] * 3
        return [w / total for w in weights]

    def _opex_decay_factor(self, year: int) -> float:
        """OPEX 衰减因子：c(t)=c0*exp(-k*(t-2050))。"""
        t = year - self.config.start_year
        raw = math.exp(-self.params.opex_decay_k * t)
        return max(raw, self.params.opex_decay_floor_factor)

    def allocate_ports(self, mass_transported: float) -> dict[str, float]:
        """把年运输量按权重分配到 3 个港口。"""
        # 年度运输量按权重分配到 3 个港口。
        weights = self._normalized_port_weights()
        return {
            "Port_1": mass_transported * weights[0],
            "Port_2": mass_transported * weights[1],
            "Port_3": mass_transported * weights[2],
        }

    def calculate_opex(self, year: int, mass_transported: float) -> float:
        """年度 OPEX：变动成本 + 固定维护费。"""
        # 变动成本(提升+转运)按衰减下降；维护费保持不变。
        decay = self._opex_decay_factor(year)
        return (
            (self.params.c_lift_per_ton + self.params.c_transfer_per_ton)
            * mass_transported
            * decay
            + self.params.fixed_maintain_per_year
        )

    def opex_breakdown(self, year: int, mass_transported: float) -> dict[str, float]:
        """按组成拆分 OPEX，便于画堆叠图。"""
        # 成本拆分，便于作图与分析。
        decay = self._opex_decay_factor(year)
        return {
            "lift": self.params.c_lift_per_ton * mass_transported * decay,
            "transfer": self.params.c_transfer_per_ton * mass_transported * decay,
            "fixed": self.params.fixed_maintain_per_year,
        }

    def calculate_tco(self, year: int, mass_transported: float) -> float:
        """年度 TCO = OPEX + CAPEX(若适用)。"""
        return self.calculate_opex(year, mass_transported) + self._allocated_capex(year)

    def calculate_cost(self, year: int, mass_transported: float) -> float:
        """保留统一接口：与 calculate_tco 等价。"""
        return self.calculate_tco(year, mass_transported)


class RocketSystem:
    """方案B：火箭发射，受载荷与发射场数量限制。"""
    def __init__(self, config: SimulationConfig) -> None:
        # 读取 Scenario B 的参数。
        self.config = config
        self.params: ScenarioBConfig = config.scenario_b

    def _payload_per_launch(self, payload_per_launch: float | None = None) -> float:
        """单次发射载荷（吨）。若不指定，默认最大载荷。"""
        # 未指定时默认使用最大载荷（便于能力上限估计）。
        if payload_per_launch is None:
            payload_per_launch = float(self.params.tons_per_launch_max)
        return float(payload_per_launch)

    def active_sites_count(
        self, active_sites: int | None = None, active_site_ids: list[int] | None = None
    ) -> int:
        """返回启用发射场数量（支持按ID列表或直接给数量）。"""
        # 支持按“数量”或“站点ID列表”指定启用发射场。
        if active_site_ids is not None:
            return min(len(active_site_ids), self.params.launch_sites)
        if active_sites is None:
            return self.params.launch_sites
        return max(0, min(active_sites, self.params.launch_sites))

    def _opex_decay_factor(self, year: int) -> float:
        """OPEX 衰减因子：c(t)=c0*exp(-k*(t-2050))。"""
        t = year - self.config.start_year
        raw = math.exp(-self.params.opex_decay_k * t)
        return max(raw, self.params.opex_decay_floor_factor)

    def get_capacity(
        self,
        year: int,
        payload_per_launch: float | None = None,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> float:
        """计算火箭方案年运力（吨/年）。"""
        # 年运力 = 启用站点数 × 每站点年发射次数 × 单次载荷。
        sites = self.active_sites_count(active_sites, active_site_ids)
        linear_capacity = (
            sites
            * self.params.max_launches_per_site_per_year
            * self._payload_per_launch(payload_per_launch)
        )

        if self.params.use_logistic:
            # Logistic 增长：y(t)=L/(1+exp(-k*(t-t0)))
            # 这里 t 为绝对年份，t0 为拐点年份。
            base = self.params.logistic_L / (
                1.0 + math.exp(-self.params.logistic_k * (year - self.params.logistic_t0))
            )
            # 按“载荷/站点数”比例缩放，使不确定性仍然生效。
            payload = self._payload_per_launch(payload_per_launch)
            payload_factor = payload / self.params.tons_per_launch_max if self.params.tons_per_launch_max > 0 else 1.0
            sites_factor = sites / self.params.launch_sites if self.params.launch_sites > 0 else 1.0
            return base * payload_factor * sites_factor

        return linear_capacity

    def _allocated_capex(self, year: int) -> float:
        """CAPEX 分摊规则（当前：仅起始年计入）。"""
        # CAPEX 简化处理：在起始年一次性计入。
        if year == self.config.start_year:
            return self.params.capex_site_expansion
        return 0.0

    def _required_launches(self, mass_transported: float, payload_per_launch: float | None = None) -> int:
        """给定运输量，计算所需发射次数（向上取整）。"""
        # 向上取整，确保运量覆盖需求。
        payload = self._payload_per_launch(payload_per_launch)
        return int(math.ceil(mass_transported / payload)) if payload > 0 else 0

    def required_launches(
        self, mass_transported: float, payload_per_launch: float | None = None
    ) -> int:
        """对外暴露的发射次数计算。"""
        # 对外暴露的发射次数计算。
        return self._required_launches(mass_transported, payload_per_launch)

    def calculate_opex(
        self,
        year: int,
        mass_transported: float,
        payload_per_launch: float | None = None,
        active_sites: int | None = None,
        active_site_ids: list[int] | None = None,
    ) -> float:
        """年度 OPEX：发射成本 + 站点固定维护。"""
        # OPEX = 单次发射成本 × 发射次数（衰减） + 发射场固定维护费（不衰减）。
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
        """拆分 OPEX 成分，便于图表展示。"""
        # 成本拆分，便于作图与分析。
        launches = self._required_launches(mass_transported, payload_per_launch)
        sites = self.active_sites_count(active_sites, active_site_ids)
        decay = self._opex_decay_factor(year)
        return {
            "launch": launches * self.params.cost_per_launch * decay,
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
        """年度 TCO = OPEX + CAPEX(若适用)。"""
        return self.calculate_opex(
            year,
            mass_transported,
            payload_per_launch=payload_per_launch,
            active_sites=active_sites,
            active_site_ids=active_site_ids,
        ) + self._allocated_capex(year)

    def calculate_cost(self, year: int, mass_transported: float) -> float:
        """保留统一接口：与 calculate_tco 等价。"""
        return self.calculate_tco(year, mass_transported)


class HybridSystem:
    """方案C：电梯+火箭混合，可插拔分配策略。"""
    def __init__(
        self,
        config: SimulationConfig,
        allocation_strategy: Callable[[int, float, float, float], Tuple[float, float]] | None = None,
    ) -> None:
        # 混合方案内部包含电梯与火箭两个子系统。
        self.config = config
        self.elevator = ElevatorSystem(config)
        self.rocket = RocketSystem(config)
        self.allocation_strategy = allocation_strategy

    def set_allocation_strategy(
        self, allocation_strategy: Callable[[int, float, float, float], Tuple[float, float]] | None
    ) -> None:
        # 策略接口：(year, demand, elevator_cap, rocket_cap) -> (elevator_mass, rocket_mass)
        self.allocation_strategy = allocation_strategy

    def allocate_demand(self, total_demand_year: float, year: int | None = None) -> Tuple[float, float]:
        """返回当年电梯/火箭的运输量分配。"""
        if year is None:
            year = self.config.start_year
        elevator_capacity = self.elevator.get_capacity(year)
        rocket_capacity = self.rocket.get_capacity(year)
        if self.allocation_strategy is not None:
            # 自定义策略优先：用户可覆写默认“电梯优先”规则。
            elevator_mass, rocket_mass = self.allocation_strategy(
                year, total_demand_year, elevator_capacity, rocket_capacity
            )
            elevator_mass = max(0.0, min(elevator_mass, elevator_capacity, total_demand_year))
            remaining = max(0.0, total_demand_year - elevator_mass)
            rocket_mass = max(0.0, min(rocket_mass, rocket_capacity, remaining))
        else:
            # 默认策略：电梯优先，剩余交由火箭。
            elevator_mass = min(total_demand_year, elevator_capacity)
            rocket_mass = max(0.0, total_demand_year - elevator_mass)
        return elevator_mass, rocket_mass

    def get_capacity(self, year: int) -> float:
        """混合方案的年运力 = 电梯运力 + 火箭运力。"""
        return self.elevator.get_capacity(year) + self.rocket.get_capacity(year)

    def calculate_opex(self, year: int, total_demand_year: float) -> float:
        """混合方案 OPEX：电梯 OPEX + 火箭 OPEX。"""
        elevator_mass, rocket_mass = self.allocate_demand(total_demand_year, year=year)
        return self.elevator.calculate_opex(year, elevator_mass) + self.rocket.calculate_opex(
            year, rocket_mass
        )

    def opex_breakdown(self, year: int, total_demand_year: float) -> dict[str, float]:
        """混合方案 OPEX 拆分（lift/transfer/rocket/fixed）。"""
        elevator_mass, rocket_mass = self.allocate_demand(total_demand_year, year=year)
        elevator_breakdown = self.elevator.opex_breakdown(year, elevator_mass)
        rocket_breakdown = self.rocket.opex_breakdown(year, rocket_mass)
        return {
            "lift": elevator_breakdown["lift"],
            "transfer": elevator_breakdown["transfer"],
            "rocket": rocket_breakdown["launch"],
            "fixed": elevator_breakdown["fixed"] + rocket_breakdown["fixed"],
        }

    def calculate_tco(self, year: int, total_demand_year: float) -> float:
        """混合方案 TCO：电梯 + 火箭。"""
        elevator_mass, rocket_mass = self.allocate_demand(total_demand_year, year=year)
        return self.elevator.calculate_tco(year, elevator_mass) + self.rocket.calculate_tco(
            year, rocket_mass
        )

    def calculate_cost(self, year: int, total_demand_year: float) -> float:
        """统一接口：与 calculate_tco 等价。"""
        return self.calculate_tco(year, total_demand_year)
