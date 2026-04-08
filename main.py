from dataclasses import dataclass
import random
from typing import Dict, List, Sequence

from config import CONFIG, BlackjackConfig, CreditTier, PlayerArchetype, SimulationConfig, SlotsConfig


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


@dataclass
class PlayerState:
    starting_credit: int
    balance: int
    fear: float
    archetype: PlayerArchetype
    game: str
    stop_loss_balance: int
    take_profit_balance: int
    patience_limit: int
    rounds_played: int = 0
    rounds_in_current_game: int = 0
    switches_made: int = 0
    win_streak: int = 0
    loss_streak: int = 0


@dataclass
class DaySummary:
    day_number: int
    casino_balance: int
    daily_profit: int
    winning_players: int
    losing_players: int
    even_players: int


class BlackjackShoe:
    def __init__(self, rng: random.Random, config: BlackjackConfig) -> None:
        self.rng = rng
        self.config = config
        self.cards: List[int] = []
        self.reshuffle_threshold = 0
        self._reshuffle()

    def _reshuffle(self) -> None:
        single_deck = (
            [2] * 4
            + [3] * 4
            + [4] * 4
            + [5] * 4
            + [6] * 4
            + [7] * 4
            + [8] * 4
            + [9] * 4
            + [10] * 16
            + [11] * 4
        )
        self.cards = single_deck * self.config.decks
        self.rng.shuffle(self.cards)
        self.reshuffle_threshold = int(len(self.cards) * (1 - self.config.reshuffle_penetration))

    def draw(self) -> int:
        if len(self.cards) <= self.reshuffle_threshold:
            self._reshuffle()
        return self.cards.pop()


def resolve_seed(config: SimulationConfig) -> int:
    if config.fully_random:
        return random.SystemRandom().randrange(1, 2**32)
    return config.seed


def format_money(value: int) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,}"


def format_delta(value: int) -> str:
    sign = "+" if value >= 0 else "-"
    return f"{sign}${abs(value):,}"


def pick_starting_credit(rng: random.Random, tiers: Sequence[CreditTier]) -> int:
    tier = rng.choices(tiers, weights=[tier.weight for tier in tiers], k=1)[0]
    return int(rng.triangular(tier.min_credit, tier.max_credit, tier.min_credit))


def pick_archetype(rng: random.Random, config: SimulationConfig) -> PlayerArchetype:
    return rng.choices(config.archetypes, weights=[archetype.weight for archetype in config.archetypes], k=1)[0]


def pick_game(rng: random.Random, preferences: Dict[str, int], exclude: Sequence[str] = ()) -> str:
    choices = [(game, weight) for game, weight in preferences.items() if game not in exclude]
    games = [game for game, _ in choices]
    weights = [weight for _, weight in choices]
    return rng.choices(games, weights=weights, k=1)[0]


def build_player(rng: random.Random, config: SimulationConfig) -> PlayerState:
    starting_credit = pick_starting_credit(rng, config.credit_tiers)
    archetype = pick_archetype(rng, config)
    stop_loss_fraction = rng.uniform(archetype.stop_loss_fraction_min, archetype.stop_loss_fraction_max)
    take_profit_fraction = rng.uniform(archetype.take_profit_fraction_min, archetype.take_profit_fraction_max)

    return PlayerState(
        starting_credit=starting_credit,
        balance=starting_credit,
        fear=clamp(
            rng.uniform(config.fear.starting_min, config.fear.starting_max) + archetype.fear_bias,
            1.0,
            100.0,
        ),
        archetype=archetype,
        game=pick_game(rng, archetype.game_preferences),
        stop_loss_balance=max(0, int(round(starting_credit * (1 - stop_loss_fraction)))),
        take_profit_balance=int(round(starting_credit * (1 + take_profit_fraction))),
        patience_limit=rng.randint(archetype.patience_min, archetype.patience_max),
    )


def get_min_bet(game: str, config: SimulationConfig) -> int:
    if game == "plinko":
        return config.plinko.min_bet
    if game == "slots":
        return config.slots.min_bet
    return config.blackjack.min_bet


def get_game_bet_modifier(game: str) -> float:
    if game == "plinko":
        return 0.82
    if game == "slots":
        return 0.95
    return 1.08


