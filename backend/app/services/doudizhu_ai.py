"""
斗地主 AI 决策模块 - 规则驱动
负责: 叫地主评分、出牌选择
"""
import random
from typing import List, Dict, Optional, Tuple

# ============================================================
# 牌定义 (与 games.py 保持一致)
# ============================================================
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2"]
RANK_VALUES = {r: i for i, r in enumerate(RANKS)}
SMALL_JOKER = "🃏小王"
BIG_JOKER = "🃏大王"

# ============================================================
# 工具函数
# ============================================================

def _card_rank(card: str) -> int:
    if card == SMALL_JOKER:
        return 13
    if card == BIG_JOKER:
        return 14
    rank_str = card[1:]
    return RANK_VALUES.get(rank_str, 0)


def _get_rank_str(card: str) -> str:
    if card in (SMALL_JOKER, BIG_JOKER):
        return card
    return card[1:]


def _rank_val_to_str(v: int) -> str:
    if v == 13:
        return SMALL_JOKER
    if v == 14:
        return BIG_JOKER
    return RANKS[v]


def _build_rank_groups(hand: List[str]) -> Dict[str, List[str]]:
    """将手牌按点数分组 {rank_str: [cards]}"""
    groups: Dict[str, List[str]] = {}
    for c in hand:
        r = _get_rank_str(c)
        if r not in groups:
            groups[r] = []
        groups[r].append(c)
    return groups


# ============================================================
# AI 叫地主
# ============================================================

def ai_bid_score(hand: List[str]) -> int:
    """根据手牌强度返回叫分 (0-3)"""
    groups = _build_rank_groups(hand)
    score = 0.0

    # 火箭 +5
    has_small = SMALL_JOKER in hand
    has_big = BIG_JOKER in hand
    if has_small and has_big:
        score += 5
    elif has_small or has_big:
        score += 2

    # 炸弹 +3 each
    bomb_count = sum(1 for cards in groups.values() if len(cards) == 4)
    score += bomb_count * 3

    # 2 的数量 +1 each
    twos = groups.get("2", [])
    score += len(twos) * 1.0

    # A +0.7 each
    aces = groups.get("A", [])
    score += len(aces) * 0.7

    # K +0.4 each
    kings = groups.get("K", [])
    score += len(kings) * 0.4

    # 三张 +1 each (可以做三带)
    triple_count = sum(1 for cards in groups.values() if len(cards) == 3)
    score += triple_count * 1.0

    # 对子多说明牌型整齐 +0.3 each
    pair_count = sum(1 for cards in groups.values() if len(cards) == 2)
    score += pair_count * 0.3

    if score >= 7:
        return 3
    elif score >= 5:
        return 2
    elif score >= 3:
        return 1
    return 0


# ============================================================
# AI 出牌 - 枚举所有可选牌型
# ============================================================

def _find_bombs(groups: Dict[str, List[str]]) -> List[List[str]]:
    """找所有炸弹"""
    bombs = []
    for rank_str, cards in groups.items():
        if len(cards) >= 4:
            bombs.append(cards[:4])
    return bombs


def _find_rocket(hand: List[str]) -> Optional[List[str]]:
    """找火箭"""
    has_small = SMALL_JOKER in hand
    has_big = BIG_JOKER in hand
    if has_small and has_big:
        return [SMALL_JOKER, BIG_JOKER]
    return None


def _find_straights(groups: Dict[str, List[str]], min_len: int = 5) -> List[List[str]]:
    """找所有顺子 (长度 >= min_len，3-A之间)"""
    # 收集所有持有至少1张的rank (3-A)
    available = []
    for rank_str in RANKS[:-2]:  # 3 -> A (排除2)
        if rank_str in groups:
            available.append(rank_str)
    
    rank_vals = sorted([RANK_VALUES[r] for r in available])
    straights = []
    
    i = 0
    while i < len(rank_vals):
        j = i
        while j + 1 < len(rank_vals) and rank_vals[j + 1] == rank_vals[j] + 1:
            j += 1
        seq_len = j - i + 1
        if seq_len >= min_len:
            for length in range(min_len, seq_len + 1):
                for start in range(i, j - length + 2):
                    seq = []
                    for k in range(start, start + length):
                        r = RANKS[rank_vals[k]]
                        seq.append(groups[r][0])
                    straights.append(seq)
        i = j + 1
    
    return straights


