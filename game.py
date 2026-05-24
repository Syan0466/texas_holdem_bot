import random
import sys
import time
from cards import Card, Rank, Suit, HandRank, best_hand, is_better_hand
from bot_strategy import BotStrategy


class Player:
    def __init__(self, name, chips=200):
        self.name = name
        self.chips = chips
        self.hand = []
        self.has_folded = False
        self.current_bet = 0          # total bet in the current street
        self.total_bet = 0            # total bet in the entire hand
        self.is_all_in = False

    def reset_for_new_hand(self):
        self.hand = []
        self.has_folded = False
        self.current_bet = 0
        self.total_bet = 0
        self.is_all_in = False

    def __str__(self):
        return f"{self.name}: {self.chips} chips"


class TexasHoldem:
    def __init__(self):
        self.player = Player("You")
        self.bot = Player("Bot")
        self.deck = []
        self.community_cards = []
        self.pot = 0
        self.current_bet = 0
        self.small_blind = 2
        self.big_blind = 5
        self.dealer_is_player = True
        self.game_over = False
        self.bot_strategy = BotStrategy()

    # ----------------------------------------------------------------------
    # Deck and dealing
    # ----------------------------------------------------------------------
    def create_deck(self):
        self.deck = [Card(rank, suit) for rank in Rank for suit in Suit]
        random.shuffle(self.deck)

    def deal_hole_cards(self):
        self.player.hand = [self.deck.pop(), self.deck.pop()]
        self.bot.hand = [self.deck.pop(), self.deck.pop()]

    def deal_community_cards(self, count):
        for _ in range(count):
            self.community_cards.append(self.deck.pop())

    # ----------------------------------------------------------------------
    # Blinds
    # ----------------------------------------------------------------------
    def post_blinds(self):
        if self.dealer_is_player:
            sb_player, bb_player = self.player, self.bot
        else:
            sb_player, bb_player = self.bot, self.player

        sb_player.chips -= self.small_blind
        sb_player.current_bet = self.small_blind
        sb_player.total_bet += self.small_blind
        self.pot += self.small_blind

        bb_player.chips -= self.big_blind
        bb_player.current_bet = self.big_blind
        bb_player.total_bet += self.big_blind
        self.pot += self.big_blind
        self.current_bet = self.big_blind

    # ----------------------------------------------------------------------
    # Display
    # ----------------------------------------------------------------------
    def display_game_state(self):
        print(f"\n{'='*60}")
        print(f"Pot: {self.pot} chips | Current bet: {self.current_bet}")
        print(f"You: {self.player.chips} chips | Bot: {self.bot.chips} chips")
        print(f"Your hand: {' '.join(str(c) for c in self.player.hand)}")
        if self.community_cards:
            print(f"Community cards: {' '.join(str(c) for c in self.community_cards)}")
        print(f"{'='*60}")

    # ----------------------------------------------------------------------
    # Player input
    # ----------------------------------------------------------------------
    def get_player_action(self, can_check=False):
        valid_actions = ['fold', 'check', 'raise', 'all-in', 'help', 'exit'] if can_check else \
                        ['fold', 'call', 'raise', 'all-in', 'help', 'exit']
        while True:
            if can_check:
                prompt = "\nYour action (fold/check/raise/all-in/help/exit): "
            else:
                need = self.current_bet - self.player.current_bet
                prompt = f"\nNeed to call {need}. Your action (fold/call/raise/all-in/help/exit): "

            action = input(prompt).strip().lower()
            if action == 'exit':
                print("\nGood Bye!")
                sys.exit(0)
            elif action == 'help':
                self.show_help()
            elif action == 'fold':
                return 'fold', 0
            elif action == 'check' and can_check:
                return 'check', 0
            elif action == 'call' and not can_check:
                call_amount = self.current_bet - self.player.current_bet
                call_amount = min(call_amount, self.player.chips)
                return 'call', call_amount
            elif action == 'raise':
                amount = self.get_raise_amount()
                if amount is not None:
                    return 'raise', amount
            elif action in ('all-in', 'all in'):
                return 'all-in', self.player.chips
            else:
                print(f"Invalid action! Valid: {', '.join(valid_actions)}")

    def get_raise_amount(self):
        while True:
            try:
                print(f"Your chips: {self.player.chips}")
                amount = input("Enter raise amount (or 'back'): ").strip().lower()
                if amount == 'back':
                    return None
                amount = int(amount)
                if amount <= 0:
                    print("Raise must be positive!")
                    continue
                if amount > self.player.chips:
                    print(f"Not enough chips! You have {self.player.chips}")
                    continue
                if amount == self.player.chips:
                    print("That's all your chips - going all-in!")
                return amount
            except ValueError:
                print("Invalid number!")

    # ----------------------------------------------------------------------
    # Bot action 
    # ----------------------------------------------------------------------
    def bot_action(self, can_check=False):
        opponent_action = 'check' if can_check else \
                          ('raise' if self.current_bet > self.bot.current_bet else 'call')

        state = {
            'street': self._get_street(),
            'hand': self.bot.hand,
            'community': self.community_cards.copy(),
            'pot': self.pot,
            'current_bet': self.current_bet,
            'my_bet': self.bot.current_bet,
            'my_chips': self.bot.chips,
            'can_check': can_check,
            'opponent_action': opponent_action,
            'big_blind': self.big_blind,
            'is_dealer': not self.dealer_is_player,
        }
        action, amount = self.bot_strategy.decide_action(state)
        return action, amount

    def _get_street(self):
        n = len(self.community_cards)
        if n == 0:
            return 'preflop'
        elif n == 3:
            return 'flop'
        elif n == 4:
            return 'turn'
        else:
            return 'river'

    # ----------------------------------------------------------------------
    # Execute an action 
    # ----------------------------------------------------------------------
    def execute_action(self, player, action, amount):
        if action == 'fold':
            player.has_folded = True
            print(f"{player.name} folds!")
        elif action == 'check':
            print(f"{player.name} checks")
        elif action == 'call':
            player.chips -= amount
            player.current_bet += amount
            player.total_bet += amount
            self.pot += amount
            if player.chips == 0:
                player.is_all_in = True
            print(f"{player.name} calls ({amount} chips)")
        elif action == 'raise':
            player.chips -= amount
            player.current_bet += amount
            player.total_bet += amount
            self.pot += amount
            self.current_bet = player.current_bet
            if player.chips == 0:
                player.is_all_in = True
            if player.is_all_in:
                print(f"{player.name} raises ALL-IN! ({amount} chips)")
            else:
                print(f"{player.name} raises to {player.current_bet} chips")
        elif action == 'all-in':
            all_in_amount = player.chips
            player.current_bet += all_in_amount
            player.total_bet += all_in_amount
            self.pot += all_in_amount
            player.chips = 0
            player.is_all_in = True
            if player.current_bet > self.current_bet:
                self.current_bet = player.current_bet
            print(f"{player.name} goes ALL-IN! ({all_in_amount} chips)")

    # ----------------------------------------------------------------------
    # Betting round logic (with safety counter)
    # ----------------------------------------------------------------------
    def betting_round(self, first_player_is_human):
        if self.player.has_folded or self.bot.has_folded:
            return

        actions_this_round = 0
        max_actions = 100  # safety limit

        while actions_this_round < max_actions:
            actor = self.player if first_player_is_human else self.bot

            if actor.has_folded or actor.is_all_in:
                if (self.player.has_folded or self.player.is_all_in) and \
                   (self.bot.has_folded or self.bot.is_all_in):
                    break
                first_player_is_human = not first_player_is_human
                continue

            if actor == self.player:
                self.display_game_state()
                can_check = actor.current_bet == self.current_bet
                action, amount = self.get_player_action(can_check)
            else:
                print("\nBot is thinking...")
                time.sleep(1)
                can_check = self.bot.current_bet == self.current_bet
                action, amount = self.bot_action(can_check)

            self.execute_action(actor, action, amount)
            actions_this_round += 1

            if self.player.has_folded or self.bot.has_folded:
                break

            if actor.has_folded or actor.is_all_in:
                if (self.player.has_folded or self.player.is_all_in) and \
                   (self.bot.has_folded or self.bot.is_all_in):
                    break
                first_player_is_human = not first_player_is_human
                continue

            first_player_is_human = not first_player_is_human

            if actions_this_round >= 2 and \
               self.player.current_bet == self.current_bet and \
               self.bot.current_bet == self.current_bet:
                break

    # ----------------------------------------------------------------------
    # All-in excess adjustment
    # ----------------------------------------------------------------------
    def adjust_all_in_bets(self):
        p_total = self.player.total_bet
        b_total = self.bot.total_bet
        if p_total == b_total:
            return
        min_bet = min(p_total, b_total)
        if p_total > min_bet:
            excess = p_total - min_bet
            self.player.chips += excess
            self.player.total_bet -= excess
            self.pot -= excess
            print(f"Returning {excess} excess chips to {self.player.name}")
        if b_total > min_bet:
            excess = b_total - min_bet
            self.bot.chips += excess
            self.bot.total_bet -= excess
            self.pot -= excess
            print(f"Returning {excess} excess chips to {self.bot.name}")

    # ----------------------------------------------------------------------
    # Determine winner
    # ----------------------------------------------------------------------
    def determine_winner(self):
        if self.player.has_folded:
            return self.bot
        if self.bot.has_folded:
            return self.player

        player_cards = self.player.hand + self.community_cards
        bot_cards = self.bot.hand + self.community_cards

        p_rank, p_vals = best_hand(player_cards)
        b_rank, b_vals = best_hand(bot_cards)

        print(f"\n=== Showdown ===")
        print(f"Community cards: {' '.join(str(c) for c in self.community_cards)}")
        print(f"Your cards: {' '.join(str(c) for c in self.player.hand)}")
        print(f"Bot's cards: {' '.join(str(c) for c in self.bot.hand)}")
        print(f"Your hand: {p_rank.get_name()}")
        print(f"Bot's hand: {b_rank.get_name()}")

        result = is_better_hand((p_rank, p_vals), (b_rank, b_vals))
        if result == 1:
            winner = self.player
        elif result == -1:
            winner = self.bot
        else:
            winner = None

        if winner:
            win_rank = p_rank if winner == self.player else b_rank
            print(f"\n🏆 {winner.name} wins with {win_rank.get_name()}!")
        else:
            print("\n🤝 It's a tie!")

        return winner

    # ----------------------------------------------------------------------
    # Award pot
    # ----------------------------------------------------------------------
    def award_pot(self, winner, is_fold=False):
        if not is_fold:
            self.adjust_all_in_bets()

        if winner is None:
            half = self.pot // 2
            self.player.chips += half
            self.bot.chips += self.pot - half
            print(f"Pot split: {half} chips each")
        else:
            winner.chips += self.pot
            print(f"{winner.name} wins {self.pot} chips!")

    # ----------------------------------------------------------------------
    # Game over check
    # ----------------------------------------------------------------------
    def check_game_over(self):
        if self.game_over:
            return True
        if self.player.chips <= 0:
            print("\n" + "="*60)
            print("GAME OVER - Bot wins! You're out of chips!")
            print("="*60)
            self.game_over = True
            return True
        elif self.bot.chips <= 0:
            print("\n" + "="*60)
            print("CONGRATULATIONS! You win! Bot is out of chips!")
            print("="*60)
            self.game_over = True
            return True
        return False

    # ----------------------------------------------------------------------
    # Help text
    # ----------------------------------------------------------------------
    def show_help(self):
        print("\n" + "="*60)
        print("Each player combines their 2 private cards and 5 shared community cards")
        print("to pick the best 5-card hand. Compare hands following official Texas")
        print("Hold'em hand rankings. Tied hand ranks are broken by sequential kicker")
        print("comparison from highest to lowest.")
        print("="*60)
        print("\nTEXAS HOLD'EM HAND RANKINGS (highest to lowest):")
        print("="*60)
        print("10. Royal Flush      - A,K,Q,J,10 same suit")
        print(" 9. Straight Flush   - Five sequential, same suit")
        print(" 8. Four of a Kind   - Four of same rank")
        print(" 7. Full House       - Three of a kind + Pair")
        print(" 6. Flush            - Five same suit")
        print(" 5. Straight         - Five sequential")
        print("                       (A-2-3-4-5 is the lowest straight)")
        print(" 4. Three of a Kind  - Three of same rank")
        print(" 3. Two Pair         - Two different pairs")
        print(" 2. One Pair         - Two of same rank")
        print(" 1. High Card        - Highest card wins")
        print("="*60)

    # ----------------------------------------------------------------------
    # Play a single hand
    # ----------------------------------------------------------------------
    def play_hand(self):
        if self.player.chips < self.big_blind:
            print(f"\nYou can't afford big blind ({self.big_blind})!")
            self.player.chips = 0
            return
        if self.bot.chips < self.big_blind:
            print(f"\nBot can't afford big blind ({self.big_blind})!")
            self.bot.chips = 0
            return

        self.player.reset_for_new_hand()
        self.bot.reset_for_new_hand()
        self.community_cards = []
        self.pot = 0
        self.current_bet = 0

        self.create_deck()
        self.post_blinds()
        if self.check_game_over():
            return

        self.deal_hole_cards()

        dealer_name = 'You' if self.dealer_is_player else 'Bot'
        print(f"\n{'='*60}")
        print(f"NEW HAND - {dealer_name} is dealer")
        print(f"{'='*60}")

        def handle_round_end():
            if self.player.has_folded or self.bot.has_folded:
                winner = self.determine_winner()
                self.award_pot(winner, is_fold=True)
                self.check_game_over()
                return True

            if (self.player.is_all_in or self.bot.is_all_in) and \
               self.player.current_bet == self.current_bet and \
               self.bot.current_bet == self.current_bet:
                remaining = 5 - len(self.community_cards)
                if remaining > 0:
                    print(f"\nDealing remaining {remaining} community cards...")
                    self.deal_community_cards(remaining)
                winner = self.determine_winner()
                self.award_pot(winner, is_fold=False)
                self.check_game_over()
                return True

            return False

        # Pre-flop
        print("\n--- Pre-Flop ---")
        self.betting_round(first_player_is_human=self.dealer_is_player)
        if handle_round_end():
            return

        first_actor_is_human = not self.dealer_is_player

        # Flop
        print("\n--- Flop ---")
        self.current_bet = 0
        self.player.current_bet = 0
        self.bot.current_bet = 0
        self.deal_community_cards(3)
        self.betting_round(first_player_is_human=first_actor_is_human)
        if handle_round_end():
            return

        # Turn
        print("\n--- Turn ---")
        self.current_bet = 0
        self.player.current_bet = 0
        self.bot.current_bet = 0
        self.deal_community_cards(1)
        self.betting_round(first_player_is_human=first_actor_is_human)
        if handle_round_end():
            return

        # River
        print("\n--- River ---")
        self.current_bet = 0
        self.player.current_bet = 0
        self.bot.current_bet = 0
        self.deal_community_cards(1)
        self.betting_round(first_player_is_human=first_actor_is_human)

        winner = self.determine_winner()
        self.award_pot(winner, is_fold=False)
        self.check_game_over()

        self.dealer_is_player = not self.dealer_is_player

    # ----------------------------------------------------------------------
    # Start screen and main loop
    # ----------------------------------------------------------------------
    def start_screen(self):
        print("="*60)
        print("WELCOME TO TEXAS HOLD'EM!")
        print("="*60)
        print(f"You start with {self.player.chips} chips")
        print(f"Bot starts with {self.bot.chips} chips")
        print("Blinds: 2/5")
        print("="*60)

        while True:
            print("\nType 'begin' to start, 'help' for rules, 'exit' to quit")
            cmd = input("> ").strip().lower()
            if cmd == 'begin':
                break
            elif cmd == 'help':
                self.show_help()
            elif cmd == 'exit':
                print("\nGood Bye!")
                sys.exit(0)
            else:
                print("Invalid input! Please type 'begin', 'help', or 'exit'.")

    def play_game(self):
        self.start_screen()
        while not self.game_over:
            self.play_hand()
            if self.check_game_over():
                break
            input("\nPress Enter to continue to next hand...")


if __name__ == "__main__":
    game = TexasHoldem()
    game.play_game()