def choose_bet(player: PlayerState, rng: random.Random, config: SimulationConfig) -> int:
    min_bet = get_min_bet(player.game, config)
    if player.balance < min_bet:
        return 0

    base_fraction = rng.uniform(player.archetype.bet_fraction_min, player.archetype.bet_fraction_max)
    fear_multiplier = max(0.35, 1.10 - (player.fear / 150.0))
    loss_adjustment = min(player.loss_streak, 3) * player.archetype.loss_bet_adjustment
    win_adjustment = min(player.win_streak, 3) * player.archetype.win_bet_adjustment
    streak_multiplier = clamp(1.0 + loss_adjustment + win_adjustment, 0.30, 2.40)

    bet = int(player.balance * base_fraction * get_game_bet_modifier(player.game) * fear_multiplier * streak_multiplier)
    return max(min_bet, min(player.balance, bet))


def update_streaks(player: PlayerState, net_result: int) -> None:
    if net_result > 0:
        player.win_streak = min(5, player.win_streak + 1)
        player.loss_streak = 0
        return

    if net_result < 0:
        player.loss_streak = min(5, player.loss_streak + 1)
        player.win_streak = 0
        return

    player.win_streak = 0
    player.loss_streak = 0


def update_fear(player: PlayerState, net_result: int, balance_before_round: int, config: SimulationConfig) -> None:
    impact_ratio = min(abs(net_result) / max(balance_before_round, 1), 1.5)
    recovery_scale = max(0.60, 1.60 - player.archetype.fear_sensitivity)

    if net_result < 0:
        player.fear += impact_ratio * config.fear.loss_scale * player.archetype.fear_sensitivity
    elif net_result > 0:
        player.fear -= impact_ratio * config.fear.win_scale * recovery_scale
    else:
        player.fear += config.fear.push_change

    if player.loss_streak >= 3:
        player.fear += 2.0
    elif player.win_streak >= 2 and player.balance > player.starting_credit:
        player.fear -= 1.0

    player.fear = clamp(player.fear, 1.0, 100.0)


def should_leave(player: PlayerState, rng: random.Random, config: SimulationConfig) -> bool:
    if player.balance <= player.stop_loss_balance:
        return True

    if player.rounds_played < config.session.min_rounds_before_leave:
        return False

    if player.balance >= player.take_profit_balance and rng.random() < player.archetype.profit_exit_chance:
        return True

    fatigue_ratio = max(0.0, player.rounds_played - player.patience_limit) / max(
        1.0,
        config.session.max_rounds_per_day - player.patience_limit,
    )
    fear_pressure = (player.fear / 100.0) ** config.session.leave_exponent
    leave_chance = config.session.leave_floor + (fear_pressure * config.session.leave_scale)
    leave_chance += fatigue_ratio * config.session.fatigue_scale
    leave_chance += min(player.loss_streak, 4) * 0.03

    if player.win_streak >= 2 and player.balance > player.starting_credit:
        leave_chance += 0.02

    return rng.random() < min(0.97, leave_chance)


