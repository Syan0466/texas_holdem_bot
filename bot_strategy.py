import random
from collections import Counter
from cards import Card, Rank, Suit, HandRank, best_hand


class BotStrategy:
    """
    Bot strategy:
      - Post‑flop all‑in requires at least a pair or a draw.
      - Raise sizing is based on big blinds (pre‑flop) or pot fractions (post‑flop).
      - Pre‑flop & post‑flop vs opponent all‑in: strong hands call, small hands hero call 20%.
    """

    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)

    # ------------------------------------------------------------
    # Public entry point called from game.py
    # ------------------------------------------------------------
    def decide_action(self, state):
        street = state['street']
        if street == 'preflop':
            return self._decide_preflop(state)
        elif street == 'flop':
            return self._decide_postflop(state, 'flop')
        elif street == 'turn':
            return self._decide_postflop(state, 'turn')
        elif street == 'river':
            return self._decide_postflop(state, 'river')
        else:
            return 'check', 0

    # ------------------------------------------------------------------
    # Pre‑flop decision
    # ------------------------------------------------------------------
    def _decide_preflop(self, s):
        hand = s['hand']
        bb = s['big_blind']
        current_bet = s['current_bet']
        my_bet = s['my_bet']
        my_chips = s['my_chips']
        can_check = s['can_check']
        is_dealer = s['is_dealer']

        opp_bet_amount = current_bet - my_bet
        opp_bet_ratio = opp_bet_amount / bb if bb > 0 else 0

        # detect if opponent is effectively all‑in (bet ≥ our stack)
        is_opp_allin = (opp_bet_amount >= my_chips)

        # ---------- OPPONENT ALL‑IN ----------
        if is_opp_allin:
            if self._is_strong_preflop_hand(hand):
                return 'call', min(opp_bet_amount, my_chips)
            # 20% hero call with weak hands
            if random.randint(1, 10) <= 2:
                return 'call', min(opp_bet_amount, my_chips)
            return 'fold', 0

        # ---------- HELPER FUNCTIONS ----------
        def is_pair():
            return hand[0].value == hand[1].value

        def is_suited():
            return hand[0].suit == hand[1].suit

        def is_connected():
            diff = abs(hand[0].value - hand[1].value)
            return diff in (1, 2)

        def is_trash():
            vals = sorted([c.value for c in hand])
            if vals in ([2, 3], [2, 4], [2, 5], [3, 5]):
                return not is_suited()
            return False

        rand = random.randint(1, 10)

        # --- FOLD (vs normal raises) ---
        if is_trash() and not can_check:
            if not (is_dealer and can_check):
                return 'fold', 0

        if opp_bet_ratio > 10:
            vals = sorted([c.value for c in hand], reverse=True)
            if not (is_pair() and hand[0].value >= 5) and not (vals[0] >= 7 and vals[1] >= 10):
                return 'fold', 0

        if is_dealer and can_check and is_trash():
            return 'fold', 0

        # --- ALL‑IN (bot initiative) ---
        if (is_pair() and hand[0].value >= 7) or (hand[0].value == 14 and hand[1].value >= 12):
            if opp_bet_ratio <= 8 and my_chips <= 30 * bb:
                return 'all-in', my_chips

        if is_suited() and is_connected():
            if rand <= 3 and opp_bet_ratio <= 10 and my_chips <= 30 * bb:
                return 'all-in', my_chips

        # --- RAISE ---
        if (is_pair() and hand[0].value >= 10) or \
           (hand[0].value == 14 and hand[1].value == 13) or \
           (hand[0].value == 14 and hand[1].value == 12) or \
           (hand[0].value == 13 and hand[1].value == 12):
            if opp_bet_ratio <= 5:
                mult = random.choice([3, 3.5, 4])
                raise_to = min(my_chips, current_bet + int(mult * bb))
                raise_to = max(raise_to, current_bet + 1)
                return 'raise', raise_to

        if (is_suited() and is_connected()) or (is_connected() and hand[0].value >= 6):
            if rand <= 4 and opp_bet_ratio <= 3:
                mult = random.uniform(2, 3)
                raise_to = min(my_chips, current_bet + int(mult * bb))
                raise_to = max(raise_to, current_bet + 1)
                return 'raise', raise_to

        # --- CHECK / CALL ---
        if can_check:
            return 'check', 0
        else:
            if not is_trash() and opp_bet_ratio <= 10:
                return 'call', min(opp_bet_amount, my_chips)

        return 'fold', 0

    # ------------------------------------------------------------------
    # Strong hand definition for calling pre‑flop all‑ins
    # ------------------------------------------------------------------
    def _is_strong_preflop_hand(self, hand):
        """Return True if hand is 88+ pair, TJs+ suited connector, or KQ+ high cards."""
        v1, v2 = hand[0].value, hand[1].value
        is_pair = (v1 == v2)
        is_suited = (hand[0].suit == hand[1].suit)
        diff = abs(v1 - v2)
        is_connected = diff in (1, 2)

        if is_pair and v1 >= 8:
            return True
        if is_suited and is_connected and min(v1, v2) >= 10:
            return True
        if not is_pair and min(v1, v2) >= 12:
            return True
        return False

    # ------------------------------------------------------------------
    # Post‑flop decisions
    # ------------------------------------------------------------------
    def _decide_postflop(self, s, street):
        hand = s['hand']
        community = s['community']
        pot = s['pot']
        current_bet = s['current_bet']
        my_bet = s['my_bet']
        my_chips = s['my_chips']
        can_check = s['can_check']

        opp_bet_amount = current_bet - my_bet
        pot_before = pot - opp_bet_amount if opp_bet_amount > 0 else pot
        opp_bet_pct = opp_bet_amount / pot_before if pot_before > 0 else 0.0

        # detect if opponent is effectively all‑in
        is_opp_allin = (opp_bet_amount >= my_chips)

        # --- Hand strength & draws ---
        cards = hand + community
        made_rank, _ = best_hand(cards)
        draws = self._detect_draws(cards)

        has_pair = made_rank == HandRank.ONE_PAIR
        has_two_pair = made_rank == HandRank.TWO_PAIR
        has_three = made_rank == HandRank.THREE_OF_A_KIND
        has_straight = made_rank == HandRank.STRAIGHT
        has_flush = made_rank == HandRank.FLUSH
        has_full = made_rank == HandRank.FULL_HOUSE
        has_four = made_rank == HandRank.FOUR_OF_A_KIND
        has_str_flush = made_rank in (HandRank.STRAIGHT_FLUSH, HandRank.ROYAL_FLUSH)

        made_hand = (has_pair or has_two_pair or has_three or
                     has_straight or has_flush or has_full or has_four or has_str_flush)
        strong = (has_two_pair or has_three or has_straight or has_flush or
                  has_full or has_four or has_str_flush)

        has_draw = draws['flush_draw'] or draws['straight_draw']

        # ---------- OPPONENT ALL‑IN (post‑flop) ----------
        if is_opp_allin:
            # Snap call with at least a pair or a draw
            if made_hand or has_draw:
                return 'call', min(opp_bet_amount, my_chips)
            # Hero call 20% of the time with nothing
            if random.randint(1, 10) <= 2:
                return 'call', min(opp_bet_amount, my_chips)
            return 'fold', 0

        # ---------- NORMAL BETTING (opponent not all‑in) ----------
        rand = random.randint(1, 10)

        # --- FOLD ---
        if not made_hand and not has_draw:
            if street in ('flop', 'turn') and opp_bet_pct >= 0.9:
                return 'fold', 0
            if street == 'river' and opp_bet_pct >= 1.0 and not has_pair:
                return 'fold', 0

        # --- ALL‑IN (bot initiative) ---
        if made_hand:
            if street == 'flop' and my_chips <= pot * 2:
                return 'all-in', my_chips
            if street in ('turn', 'river') and my_chips <= pot * 3:
                return 'all-in', my_chips

        if has_draw:
            if street == 'flop' and rand in (2, 3) and opp_bet_pct <= 0.3:
                return 'all-in', my_chips
            if street == 'turn' and rand == 2 and opp_bet_pct <= 0.3:
                return 'all-in', my_chips
            if street == 'river' and rand in (1, 2) and opp_bet_pct <= 0.4:
                return 'all-in', my_chips

        # --- RAISE ---
        if strong and opp_bet_pct <= 0.5:
            frac = random.uniform(0.75, 1.0)
            raise_amt = int(pot_before * frac)
            raise_to = min(my_chips, current_bet + max(raise_amt, 1))
            raise_to = max(raise_to, current_bet + 1)
            return 'raise', raise_to

        if has_pair and opp_bet_pct <= 0.5:
            frac = random.uniform(0.5, 0.75)
            raise_amt = int(pot_before * frac)
            raise_to = min(my_chips, current_bet + max(raise_amt, 1))
            raise_to = max(raise_to, current_bet + 1)
            return 'raise', raise_to

        if street == 'flop' and rand in (3, 4, 5) and not made_hand and opp_bet_pct <= 0.4:
            frac = random.uniform(0.5, 0.75)
            raise_amt = int(pot_before * frac)
            raise_to = min(my_chips, current_bet + max(raise_amt, 1))
            raise_to = max(raise_to, current_bet + 1)
            return 'raise', raise_to
        if street == 'turn' and rand in (4, 5, 6) and not made_hand and opp_bet_pct <= 0.3:
            frac = random.uniform(0.6, 0.9)
            raise_amt = int(pot_before * frac)
            raise_to = min(my_chips, current_bet + max(raise_amt, 1))
            raise_to = max(raise_to, current_bet + 1)
            return 'raise', raise_to
        if street == 'river' and rand in (5, 6, 7) and opp_bet_pct <= 0.3:
            frac = random.uniform(0.5, 0.8)
            raise_amt = int(pot_before * frac)
            raise_to = min(my_chips, current_bet + max(raise_amt, 1))
            raise_to = max(raise_to, current_bet + 1)
            return 'raise', raise_to

        # --- CHECK / CALL ---
        if can_check:
            return 'check', 0
        else:
            if street == 'flop':
                if opp_bet_pct <= 0.6 or (pot_before >= 2 * opp_bet_amount):
                    return 'call', min(opp_bet_amount, my_chips)
            elif street == 'turn':
                if opp_bet_pct <= 0.7:
                    return 'call', min(opp_bet_amount, my_chips)
            else:  # river
                if opp_bet_pct <= 0.8 or has_pair:
                    return 'call', min(opp_bet_amount, my_chips)

        return 'fold', 0

    # ------------------------------------------------------------------
    # Draw detection
    # ------------------------------------------------------------------
    def _detect_draws(self, cards):
        n = len(cards)
        if n < 4:
            return {'flush_draw': False, 'straight_draw': False}

        suits = [c.suit for c in cards]
        ranks = [c.value for c in cards]

        suit_counts = Counter(suits)
        flush_draw = any(cnt == 4 for cnt in suit_counts.values())

        distinct_ranks = sorted(set(ranks))
        straight_draw = False
        if len(distinct_ranks) >= 4:
            for i in range(len(distinct_ranks) - 3):
                window = distinct_ranks[i:i+4]
                if window[3] - window[0] <= 4:
                    straight_draw = True
                    break
            if {14, 2, 3, 4}.issubset(set(distinct_ranks)):
                straight_draw = True

        return {'flush_draw': flush_draw, 'straight_draw': straight_draw}


