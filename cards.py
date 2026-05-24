from enum import Enum
from collections import Counter

class Suit(Enum):
    HEARTS = '♥'
    DIAMONDS = '♦'
    CLUBS = '♣'
    SPADES = '♠'

class Rank(Enum):
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14

class HandRank(Enum):
    HIGH_CARD = 1
    ONE_PAIR = 2
    TWO_PAIR = 3
    THREE_OF_A_KIND = 4
    STRAIGHT = 5
    FLUSH = 6
    FULL_HOUSE = 7
    FOUR_OF_A_KIND = 8
    STRAIGHT_FLUSH = 9
    ROYAL_FLUSH = 10

    def get_name(self):
        names = {
            1: "High Card",
            2: "One Pair",
            3: "Two Pair",
            4: "Three of a Kind",
            5: "Straight",
            6: "Flush",
            7: "Full House",
            8: "Four of a Kind",
            9: "Straight Flush",
            10: "Royal Flush"
        }
        return names[self.value]

class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
        self.value = rank.value
    
    def __str__(self):
        s = {14:'A', 13:'K', 12:'Q', 11:'J', 10:'10'}
        return f"{s.get(self.value, str(self.value))}{self.suit.value}"

def evaluate_5_cards(cards):
    """evaluate hand sizes"""
    v = sorted([c.value for c in cards], reverse=True)#Sort the hand
    suits = [c.suit for c in cards]

    flush = False
    if len(set(suits)) == 1:
        flush = True

    straight = False
    if len(set(v)) == 5 and max(v) - min(v) == 4:
        straight = True

    if flush and straight and v[0] == 14 and v[-1] == 10:
        return (HandRank.ROYAL_FLUSH, [14])
    
    if v == [14, 5, 4, 3, 2]: #deal with [A,2,3,4,5]
        straight = True 
        v = [5, 4, 3, 2, 1]

    if flush and straight:#Straight Flush
        return (HandRank.STRAIGHT_FLUSH, [v[0]])
    
    counts = Counter(v).most_common()
    
    if counts[0][1] == 4:#Four of a Kind
        return (HandRank.FOUR_OF_A_KIND, [counts[0][0], counts[1][0]])

    if counts[0][1] == 3 and counts[1][1] == 2:#Full House
        return (HandRank.FULL_HOUSE, [counts[0][0], counts[1][0]])

    if flush:#Flush
        return (HandRank.FLUSH, v)

    if straight:#Straight
        return (HandRank.STRAIGHT, [v[0]])

    if counts[0][1] == 3:#Three of a Kind
        return (HandRank.THREE_OF_A_KIND, [counts[0][0]] + [c[0] for c in counts[1:]][:2])

    if counts[0][1] == 2 and counts[1][1] == 2:#Two Pair
        return (HandRank.TWO_PAIR, [counts[0][0], counts[1][0], counts[2][0]])

    if counts[0][1] == 2:#One Pair
        return (HandRank.ONE_PAIR, [counts[0][0]] + [c[0] for c in counts[1:]][:3])
    
    return (HandRank.HIGH_CARD, v[:5])#High Card

def is_better_hand(hand1, hand2):
    """Compare hand sizes"""
    rank1, values1 = hand1
    rank2, values2 = hand2
    
    # Compare hand types
    if rank1.value != rank2.value:
        if rank1.value > rank2.value:
            return 1
        else:
            return -1
    
    # Compare kicker
    for i in range(len(values1)):
        v1 = values1[i]
        v2 = values2[i]
        if v1 != v2:
            if v1 > v2:
                return 1
            else:
                return -1
    return 0

def best_hand(cards, chosen=[]):
    """find the best hand in all combinations of 7 cards """
    # already has 5 cards → evaluate it 
    if len(chosen) == 5:
        return evaluate_5_cards(chosen)

    # No more cards to choose from → this path is invalid
    if not cards:
        return (HandRank.HIGH_CARD, [0, 0, 0, 0, 0])
    
    # when you face a card, you can choose it or not
    pick = best_hand(cards[1:], chosen + [cards[0]]) 
    skip = best_hand(cards[1:], chosen)
    
    # find the biggest hand
    if is_better_hand(pick, skip) == 1:
        return pick
    else:
        return skip