def _find_consecutive_pairs(groups: Dict[str, List[str]], min_len: int = 3) -> List[List[str]]:
    """找所有连对 (长度 >= min_len 对)"""
    available = []
    for rank_str in RANKS[:-2]:
        if rank_str in groups and len(groups[rank_str]) >= 2:
            available.append(rank_str)
    
    rank_vals = sorted([RANK_VALUES[r] for r in available])
    result = []
    
    i = 0
    while i < len(rank_vals):
        j = i
        while j + 1 < len(rank_vals) and rank_vals[j + 1] == rank_vals[j] + 1:
            j += 1
        seq_len = j - i + 1
        if seq_len >= min_len:
            for length in range(min_len, seq_len + 1):
                for start in range(i, j - length + 2):
                    seq = []
                    for k in range(start, start + length):
                        r = RANKS[rank_vals[k]]
                        seq.extend(groups[r][:2])
                    result.append(seq)
        i = j + 1
    
    return result


def _find_airplanes(groups: Dict[str, List[str]]) -> List[List[str]]:
    """找所有飞机带牌 (2组及以上连续三张)"""
    available_triples = []
    for rank_str in RANKS[:-2]:
        if rank_str in groups and len(groups[rank_str]) >= 3:
            available_triples.append(rank_str)
    
    rank_vals = sorted([RANK_VALUES[r] for r in available_triples])
    result = []
    
    i = 0
    while i < len(rank_vals):
        j = i
        while j + 1 < len(rank_vals) and rank_vals[j + 1] == rank_vals[j] + 1:
            j += 1
        seq_len = j - i + 1
        if seq_len >= 2:
            for length in range(2, seq_len + 1):
                for start in range(i, j - length + 2):
                    triple_cards = []
                    for k in range(start, start + length):
                        r = RANKS[rank_vals[k]]
                        triple_cards.extend(groups[r][:3])
                    
                    # 飞机不带
                    result.append(triple_cards[:])
                    
                    # 飞机带单: 找 length 张单牌做 kicker
                    kickers = _find_kickers(groups, triple_cards, length, need_pair=False)
                    for k_list in kickers:
                        result.append(triple_cards + k_list)
                    
                    # 飞机带对: 找 length 对做 kicker
                    if length <= 2:  # 限制复杂度
                        kickers_pair = _find_kickers(groups, triple_cards, length, need_pair=True)
                        for k_list in kickers_pair:
                            result.append(triple_cards + k_list)
        i = j + 1
    
    return result


def _find_kickers(groups: Dict[str, List[str]], used: List[str], count: int, need_pair: bool) -> List[List[str]]:
    """从剩余手牌中找 kicker (单牌或对子)"""
    used_ranks = set()
    for c in used:
        used_ranks.add(_get_rank_str(c))
    
    available = []
    for rank_str, cards in groups.items():
        if rank_str in used_ranks:
            remaining = len(cards) - (3 if len(cards) >= 3 else 0)
            if need_pair:
                if remaining >= 2:
                    available.append(cards[3:5] if len(cards) >= 5 else cards[:2] if len(cards) == 2 else [])
            else:
                if remaining >= 1:
                    available.append([cards[-1]])
        else:
            if need_pair:
                if len(cards) >= 2:
                    available.append(cards[:2])
            else:
                available.append([cards[0]])
    
    available = [a for a in available if a]
    
    # 简单返回：取前 count 个
    if len(available) >= count:
        result = []
        for a in available[:count]:
            result.extend(a)
        return [result]
    return []


# ============================================================
# AI 出牌决策
# ============================================================

def ai_decide_play(hand: List[str], last_play: Optional[dict]) -> List[str]:
    """
    AI 出牌决策
    last_play: {"player": str, "cards": [...], "analysis": {"type": str, "main_rank": int, "len": int}}
    返回要出的牌列表，空列表表示过牌
    """
    groups = _build_rank_groups(hand)
    
    # 自由出牌 (首家或上一轮已结束)
    if last_play is None:
        return _ai_free_play(hand, groups)
    
    # 必须压牌
    return _ai_beat_play(hand, groups, last_play)


