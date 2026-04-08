from dataclasses import dataclass, field
from typing import Dict, Tuple


@dataclass
class CreditTier:
    min_credit: int
    max_credit: int
    weight: int


@dataclass
class FearConfig:
    starting_min: float
    starting_max: float
    loss_scale: float
    win_scale: float
    push_change: float


@dataclass
class SessionConfig:
    max_rounds_per_day: int
    min_rounds_before_leave: int
    leave_floor: float
    leave_scale: float
    leave_exponent: float
    fatigue_scale: float
    switch_min_rounds: int
    switch_cooldown: int
    max_switches: int
    frustration_bonus: float


@dataclass
class PlayerArchetype:
    name: str
    weight: int
    game_preferences: Dict[str, int]
    bet_fraction_min: float
    bet_fraction_max: float
    fear_bias: float
    fear_sensitivity: float
    loss_bet_adjustment: float
    win_bet_adjustment: float
    stop_loss_fraction_min: float
    stop_loss_fraction_max: float
    take_profit_fraction_min: float
    take_profit_fraction_max: float
    patience_min: int
    patience_max: int
    switch_chance: float
    blackjack_error_rate: float
    profit_exit_chance: float


@dataclass
class PlinkoConfig:
    min_bet: int
    multipliers: Tuple[float, ...]
    weights: Tuple[int, ...]


@dataclass
class SlotsConfig:
    min_bet: int
    rows: int
    columns: int
    reels: Tuple[Tuple[str, ...], ...]
    paylines: Tuple[Tuple[int, ...], ...]
    wild_symbol: str
    paytable: Dict[str, Dict[int, float]] = field(default_factory=dict)


@dataclass
class BlackjackConfig:
    min_bet: int
    blackjack_payout: float
    dealer_stands_on_soft_17: bool
    decks: int
    reshuffle_penetration: float


@dataclass
class SimulationConfig:
    fully_random: bool
    seed: int
    days: int
    players_per_day: int
    casino_starting_balance: int
    credit_tiers: Tuple[CreditTier, ...]
    archetypes: Tuple[PlayerArchetype, ...]
    fear: FearConfig
    session: SessionConfig
    plinko: PlinkoConfig
    slots: SlotsConfig
    blackjack: BlackjackConfig