def should_switch_game(player: PlayerState, rng: random.Random, config: SimulationConfig) -> bool:
    if player.switches_made >= config.session.max_switches:
        return False
    if player.rounds_played < config.session.switch_min_rounds:
        return False
    if player.rounds_in_current_game < config.session.switch_cooldown:
        return False

    switch_chance = player.archetype.switch_chance
    if player.loss_streak >= 2:
        switch_chance += config.session.frustration_bonus
    elif player.win_streak >= 2:
        switch_chance += 0.01

    if player.rounds_in_current_game > max(3, player.patience_limit // 2):
        switch_chance += 0.01
    if player.fear >= 90.0:
        switch_chance -= 0.03

    return rng.random() < clamp(switch_chance, 0.0, 0.18)


def apply_game_switch(player: PlayerState, new_game: str, fear_adjustment: float = -4.0) -> None:
    player.game = new_game
    player.rounds_in_current_game = 0
    player.switches_made += 1
    player.win_streak = 0
    player.loss_streak = 0
    player.fear = clamp(player.fear + fear_adjustment, 1.0, 100.0)


def maybe_switch_for_affordability(player: PlayerState, rng: random.Random, config: SimulationConfig) -> bool:
    if player.switches_made >= config.session.max_switches:
        return False

    affordable_games = [
        game
        for game in player.archetype.game_preferences
        if game != player.game and player.balance >= get_min_bet(game, config)
    ]
    if not affordable_games:
        return False

    if rng.random() >= 0.65:
        return False

    new_game = pick_game(
        rng,
        {game: player.archetype.game_preferences[game] for game in affordable_games},
    )
    apply_game_switch(player, new_game, fear_adjustment=1.5)
    return True


def play_plinko(bet: int, rng: random.Random, config: SimulationConfig) -> int:
    multiplier = rng.choices(config.plinko.multipliers, weights=config.plinko.weights, k=1)[0]
    payout = int(round(bet * multiplier))
    return payout - bet


def spin_slots_grid(rng: random.Random, slots_config: SlotsConfig) -> List[List[str]]:
    grid = [["" for _ in range(slots_config.columns)] for _ in range(slots_config.rows)]

    for column, reel in enumerate(slots_config.reels):
        stop = rng.randrange(len(reel))
        visible_symbols = [reel[(stop + row) % len(reel)] for row in range(slots_config.rows)]
        for row, symbol in enumerate(visible_symbols):
            grid[row][column] = symbol

    return grid


def payline_payout_multiplier(line_symbols: Sequence[str], slots_config: SlotsConfig) -> float:
    best_multiplier = 0.0

    for symbol in slots_config.paytable:
        match_length = 0
        for cell in line_symbols:
            if cell == symbol or cell == slots_config.wild_symbol:
                match_length += 1
            else:
                break

        if match_length >= 3:
            best_multiplier = max(best_multiplier, slots_config.paytable[symbol][match_length])

    return best_multiplier


def play_slots(bet: int, rng: random.Random, config: SimulationConfig) -> int:
    grid = spin_slots_grid(rng, config.slots)
    line_bet = bet / len(config.slots.paylines)
    payout = 0.0

    for payline in config.slots.paylines:
        line_symbols = [grid[row][column] for column, row in enumerate(payline)]
        payout += line_bet * payline_payout_multiplier(line_symbols, config.slots)

    return int(round(payout)) - bet


def hand_value(cards: Sequence[int]) -> int:
    total = sum(cards)
    aces_as_eleven = cards.count(11)

    while total > 21 and aces_as_eleven:
        total -= 10
        aces_as_eleven -= 1

    return total


def is_soft_hand(cards: Sequence[int]) -> bool:
    total = sum(cards)
    aces_as_eleven = cards.count(11)

    while total > 21 and aces_as_eleven:
        total -= 10
        aces_as_eleven -= 1

    return aces_as_eleven > 0


def is_blackjack(cards: Sequence[int]) -> bool:
    return len(cards) == 2 and hand_value(cards) == 21


def baseline_blackjack_hit(player_cards: Sequence[int], dealer_upcard: int) -> bool:
    total = hand_value(player_cards)
    soft = is_soft_hand(player_cards)

    if soft:
        if total <= 17:
            return True
        if total == 18:
            return dealer_upcard in (9, 10, 11)
        return False

    if total <= 11:
        return True
    if total >= 17:
        return False
    if total == 12:
        return dealer_upcard not in (4, 5, 6)
    return dealer_upcard >= 7 or dealer_upcard == 11


def player_should_hit(player: PlayerState, player_cards: Sequence[int], dealer_upcard: int, rng: random.Random) -> bool:
    baseline = baseline_blackjack_hit(player_cards, dealer_upcard)
    total = hand_value(player_cards)
    error_rate = player.archetype.blackjack_error_rate + max(0.0, player.fear - 75.0) * 0.0025
    error_rate = min(0.65, error_rate)

    if rng.random() >= error_rate:
        return baseline

    if total <= 11 or total >= 20:
        return baseline
    if player.loss_streak >= 2 and total >= 15:
        return False
    if player.archetype.loss_bet_adjustment > 0 and total <= 15:
        return True
    return not baseline


def dealer_should_hit(cards: Sequence[int], config: BlackjackConfig) -> bool:
    total = hand_value(cards)
    if total < 17:
        return True
    if total > 17:
        return False
    return not config.dealer_stands_on_soft_17 and is_soft_hand(cards)


def play_blackjack(
    player: PlayerState,
    bet: int,
    shoe: BlackjackShoe,
    rng: random.Random,
    config: SimulationConfig,
) -> int:
    player_cards = [shoe.draw(), shoe.draw()]
    dealer_cards = [shoe.draw(), shoe.draw()]

    player_blackjack = is_blackjack(player_cards)
    dealer_blackjack = is_blackjack(dealer_cards)

    if player_blackjack and dealer_blackjack:
        return 0
    if player_blackjack:
        return int(round(bet * config.blackjack.blackjack_payout))
    if dealer_blackjack:
        return -bet

    while player_should_hit(player, player_cards, dealer_cards[0], rng):
        player_cards.append(shoe.draw())
        if hand_value(player_cards) > 21:
            return -bet

    while dealer_should_hit(dealer_cards, config.blackjack):
        dealer_cards.append(shoe.draw())

    player_total = hand_value(player_cards)
    dealer_total = hand_value(dealer_cards)

    if dealer_total > 21 or player_total > dealer_total:
        return bet
    if player_total == dealer_total:
        return 0
    return -bet


def play_round(
    player: PlayerState,
    bet: int,
    rng: random.Random,
    config: SimulationConfig,
    blackjack_shoe: BlackjackShoe,
) -> int:
    if player.game == "plinko":
        return play_plinko(bet, rng, config)
    if player.game == "slots":
        return play_slots(bet, rng, config)
    return play_blackjack(player, bet, blackjack_shoe, rng, config)


def simulate_day(
    day_number: int,
    starting_casino_balance: int,
    rng: random.Random,
    config: SimulationConfig,
) -> DaySummary:
    casino_balance = starting_casino_balance
    winning_players = 0
    losing_players = 0
    even_players = 0
    blackjack_shoe = BlackjackShoe(rng, config.blackjack)

    for _ in range(config.players_per_day):
        player = build_player(rng, config)

        while player.rounds_played < config.session.max_rounds_per_day:
            min_bet = get_min_bet(player.game, config)
            if player.balance < min_bet:
                if not maybe_switch_for_affordability(player, rng, config):
                    break
                continue

            bet = choose_bet(player, rng, config)
            if bet < min_bet:
                break

            balance_before_round = player.balance
            net_result = play_round(player, bet, rng, config, blackjack_shoe)
            player.balance += net_result
            player.rounds_played += 1
            player.rounds_in_current_game += 1
            casino_balance -= net_result

            update_streaks(player, net_result)
            update_fear(player, net_result, balance_before_round, config)

            if player.balance <= 0:
                break
            if should_leave(player, rng, config):
                break
            if should_switch_game(player, rng, config):
                new_game = pick_game(rng, player.archetype.game_preferences, exclude=(player.game,))
                apply_game_switch(player, new_game)

        player_net = player.balance - player.starting_credit
        if player_net > 0:
            winning_players += 1
        elif player_net < 0:
            losing_players += 1
        else:
            even_players += 1

    return DaySummary(
        day_number=day_number,
        casino_balance=casino_balance,
        daily_profit=casino_balance - starting_casino_balance,
        winning_players=winning_players,
        losing_players=losing_players,
        even_players=even_players,
    )


def print_summary(summary: DaySummary) -> None:
    print(f"Day {summary.day_number}")
    print(f"  Casino balance: {format_money(summary.casino_balance)}")
    print(f"  Casino change today: {format_delta(summary.daily_profit)}")
    print(f"  Winning players: {summary.winning_players:,}")
    print(f"  Losing players: {summary.losing_players:,}")
    print(f"  Broke even: {summary.even_players:,}")
    print()


def main() -> None:
    seed = resolve_seed(CONFIG)
    rng = random.Random(seed)
    casino_balance = CONFIG.casino_starting_balance

    print("Virtual Casino Simulation")
    print(f"Seed used: {seed}")
    print(f"Starting casino balance: {format_money(casino_balance)}")
    print()

    for day_number in range(1, CONFIG.days + 1):
        summary = simulate_day(day_number, casino_balance, rng, CONFIG)
        print_summary(summary)
        casino_balance = summary.casino_balance

    print(f"Final casino balance after {CONFIG.days} days: {format_money(casino_balance)}")


if __name__ == "__main__":
    main()