def _ai_free_play(hand: List[str], groups: Dict[str, List[str]]) -> List[str]:
    """自由出牌: 尽量出小牌"""
    # 策略1: 优先出顺子 (消耗多张小单牌)
    straights = _find_straights(groups, min_len=5)
    if straights:
        # 出最短的顺子
        straights.sort(key=lambda s: (len(s), _card_rank(s[-1])))
        return straights[0]
    
    # 策略2: 出连对
    consec_pairs = _find_consecutive_pairs(groups, min_len=3)
    if consec_pairs:
        consec_pairs.sort(key=lambda s: (len(s), _card_rank(s[-1])))
        return consec_pairs[0]
    
    # 策略3: 出三带一 (最小的三张)
    triples = [(r, cards) for r, cards in groups.items() if len(cards) >= 3]
    if triples:
        triples.sort(key=lambda x: RANK_VALUES[x[0]])
        r, cards = triples[0]
        triple_cards = cards[:3]
        # 找一张最小的单牌做 kicker
        used_rank_str = r
        candidates = []
        for rank_str, cds in groups.items():
            if rank_str == used_rank_str:
                if len(cds) > 3:
                    candidates.append(cds[3])
            else:
                candidates.append(cds[0])
        if candidates:
            candidates.sort(key=_card_rank)
            return triple_cards + [candidates[0]]
        return triple_cards
    
    # 策略4: 出最小对子
    pairs = [(r, cards) for r, cards in groups.items() if len(cards) >= 2]
    if pairs:
        pairs.sort(key=lambda x: RANK_VALUES[x[0]])
        return pairs[0][1][:2]
    
    # 策略5: 出最小单张
    hand_sorted = sorted(hand, key=_card_rank)
    return [hand_sorted[0]]


def _ai_beat_play(hand: List[str], groups: Dict[str, List[str]], last_play: dict) -> List[str]:
    """必须压牌: 找最小的能压过上家的牌"""
    last_analysis = last_play.get("analysis")
    if not last_analysis:
        return _ai_free_play(hand, groups)
    
    last_type = last_analysis["type"]
    last_rank = last_analysis["main_rank"]
    last_len = last_analysis["len"]
    
    candidates = []
    
    # 同类型压制
    if last_type == "single":
        candidates = _find_beat_singles(hand, groups, last_rank)
    elif last_type == "pair":
        candidates = _find_beat_pairs(groups, last_rank)
    elif last_type in ("triple", "triple_one", "triple_two"):
        candidates = _find_beat_triples(hand, groups, last_rank, last_type)
    elif last_type == "straight":
        candidates = _find_beat_straights(groups, last_rank, last_len)
    elif last_type == "consecutive_pairs":
        candidates = _find_beat_consec_pairs(groups, last_rank, last_len)
    elif last_type in ("airplane", "airplane_single", "airplane_pair"):
        candidates = _find_beat_airplanes(groups, last_rank, last_type)
    
    if candidates:
        candidates.sort(key=lambda cs: (_card_rank(cs[-1]) if cs else 0, len(cs)))
        return candidates[0]
    
    # 同类型不行，上炸弹
    bombs = _find_bombs(groups)
    if last_type in ("bomb", "rocket"):
        # 需要更大的炸弹
        bombs = [b for b in bombs if _card_rank(b[0]) > last_rank]
    if bombs:
        bombs.sort(key=lambda b: _card_rank(b[0]))
        return bombs[0]
    
    # 上火箭
    rocket = _find_rocket(hand)
    if rocket:
        return rocket
    
    # 打不过，过牌
    return []


def _find_beat_singles(hand: List[str], groups: Dict[str, List[str]], min_rank: int) -> List[List[str]]:
    result = []
    for c in hand:
        if _card_rank(c) > min_rank:
            result.append([c])
    return result


def _find_beat_pairs(groups: Dict[str, List[str]], min_rank: int) -> List[List[str]]:
    result = []
    for r, cards in groups.items():
        if len(cards) >= 2 and RANK_VALUES[r] > min_rank:
            result.append(cards[:2])
    return result


def _find_beat_triples(hand: List[str], groups: Dict[str, List[str]], min_rank: int, play_type: str) -> List[List[str]]:
    """找能压制的三带 (三带一/三带二/三不带)"""
    result = []
    for r, cards in groups.items():
        if len(cards) >= 3 and _get_rank_cmp_val(r) > min_rank:
            triple = cards[:3]
            if play_type == "triple":
                result.append(triple)
            elif play_type == "triple_one":
                # 找单牌 kicker
                kickers = _find_kickers(groups, triple, 1, need_pair=False)
                for k in kickers:
                    result.append(triple + k)
            elif play_type == "triple_two":
                # 找对子 kicker
                kickers = _find_kickers(groups, triple, 1, need_pair=True)
                for k in kickers:
                    result.append(triple + k)
    return result


def _find_beat_straights(groups: Dict[str, List[str]], min_rank: int, length: int) -> List[List[str]]:
    """找能压制的顺子"""
    all_straights = _find_straights(groups, min_len=length)
    result = []
    for s in all_straights:
        if len(s) == length and _card_rank(s[-1]) > min_rank:
            result.append(s)
    return result