# ------------------------------------------------------------------
# Test cases (run this file directly to see example decisions)
# ------------------------------------------------------------------
if __name__ == "__main__":
    from cards import Card, Rank, Suit
    bot = BotStrategy(seed=42)  # fixed seed for reproducible output

    def test_preflop_strong_allin():
        print("=== Preflop: strong hand vs opponent all-in ===")
        state = {
            'street': 'preflop',
            'hand': [Card(Rank.ACE, Suit.HEARTS), Card(Rank.ACE, Suit.SPADES)],
            'community': [],
            'pot': 200,
            'current_bet': 100,
            'my_bet': 5,
            'my_chips': 95,
            'can_check': False,
            'opponent_action': 'raise',
            'big_blind': 5,
            'is_dealer': False,
        }
        action, amount = bot.decide_action(state)
        print(f"Hand: AA -> {action} {amount}")

    def test_preflop_weak_hero():
        print("\n=== Preflop: weak hand vs all-in (20% hero call) ===")
        state = {
            'street': 'preflop',
            'hand': [Card(Rank.TWO, Suit.HEARTS), Card(Rank.SEVEN, Suit.DIAMONDS)],
            'community': [],
            'pot': 200,
            'current_bet': 100,
            'my_bet': 5,
            'my_chips': 95,
            'can_check': False,
            'opponent_action': 'raise',
            'big_blind': 5,
            'is_dealer': False,
        }
        for i in range(5):
            action, amount = bot.decide_action(state)
            print(f"Test {i+1}: 27o -> {action} {amount}")

    def test_flop_made_hand():
        print("\n=== Flop: top pair vs normal bet ===")
        state = {
            'street': 'flop',
            'hand': [Card(Rank.ACE, Suit.HEARTS), Card(Rank.KING, Suit.SPADES)],
            'community': [Card(Rank.ACE, Suit.CLUBS), Card(Rank.SEVEN, Suit.DIAMONDS), Card(Rank.TWO, Suit.HEARTS)],
            'pot': 30,
            'current_bet': 10,
            'my_bet': 0,
            'my_chips': 190,
            'can_check': False,
            'opponent_action': 'raise',
            'big_blind': 5,
            'is_dealer': False,
        }
        action, amount = bot.decide_action(state)
        print(f"AK on A72 board -> {action} {amount}")

    def test_flop_air_vs_small_bet():
        print("\n=== Flop: air vs small bet ===")
        state = {
            'street': 'flop',
            'hand': [Card(Rank.TWO, Suit.HEARTS), Card(Rank.SEVEN, Suit.DIAMONDS)],
            'community': [Card(Rank.NINE, Suit.CLUBS), Card(Rank.JACK, Suit.SPADES), Card(Rank.QUEEN, Suit.HEARTS)],
            'pot': 30,
            'current_bet': 5,
            'my_bet': 0,
            'my_chips': 190,
            'can_check': False,
            'opponent_action': 'raise',
            'big_blind': 5,
            'is_dealer': False,
        }
        action, amount = bot.decide_action(state)
        print(f"27o on JQ9 board -> {action} {amount}")

    def test_turn_draw_opponent_allin():
        print("\n=== Turn: flush draw vs opponent all-in ===")
        state = {
            'street': 'turn',
            'hand': [Card(Rank.ACE, Suit.HEARTS), Card(Rank.KING, Suit.HEARTS)],
            'community': [Card(Rank.THREE, Suit.HEARTS), Card(Rank.SEVEN, Suit.HEARTS),
                          Card(Rank.EIGHT, Suit.CLUBS), Card(Rank.TWO, Suit.SPADES)],
            'pot': 50,
            'current_bet': 1000,   # opponent shoves
            'my_bet': 10,
            'my_chips': 80,
            'can_check': False,
            'opponent_action': 'raise',
            'big_blind': 5,
            'is_dealer': True,
        }
        action, amount = bot.decide_action(state)
        print(f"Nut flush draw vs shove -> {action} {amount}")

    def test_river_bluff_spot():
        print("\n=== River: air, potential bluff raise ===")
        state = {
            'street': 'river',
            'hand': [Card(Rank.TWO, Suit.HEARTS), Card(Rank.SEVEN, Suit.DIAMONDS)],
            'community': [Card(Rank.NINE, Suit.CLUBS), Card(Rank.JACK, Suit.SPADES),
                          Card(Rank.QUEEN, Suit.HEARTS), Card(Rank.FOUR, Suit.SPADES),
                          Card(Rank.KING, Suit.CLUBS)],
            'pot': 40,
            'current_bet': 8,
            'my_bet': 0,
            'my_chips': 180,
            'can_check': False,
            'opponent_action': 'raise',
            'big_blind': 5,
            'is_dealer': True,
        }
        action, amount = bot.decide_action(state)
        print(f"27o on high card board, bet 8 -> {action} {amount}")

    # Run tests
    test_preflop_strong_allin()
    test_preflop_weak_hero()
    test_flop_made_hand()
    test_flop_air_vs_small_bet()
    test_turn_draw_opponent_allin()
    test_river_bluff_spot()




