from dataclasses import dataclass, field
from typing import Optional

@dataclass(frozen=True)
class ScenarioAConfig:
    # --- Scenario A: Space Elevator (3 Galactic Harbours) ---
    
    # 基础运力：题面给定 179,000 吨/年
    base_capacity_tons_per_year: int = 179_000
    
    # 扩能因子 g_L(t):
    # 逻辑：初始仅 17.9万吨，要运1亿吨需要几百年。必须假设爬升器技术快速迭代。
    # 建议：beta=0.20 (每年扩能20%)，max_factor=100 (最终达到 ~1800万吨/年，约需30年达到饱和)
    growth_rate_beta: float = 0.15
    max_growth_factor: float = 100.0

    # 是否使用 Logistic 增长（True=Logistic, False=线性）
    use_logistic: bool = True
    # Logistic 参数：y(t)=L/(1+exp(-k*(t-t0)))
    # L=716000 吨/年；k=ln(27)/50；t0=50/3（单位：年）
    logistic_L: float = 716_000.0
    logistic_k: float = 0.0659167
    logistic_t0: float = 16.6667
    
    # 成本参数 (USD 2050):
    # c_lift: 纯电力提升。参考 IAA 报告，电费极低。设 $50/kg = $50,000/ton。
    c_lift_per_ton: float = 50_000.0
    
    # c_transfer: Apex -> Moon。这是瓶颈。
    # 即使从 Apex 出发省油，也需要推进剂和拖船折旧。
    # 假设是地球直发成本的 1/5。设 $200/kg = $200,000/ton。
    c_transfer_per_ton: float = 200_000.0
    
    # 固定运维: 巨型空间结构维护。假设为 CAPEX 的 1%。设 $20亿/年。
    fixed_maintain_per_year: float = 2_000_000_000.0
    # OPEX 负指数衰减系数（仅作用于年度运营成本，不作用于 CAPEX）
    # c(t)=c0*exp(-k*(t-2050))
    opex_decay_k: float = 0.01833
    # OPEX 衰减下界（占初始水平的比例），防止无限下降
    # c(t)=max(c0*exp(-k*t), c0*floor_factor)
    opex_decay_floor_factor: float = 0.30
    
    # CAPEX: 建设成本。这是电梯的痛点。
    # 估算：三座港口 + 10万公里缆绳。设 $1000亿 (100 Billion)。
    capex_initial: float = 100_000_000_000.0
    # Port weights for 3 Galactic Harbours (must sum to 1.0; normalized if not).
    port_weights: list[float] = field(default_factory=lambda: [0.33, 0.33, 0.33])


@dataclass(frozen=True)
class ScenarioBConfig:
    # --- Scenario B: Traditional Rockets (10 Launch Sites) ---
    
    launch_sites: int = 10
    
    # 发射频次限制 (关键瓶颈):
    # 2050年假设实现类似机场的周转。
    # 每个基地每天发射 1.5 次 = 约 500 次/年。
    # 总频次 = 10 * 500 = 5000 次/年。
    max_launches_per_site_per_year: int = 300
    
    # 单次载荷 (题面):
    tons_per_launch_min: int = 100
    tons_per_launch_max: int = 150

    # 是否使用 Logistic 增长（True=Logistic, False=线性）
    use_logistic: bool = True
    # Logistic 参数：y(t)=L/(1+exp(-k*(t-t0)))
    # L=750000 吨/年；k=0.0597253；t0=2056.79（绝对年份）
    logistic_L: float = 750_000.0
    logistic_k: float = 0.0597253
    logistic_t0: float = 2056.79
    
    # 单次发射成本:
    # 参考 Starship 远期目标，考虑到去月球需要加油/补给。
    # 假设单次任务总价 $7500万 (比现在 Falcon Heavy 便宜，比 Musk 吹的 $10M 贵)。
    # 此时单位成本约 $500,000/ton (是电梯 Lift+Transfer 的 2倍)。
    cost_per_launch: float = 75_000_000.0
    
    # 基地运维: 10个繁忙的太空港。
    # 设每个 $5亿/年 * 10 = $50亿/年。
    site_maintenance_per_year: float = 500_000_000.0
    # OPEX 负指数衰减系数（仅作用于年度运营成本，不作用于 CAPEX）
    # c(t)=c0*exp(-k*(t-2050))
    opex_decay_k: float = 0.03054
    # OPEX 衰减下界（占初始水平的比例），防止无限下降
    # c(t)=max(c0*exp(-k*t), c0*floor_factor)
    opex_decay_floor_factor: float = 0.30
    
    # CAPEX: 基地扩建/改造费用。
    # 相比电梯便宜很多。设 $200亿。
    capex_site_expansion: float = 20_000_000_000.0


@dataclass(frozen=True)
class SimulationConfig:
    start_year: int = 2050
    # 目标：1亿吨
    target_mbuild_tons: int = 100_000_000

    scenario_a: ScenarioAConfig = ScenarioAConfig()
    scenario_b: ScenarioBConfig = ScenarioBConfig()

    # 混合方案C的火箭强度参数
    # 通过帕累托前沿分析得出 knee 点为 0.01，作为全局统一策略
    hybrid_intensity: float = 0.01

    # 贴现率 (可选): 用于计算净现值 NPV，设 3-5%
    discount_rate: Optional[float] = 0.04

CONFIG = SimulationConfig()