def _find_beat_consec_pairs(groups: Dict[str, List[str]], min_rank: int, length: int) -> List[List[str]]:
    """找能压制的连对"""
    pair_count = length // 2
    all_pairs = _find_consecutive_pairs(groups, min_len=pair_count)
    result = []
    for s in all_pairs:
        if len(s) == length and _card_rank(s[-1]) > min_rank:
            result.append(s)
    return result


def _find_beat_airplanes(groups: Dict[str, List[str]], min_rank: int, play_type: str) -> List[List[str]]:
    """找能压制的飞机"""
    all_planes = _find_airplanes(groups)
    result = []
    for s in all_planes:
        if len(s) >= 6 and _card_rank(s[-1]) > min_rank:
            # 简单检查：最后一个三张 rank > min_rank
            result.append(s)
    return result


def _get_rank_cmp_val(rank_str: str) -> int:
    """rank 字符串转比较值"""
    return RANK_VALUES.get(rank_str, -1)


# ============================================================
# AI 入口: 轮询检测并自动执行 AI 回合
# ============================================================

def is_ai_player(username: str) -> bool:
    """判断是否是 AI 玩家"""
    return username.startswith("AI_")


def try_ai_turn(room: dict, gs: dict):
    """
    检查当前回合是否为 AI，如果是则自动执行。
    必须在 rooms_lock 锁内调用。
    返回 True 表示 AI 执行了操作 (调用方需要返回新的 game_state)
    """
    if gs["phase"] == "bidding":
        current = gs.get("current_bidder", "")
        if is_ai_player(current):
            _ai_do_bid(room, gs, current)
            return True
    
    elif gs["phase"] == "playing":
        current = gs.get("current_player", "")
        if is_ai_player(current):
            _ai_do_play(room, gs, current)
            return True
    
    return False


def _ai_do_bid(room: dict, gs: dict, ai_name: str):
    """AI 叫地主"""
    hand = gs["hands"].get(ai_name, [])
    score = ai_bid_score(hand)
    
    gs["bid_scores"][ai_name] = score
    gs["bid_record"].append({"player": ai_name, "score": score})
    
    player_names = gs["player_order"]
    cur_idx = player_names.index(ai_name)
    
    # 有人叫3分，直接结束
    if score == 3:
        gs["landlord"] = ai_name
        _ai_finish_bidding(gs)
        return
    
    # 三个人都叫过了
    if len(gs["bid_record"]) >= 3:
        max_score = max(gs["bid_scores"].values())
        if max_score == 0:
            _ai_reset_game(room)
            return
        best_player = max(gs["bid_scores"], key=lambda k: gs["bid_scores"][k])
        gs["landlord"] = best_player
        _ai_finish_bidding(gs)
        return
    
    # 轮转
    next_idx = (cur_idx + 1) % 3
    gs["current_bidder"] = player_names[next_idx]


def _ai_do_play(room: dict, gs: dict, ai_name: str):
    """AI 出牌"""
    hand = gs["hands"].get(ai_name, [])
    last_play = gs.get("last_play")
    
    cards_to_play = ai_decide_play(hand, last_play)
    
    if cards_to_play:
        # 出牌
        for c in cards_to_play:
            if c in hand:
                hand.remove(c)
        
        analysis = _ai_analyze(cards_to_play)
        gs["last_play"] = {"player": ai_name, "cards": cards_to_play, "analysis": analysis}
        gs["pass_count"] = 0
        
        if len(hand) == 0:
            _ai_end_game(gs, ai_name)
            return
    else:
        # 过牌
        if last_play is None:
            # 首家不能过，强制出最小牌
            hand_sorted = sorted(hand, key=_card_rank)
            c = hand_sorted[0]
            hand.remove(c)
            gs["last_play"] = {"player": ai_name, "cards": [c], "analysis": {"type": "single", "main_rank": _card_rank(c), "len": 1}}
            gs["pass_count"] = 0
        else:
            gs["pass_count"] += 1
    
    # 轮到下一个
    _ai_next_player(gs, ai_name)