if __name__ == "__main__":
    print("=== Test 1: Flush vs Straight ===")
    community = [
        Card(Rank.NINE, Suit.HEARTS), Card(Rank.TEN, Suit.HEARTS), 
        Card(Rank.THREE, Suit.HEARTS), Card(Rank.SEVEN, Suit.DIAMONDS), 
        Card(Rank.EIGHT, Suit.CLUBS)
    ]
    p1 = [Card(Rank.TWO, Suit.HEARTS), Card(Rank.SIX, Suit.HEARTS)] + community
    p2 = [Card(Rank.FIVE, Suit.SPADES), Card(Rank.SIX, Suit.CLUBS)] + community
    r1, v1 = best_hand(p1)
    r2, v2 = best_hand(p2)
    print(f"Community: {' '.join(str(c) for c in community)}")
    print(f"Player 1: {r1.get_name()} (values: {v1})")
    print(f"Player 2: {r2.get_name()} (values: {v2})")
    result = is_better_hand((r1, v1), (r2, v2))
    if result == 1:
        print("Winner: Player 1")
    elif result == -1:
        print("Winner: Player 2")
    else:
        print("Result: Tie!")



    print("\n=== Test 2: Higher Straight vs Lower Straight ===")
    community = [
        Card(Rank.NINE, Suit.HEARTS), Card(Rank.TEN, Suit.SPADES), 
        Card(Rank.THREE, Suit.CLUBS), Card(Rank.SEVEN, Suit.DIAMONDS), 
        Card(Rank.EIGHT, Suit.CLUBS)
    ]
    p1 = [Card(Rank.JACK, Suit.HEARTS), Card(Rank.TWO, Suit.DIAMONDS)] + community
    p2 = [Card(Rank.QUEEN, Suit.SPADES), Card(Rank.SIX, Suit.CLUBS)] + community
    r1, v1 = best_hand(p1)
    r2, v2 = best_hand(p2)
    print(f"Community: {' '.join(str(c) for c in community)}")
    print(f"Player 1: {r1.get_name()} (values: {v1})")
    print(f"Player 2: {r2.get_name()} (values: {v2})")
    result = is_better_hand((r1, v1), (r2, v2))
    if result == 1:
        print("Winner: Player 1")
    elif result == -1:
        print("Winner: Player 2")
    else:
        print("Result: Tie!")



    print("\n=== Test 3: Straight Flush ===")
    community = [
        Card(Rank.NINE, Suit.SPADES), Card(Rank.TEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES), Card(Rank.SEVEN, Suit.DIAMONDS),
        Card(Rank.EIGHT, Suit.CLUBS)
    ]
    p1 = [Card(Rank.QUEEN, Suit.SPADES), Card(Rank.KING, Suit.SPADES)] + community
    p2 = [Card(Rank.ACE, Suit.HEARTS), Card(Rank.KING, Suit.HEARTS)] + community
    r1, v1 = best_hand(p1)
    r2, v2 = best_hand(p2)
    print(f"Community: {' '.join(str(c) for c in community)}")
    print(f"Player 1: {r1.get_name()} (values: {v1})")
    print(f"Player 2: {r2.get_name()} (values: {v2})")
    result = is_better_hand((r1, v1), (r2, v2))
    if result == 1:
        print("Winner: Player 1")
    elif result == -1:
        print("Winner: Player 2")
    else:
        print("Result: Tie!")



    print("\n=== Test 4: Wheel Straight (A-2-3-4-5) ===")
    community = [
        Card(Rank.TWO, Suit.HEARTS), Card(Rank.THREE, Suit.SPADES),
        Card(Rank.FOUR, Suit.CLUBS), Card(Rank.NINE, Suit.DIAMONDS),
        Card(Rank.TEN, Suit.HEARTS)
    ]
    p1 = [Card(Rank.ACE, Suit.SPADES), Card(Rank.FIVE, Suit.HEARTS)] + community
    p2 = [Card(Rank.ACE, Suit.HEARTS), Card(Rank.KING, Suit.DIAMONDS)] + community
    r1, v1 = best_hand(p1)
    r2, v2 = best_hand(p2)
    print(f"Community: {' '.join(str(c) for c in community)}")
    print(f"Player 1: {r1.get_name()} (values: {v1})")
    print(f"Player 2: {r2.get_name()} (values: {v2})")
    result = is_better_hand((r1, v1), (r2, v2))
    if result == 1:
        print("Winner: Player 1")
    elif result == -1:
        print("Winner: Player 2")
    else:
        print("Result: Tie!")



    print("\n=== Test 5: One Pair Compare Kickers ===")
    community = [
        Card(Rank.ACE, Suit.HEARTS), Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS), Card(Rank.SIX, Suit.SPADES),
        Card(Rank.THREE, Suit.HEARTS)
    ]
    p1 = [Card(Rank.JACK, Suit.DIAMONDS), Card(Rank.TWO, Suit.CLUBS)] + community
    p2 = [Card(Rank.TEN, Suit.SPADES), Card(Rank.FIVE, Suit.HEARTS)] + community
    r1, v1 = best_hand(p1)
    r2, v2 = best_hand(p2)
    print(f"Community: {' '.join(str(c) for c in community)}")
    print(f"Player 1: {r1.get_name()} (values: {v1})")
    print(f"Player 2: {r2.get_name()} (values: {v2})")
    result = is_better_hand((r1, v1), (r2, v2))
    if result == 1:
        print("Winner: Player 1")
    elif result == -1:
        print("Winner: Player 2")
    else:
        print("Result: Tie!")



    print("\n=== Test 6: Tie! Same Hands ===")
    community = [
        Card(Rank.ACE, Suit.HEARTS), Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.CLUBS), Card(Rank.JACK, Suit.DIAMONDS),
        Card(Rank.NINE, Suit.HEARTS)
    ]
    p1 = [Card(Rank.ACE, Suit.SPADES), Card(Rank.KING, Suit.HEARTS)] + community
    p2 = [Card(Rank.ACE, Suit.DIAMONDS), Card(Rank.KING, Suit.CLUBS)] + community
    r1, v1 = best_hand(p1)
    r2, v2 = best_hand(p2)
    print(f"Community: {' '.join(str(c) for c in community)}")
    print(f"Player 1: {r1.get_name()} (values: {v1})")
    print(f"Player 2: {r2.get_name()} (values: {v2})")
    result = is_better_hand((r1, v1), (r2, v2))
    if result == 1:
        print("Winner: Player 1")
    elif result == -1:
        print("Winner: Player 2")
    else:
        print("Result: Tie!")