CONFIG = SimulationConfig(
    fully_random=True,
    seed=20260408,
    days=7,
    players_per_day=1000,
    casino_starting_balance=100_000,
    credit_tiers=(
        CreditTier(min_credit=5, max_credit=400, weight=62),
        CreditTier(min_credit=401, max_credit=1_500, weight=23),
        CreditTier(min_credit=1_501, max_credit=4_000, weight=10),
        CreditTier(min_credit=4_001, max_credit=7_000, weight=4),
        CreditTier(min_credit=7_001, max_credit=10_000, weight=1),
    ),
    archetypes=(
        PlayerArchetype(
            name="casual",
            weight=36,
            game_preferences={"slots": 45, "plinko": 35, "blackjack": 20},
            bet_fraction_min=0.02,
            bet_fraction_max=0.06,
            fear_bias=3.0,
            fear_sensitivity=1.0,
            loss_bet_adjustment=-0.03,
            win_bet_adjustment=0.05,
            stop_loss_fraction_min=0.30,
            stop_loss_fraction_max=0.48,
            take_profit_fraction_min=0.14,
            take_profit_fraction_max=0.30,
            patience_min=8,
            patience_max=18,
            switch_chance=0.025,
            blackjack_error_rate=0.24,
            profit_exit_chance=0.58,
        ),
        PlayerArchetype(
            name="cautious",
            weight=24,
            game_preferences={"blackjack": 45, "plinko": 35, "slots": 20},
            bet_fraction_min=0.015,
            bet_fraction_max=0.045,
            fear_bias=8.0,
            fear_sensitivity=1.22,
            loss_bet_adjustment=-0.08,
            win_bet_adjustment=0.03,
            stop_loss_fraction_min=0.22,
            stop_loss_fraction_max=0.35,
            take_profit_fraction_min=0.10,
            take_profit_fraction_max=0.22,
            patience_min=10,
            patience_max=22,
            switch_chance=0.015,
            blackjack_error_rate=0.14,
            profit_exit_chance=0.78,
        ),
        PlayerArchetype(
            name="thrill_seeker",
            weight=18,
            game_preferences={"slots": 40, "blackjack": 35, "plinko": 25},
            bet_fraction_min=0.05,
            bet_fraction_max=0.14,
            fear_bias=-6.0,
            fear_sensitivity=0.84,
            loss_bet_adjustment=0.12,
            win_bet_adjustment=0.18,
            stop_loss_fraction_min=0.45,
            stop_loss_fraction_max=0.70,
            take_profit_fraction_min=0.24,
            take_profit_fraction_max=0.50,
            patience_min=14,
            patience_max=30,
            switch_chance=0.040,
            blackjack_error_rate=0.32,
            profit_exit_chance=0.38,
        ),
        PlayerArchetype(
            name="tilter",
            weight=16,
            game_preferences={"slots": 38, "blackjack": 34, "plinko": 28},
            bet_fraction_min=0.04,
            bet_fraction_max=0.10,
            fear_bias=2.0,
            fear_sensitivity=1.10,
            loss_bet_adjustment=0.22,
            win_bet_adjustment=0.06,
            stop_loss_fraction_min=0.40,
            stop_loss_fraction_max=0.62,
            take_profit_fraction_min=0.18,
            take_profit_fraction_max=0.36,
            patience_min=12,
            patience_max=26,
            switch_chance=0.050,
            blackjack_error_rate=0.42,
            profit_exit_chance=0.30,
        ),
        PlayerArchetype(
            name="high_roller",
            weight=6,
            game_preferences={"blackjack": 46, "slots": 34, "plinko": 20},
            bet_fraction_min=0.08,
            bet_fraction_max=0.18,
            fear_bias=-10.0,
            fear_sensitivity=0.72,
            loss_bet_adjustment=0.10,
            win_bet_adjustment=0.18,
            stop_loss_fraction_min=0.38,
            stop_loss_fraction_max=0.60,
            take_profit_fraction_min=0.28,
            take_profit_fraction_max=0.60,
            patience_min=16,
            patience_max=36,
            switch_chance=0.025,
            blackjack_error_rate=0.10,
            profit_exit_chance=0.24,
        ),
    ),
    fear=FearConfig(
        starting_min=16.0,
        starting_max=70.0,
        loss_scale=36.0,
        win_scale=24.0,
        push_change=0.20,
    ),
    session=SessionConfig(
        max_rounds_per_day=32,
        min_rounds_before_leave=4,
        leave_floor=0.010,
        leave_scale=0.32,
        leave_exponent=2.00,
        fatigue_scale=0.28,
        switch_min_rounds=4,
        switch_cooldown=3,
        max_switches=2,
        frustration_bonus=0.030,
    ),
    plinko=PlinkoConfig(
        min_bet=2,
        multipliers=(0.0, 0.2, 0.5, 0.8, 1.0, 1.15, 1.6, 2.6, 5.0),
        weights=(12, 11, 19, 22, 17, 9, 6, 3, 1),
    ),
    slots=SlotsConfig(
        min_bet=2,
        rows=3,
        columns=5,
        reels=(
            (
                "Cherry", "Lemon", "Orange", "Cherry", "Bell", "Lemon", "Orange", "Cherry",
                "Seven", "Lemon", "Diamond", "Cherry", "Orange", "Bell", "Lemon", "Cherry",
                "Orange", "Seven", "Lemon", "Bell", "Cherry", "Orange", "Lemon", "Diamond",
            ),
            (
                "Lemon", "Orange", "Cherry", "Bell", "Lemon", "Wild", "Orange", "Cherry",
                "Seven", "Lemon", "Bell", "Orange", "Cherry", "Diamond", "Lemon", "Orange",
                "Bell", "Cherry", "Seven", "Lemon", "Orange", "Cherry", "Bell", "Lemon",
            ),
            (
                "Orange", "Cherry", "Bell", "Lemon", "Orange", "Cherry", "Wild", "Seven",
                "Lemon", "Bell", "Orange", "Cherry", "Diamond", "Lemon", "Orange", "Bell",
                "Cherry", "Seven", "Lemon", "Orange", "Cherry", "Bell", "Lemon", "Orange",
            ),
            (
                "Cherry", "Bell", "Lemon", "Orange", "Cherry", "Seven", "Lemon", "Bell",
                "Orange", "Cherry", "Wild", "Diamond", "Lemon", "Orange", "Bell", "Cherry",
                "Seven", "Lemon", "Orange", "Cherry", "Bell", "Lemon", "Orange", "Cherry",
            ),
            (
                "Bell", "Lemon", "Orange", "Cherry", "Seven", "Lemon", "Bell", "Orange",
                "Cherry", "Diamond", "Lemon", "Orange", "Bell", "Cherry", "Seven", "Lemon",
                "Orange", "Bell", "Cherry", "Lemon", "Orange", "Cherry", "Bell", "Diamond",
            ),
        ),
        paylines=(
            (0, 0, 0, 0, 0),
            (1, 1, 1, 1, 1),
            (2, 2, 2, 2, 2),
            (0, 1, 2, 1, 0),
            (2, 1, 0, 1, 2),
        ),
        wild_symbol="Wild",
        paytable={
            "Cherry": {3: 3.0, 4: 6.0, 5: 14.0},
            "Lemon": {3: 3.5, 4: 7.0, 5: 16.0},
            "Orange": {3: 4.5, 4: 9.0, 5: 20.0},
            "Bell": {3: 6.0, 4: 14.0, 5: 30.0},
            "Seven": {3: 9.0, 4: 22.0, 5: 45.0},
            "Diamond": {3: 14.0, 4: 35.0, 5: 70.0},
        },
    ),
    blackjack=BlackjackConfig(
        min_bet=5,
        blackjack_payout=1.5,
        dealer_stands_on_soft_17=True,
        decks=6,
        reshuffle_penetration=0.75,
    ),
)