def _ai_analyze(cards: List[str]) -> dict:
    """简单的牌型分析 (为 AI 出牌用)"""
    if not cards:
        return {"type": "pass", "main_rank": 0, "len": 0}
    
    n = len(cards)
    rank_counts: Dict[str, int] = {}
    for c in cards:
        r = _get_rank_str(c)
        rank_counts[r] = rank_counts.get(r, 0) + 1
    
    # 火箭
    if set(cards) == {SMALL_JOKER, BIG_JOKER}:
        return {"type": "rocket", "main_rank": 14, "len": 2}
    
    # 炸弹
    if n == 4 and len(rank_counts) == 1:
        r = list(rank_counts.keys())[0]
        return {"type": "bomb", "main_rank": _card_rank("♠" + r), "len": 4}
    
    # 单张
    if n == 1:
        return {"type": "single", "main_rank": _card_rank(cards[0]), "len": 1}
    
    # 对子
    if n == 2 and len(rank_counts) == 1:
        r = list(rank_counts.keys())[0]
        return {"type": "pair", "main_rank": _card_rank("♠" + r), "len": 2}
    
    # 三张
    if n == 3 and len(rank_counts) == 1:
        r = list(rank_counts.keys())[0]
        return {"type": "triple", "main_rank": _card_rank("♠" + r), "len": 3}
    
    # 三带一
    if n == 4:
        for r, cnt in rank_counts.items():
            if cnt == 3:
                return {"type": "triple_one", "main_rank": _card_rank("♠" + r), "len": 4}
    
    # 三带二
    if n == 5:
        has3 = any(cnt == 3 for cnt in rank_counts.values())
        has2 = any(cnt == 2 for cnt in rank_counts.values())
        if has3 and has2:
            for r, cnt in rank_counts.items():
                if cnt == 3:
                    return {"type": "triple_two", "main_rank": _card_rank("♠" + r), "len": 5}
    
    # 顺子
    if n >= 5:
        vals = sorted([_card_rank(c) for c in cards])
        if all(0 <= v <= 11 for v in vals) and all(vals[i] + 1 == vals[i + 1] for i in range(len(vals) - 1)):
            return {"type": "straight", "main_rank": vals[-1], "len": n}
    
    # 连对
    if n >= 6 and n % 2 == 0:
        if all(cnt == 2 for cnt in rank_counts.values()):
            vals = sorted([_card_rank("♠" + r) for r in rank_counts.keys()])
            if all(0 <= v <= 11 for v in vals) and all(vals[i] + 1 == vals[i + 1] for i in range(len(vals) - 1)):
                return {"type": "consecutive_pairs", "main_rank": vals[-1], "len": n}
    
    # 飞机 (简化: 检查是否是飞机带牌)
    triples_count = sum(1 for cnt in rank_counts.values() if cnt >= 3)
    if triples_count >= 2:
        triple_ranks = sorted([_card_rank("♠" + r) for r, cnt in rank_counts.items() if cnt >= 3])
        best_seq = _find_longest_consecutive(triple_ranks)
        if best_seq and len(best_seq) >= 2:
            main_rank = best_seq[-1]
            expected_triple_cards = len(best_seq) * 3
            if n == expected_triple_cards:
                return {"type": "airplane", "main_rank": main_rank, "len": n}
            elif n == expected_triple_cards + len(best_seq):
                return {"type": "airplane_single", "main_rank": main_rank, "len": n}
            elif n == expected_triple_cards + len(best_seq) * 2:
                return {"type": "airplane_pair", "main_rank": main_rank, "len": n}
    
    # 兜底
    return {"type": "unknown", "main_rank": 0, "len": n}


def _find_longest_consecutive(vals: List[int]) -> List[int]:
    if not vals:
        return []
    best = [vals[0]]
    cur = [vals[0]]
    for i in range(1, len(vals)):
        if vals[i] == cur[-1] + 1:
            cur.append(vals[i])
        else:
            if len(cur) > len(best):
                best = cur
            cur = [vals[i]]
    if len(cur) > len(best):
        best = cur
    return best if len(best) >= 2 else []


def _ai_finish_bidding(gs: dict):
    """叫地主结束 (同 games.py 的 _finish_bidding)"""
    landlord = gs["landlord"]
    gs["hands"][landlord].extend(gs["landlord_cards"])
    gs["phase"] = "playing"
    gs["current_player"] = landlord
    gs["last_play"] = None
    gs["pass_count"] = 0


def _ai_reset_game(room: dict):
    """无人叫地主，重新开始"""
    room["status"] = "waiting"
    room["game_state"] = None
    for p in room["players"]:
        p["ready"] = p.get("is_ai", False)  # AI 自动准备


def _ai_next_player(gs: dict, current_username: str):
    """轮到下一个玩家"""
    player_names = gs["player_order"]
    cur_idx = player_names.index(current_username)
    next_idx = (cur_idx + 1) % 3
    
    if gs["pass_count"] >= 2:
        gs["last_play"] = None
        gs["pass_count"] = 0
    
    gs["current_player"] = player_names[next_idx]


def _ai_end_game(gs: dict, winner: str):
    """游戏结束"""
    gs["phase"] = "finished"
    gs["winner"] = winner
    gs["current_player"] = ""
